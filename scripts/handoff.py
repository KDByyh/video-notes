"""Turn DSH evidence into a publication-bound sidecar and meter isolated runs."""
import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

import batch_review
import metadata
import relations
import task

TOKENS = ('inputTokens', 'outputTokens', 'totalTokens', 'cacheReadTokens',
          'cacheWriteTokens', 'reasoningTokens')


def read(path):
    return json.loads(task.safe(path).read_text(encoding='utf8'), object_pairs_hook=relations.unique)


def export(folder, draft):
    # Never consult an installed library or apply proposed relationships.
    with tempfile.TemporaryDirectory() as tmp:
        rules = relations.Rules(Path(tmp))
        doc = batch_review.published(folder, folder.parent, rules)
        taxonomy = json.loads(doc['taxonomy'])
        domain = taxonomy['domain']
        if 'topics' in draft and set(relations.names(draft['topics'])) != set(taxonomy['topics']):
            raise ValueError('交接专题与成稿不符')
        duration = doc['duration']
        if (not domain or type(duration) not in (int, float) or not math.isfinite(duration)
                or duration <= 0 or not isinstance(draft['items'], list)):
            raise ValueError('缺少成稿领域、时长或候选列表')
        if draft.get('domain', domain) != domain:
            raise ValueError('交接领域不符')
        result = dict(version=1, items=[], **{k:doc[k] for k in ('note_id','source_id','fingerprint')})
        for key in ('source_id','note_id','fingerprint'):
            if draft.get(key, doc[key]) != doc[key]:
                raise ValueError('交接标识与成稿不符')
        for item in draft['items']:
            result['items'].append({'domain':domain, **item})
        batch_review.candidates(None, {doc['note_id']:doc}, rules, {}, native=result)
        return result


def totals(rows):
    return {k:sum(r[k] for r in rows) if rows and all(r.get(k) is not None for r in rows)
            else None for k in TOKENS}


def capture(directory, stream, source_id=None):
    """Persist only the model's final draft and the counters needed for a later audit."""
    directory.mkdir(mode=0o700)
    terminal = False
    started = False
    with (directory/'events.jsonl').open('x', encoding='utf8') as log:
        for line in stream:
            event = json.loads(line, object_pairs_hook=relations.unique)
            if terminal:
                raise ValueError('结束事件后仍有数据')
            if (not started and event['type'] != 'session') or (started and event['type'] == 'session'):
                raise ValueError('需要单个完整会话')
            started = True
            if event['type'] not in ('session','status','final'):
                continue
            row = {k:event[k] for k in ('type','sessionId','phase','turn','step') if k in event}
            if source_id and event['type'] == 'session':
                row['source_id'] = source_id
            if isinstance(event.get('usage'), dict):
                row['usage'] = {k:event['usage'][k] for k in TOKENS if k in event['usage']}
            if event['type'] == 'final':
                terminal = True
                reason = event.get('reason')
                row['reason'] = reason.get('kind') if isinstance(reason,dict) else reason
                if row['reason'] not in ('stop','completed','end_turn','error','cancelled'):
                    row['reason'] = None
            print(json.dumps(row), file=log, flush=True)
            if terminal:
                if row['reason'] not in ('stop','completed','end_turn'):
                    raise ValueError('DSH 未正常完成，已保留用量事件')
                answer = event['text']
    if not terminal:
        raise ValueError('缺少结束事件，已保留部分日志')
    with (directory/'events.jsonl').open(encoding='utf8') as f:
        events(f, source_id)
    draft = json.loads(answer, object_pairs_hook=relations.unique)
    if not isinstance(draft, dict) or not isinstance(draft.get('items'), list):
        raise ValueError('DSH 需要返回含 items 的 JSON 对象')
    if source_id and draft.setdefault('source_id', source_id) != source_id:
        raise ValueError('模型返回了其他来源')
    task.write(directory/'draft.json', draft)


def recover(directory, stream, source_id=None):
    """Recover only one completed, unambiguous DSH v4 text-generation step."""
    header = None
    selected = {}
    required = ('turn/start','step/start','request/context','assistant/message','step/end','turn/end')
    for line in stream:
        event = json.loads(line, object_pairs_hook=relations.unique)
        kind = event['type']
        if header is None:
            if kind != 'session' or event.get('version') != 4:
                raise ValueError('需要 DSH v4 单次会话')
            header = event
        elif kind in ('session','assistant/attempt','tool/call'):
            raise ValueError('多次尝试或工具会话请使用原始 headless 计量事件')
        elif kind in required:
            if kind in selected:
                raise ValueError('不能从多轮会话分摊用量')
            selected[kind] = event
    if tuple(selected) != required:
        raise ValueError('会话不完整或事件顺序异常')
    start, step, context, message, end, final = [selected[k]['data'] for k in required]
    if (any(d['turn'] != start['turn'] for d in (step,message,end,final))
            or step['step'] != message['step'] or end['step'] != message['step']):
        raise ValueError('步骤标识不一致')
    elapsed = selected['turn/end']['time'] - selected['turn/start']['time']
    if type(elapsed) is not int or elapsed < 0:
        raise ValueError('会话计时异常')
    text, = [b['text'] for b in message['message']['content'] if b['type']=='text']
    key = dict(turn=step['turn'], step=step['step'])
    rows = [dict(type='session',sessionId=header['id']),
            dict(type='status',phase='step_start',**key),
            dict(type='status',phase='step_end',**key,usage=message.get('usage',{})),
            dict(type='final',sessionId=header['id'],reason=final['reason'],text=text)]
    capture(directory, map(json.dumps, rows), source_id)
    task.write(directory/'context.json', dict(provider=relations.name(context['provider']),
               model=relations.name(context['model']), elapsed_ms=elapsed))


def events(lines, source_id=None):
    """DSH already includes retried attempts in step_end. Never add turn/session totals."""
    session = None
    steps = {}
    final = False
    outcome = None
    for line in lines:
        event = json.loads(line, object_pairs_hook=relations.unique)
        kind = event['type']
        if final or (not session and kind != 'session'):
            raise ValueError('每个文件只接受一个独立 DSH 会话')
        if kind == 'session':
            if session:
                raise ValueError('混合会话')
            session = relations.name(event['sessionId'])
            if source_id and event.get('source_id', source_id) != source_id:
                raise ValueError('计量会话与原片来源不符')
        elif kind == 'final':
            if event['sessionId'] != session:
                raise ValueError('会话标识不符')
            final = True
            reason = event.get('reason')
            outcome = reason.get('kind') if isinstance(reason, dict) else reason
        elif kind == 'status' and event['phase'] in ('step_start','step_end'):
            key = event['turn'], event['step']
            if event['phase'] == 'step_start':
                if key in steps:
                    raise ValueError('重复步骤')
                steps[key] = None
                continue
            if key not in steps or steps[key] is not None:
                raise ValueError('步骤结束事件重复或缺少起点')
            usage = event.get('usage', {})
            if not isinstance(usage, dict):
                raise ValueError('usage 格式错误')
            row = {k:usage[k] for k in TOKENS if k in usage}
            if any(type(v) is not int or v < 0 for v in row.values()):
                raise ValueError('Token 必须是非负整数')
            steps[key] = row
    rows = [r or {} for r in steps.values()]
    complete = final and bool(rows) and all('inputTokens' in r and 'outputTokens' in r for r in rows)
    return session, dict(steps=len(rows), reported_steps=sum('inputTokens' in r and 'outputTokens' in r
                        for r in rows), final=final, complete=complete,
                        outcome=outcome if outcome in ('stop','completed','error','cancelled','end_turn') else None,
                        tokens=totals(rows if complete else []))


def per_hour(tokens, seconds):
    return {k:round(n*3600/seconds, 2) if n is not None else None for k,n in tokens.items()}


def report(spec, base):
    seen, sources, rows = set(), set(), []
    if type(spec.get('version')) is not int or spec['version'] != 1 or not spec.get('runs'):
        raise ValueError('需要 version 1 和非空 runs')
    for run in spec['runs']:
        work = task.safe(base/run['work'])
        source, plan = read(work/'source.json'), read(work/'plan.json')
        sid = metadata.source_id(source)
        seconds = source['duration']
        if not sid or sid in sources or type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError('来源重复、缺失或时长无效')
        sources.add(sid)
        reads = dict(sheet=0, frame=0, crop=0)
        for line in task.safe(work/'readlog.txt').read_text(encoding='utf8').splitlines():
            fields = line.split()
            if len(fields)<2 or fields[0] not in reads:
                raise ValueError('读图日志格式错误')
            reads[fields[0]] += 1
        measurements = {k:run.get(k) for k in ('elapsed_seconds','retries','interventions','peak_context')}
        if any(v is not None and (type(v) is not int or v<0) for v in measurements.values()):
            raise ValueError('成本指标须为非负整数或 null')
        attempts = []
        if not isinstance(run['events'], list):
            raise ValueError('events 应为独立会话路径列表')
        for path in run['events']:
            with task.safe(base/path).open(encoding='utf8') as f:
                session, result = events(f, sid)
            if session:
                if session in seen:
                    raise ValueError('重复使用 DSH 会话')
                seen.add(session)
            attempts.append(result)
        tokens = totals([a['tokens'] for a in attempts])
        rows.append(dict(source_id=sid, duration_seconds=seconds, depth=plan['depth'], kind=plan['kind'],
                         reads=reads, **measurements, attempts=attempts, tokens=tokens,
                         per_hour=per_hour(tokens, seconds)))
    seconds = sum(r['duration_seconds'] for r in rows)
    tokens = totals([r['tokens'] for r in rows])
    return dict(version=1, model=relations.name(spec['model']), scope=relations.name(spec['scope']),
                runs=rows, duration_seconds=seconds, tokens=tokens, per_hour=per_hour(tokens, seconds),
                measured=sum(r['tokens']['inputTokens'] is not None for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    for action in ('capture','recover'):
        command = sub.add_parser(action)
        command.add_argument('directory', type=task.cli_path)
        command.add_argument('--work', type=task.cli_path, required=True)
    handoff = sub.add_parser('export')
    handoff.add_argument('publication', type=task.cli_path)
    handoff.add_argument('draft', type=task.cli_path)
    handoff.add_argument('output', type=task.cli_path)
    sub.add_parser('cost').add_argument('spec', type=task.cli_path)
    args = parser.parse_args()
    if args.action in ('capture','recover'):
        sid = metadata.source_id(read(args.work/'source.json'))
        if not sid:
            raise ValueError('缺少稳定来源')
        handler = capture if args.action == 'capture' else recover
        handler(args.directory, sys.stdin, sid)
    elif args.action == 'export':
        if args.output.is_relative_to(args.publication):
            raise ValueError('交接必须保存在成稿之外')
        task.write(args.output, export(args.publication, read(args.draft)))
    else:
        print(json.dumps(report(read(args.spec), args.spec.parent), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        sys.exit(f'[handoff] {exc}')
