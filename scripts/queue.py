#!/usr/bin/env python
"""queue.py —— 跨工作区读写视频投递队列。

队列是全局的，跟当前工作区无关（换工作区照样找得到）：

    %USERPROFILE%\\.dsh\\video-notes-hook\\queue.jsonl

环境变量 VIDEO_NOTES_QUEUE_DIR 可覆盖数据目录（自测、开多队列时用）。

    python queue.py path                          # 打印队列绝对路径
    python queue.py list                          # 只看 pending
    python queue.py list --all                    # 全部记录
    python queue.py list --all --json             # 机器可读
    python queue.py add "https://..." --title "标题"
    python queue.py done 3 --out "D:\\...\\视频总结\\xxx"
    python queue.py fail 3 --note "缺 yt-dlp"
    python queue.py rm 3                          # 删除单条
    python queue.py rm --match 数维杯              # 按标题子串批量删
    python queue.py rm --match 数维杯 --dry-run    # 只列不删
    python queue.py migrate                       # 给老记录补 id

条目定位：纯数字按行号（1 起），否则按 id。

退出码：0 正常 / 1 参数错或找不到条目 / 2 队列文件不存在
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
import queue_store as store
from public_source import queue_source, public_title
from pathlib import Path

DEFAULT_DIR = Path.home() / ".dsh" / "video-notes-hook"

# 被管道捕获时（PowerShell、bash $(...)）Windows 默认按 GBK 编码输出，中文会成乱码。
# 交互式控制台保持原样，只修管道这一侧。
try:  # pragma: no cover
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass


def data_dir() -> Path:
    return Path(os.environ.get("VIDEO_NOTES_QUEUE_DIR") or DEFAULT_DIR)


def queue_path() -> Path:
    return data_dir() / "queue.jsonl"


def ensure_queue() -> Path:
    path = queue_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.touch()
    return path


def load() -> list[dict]:
    path = queue_path()
    if not path.exists():
        print(f"队列文件不存在：{path}", file=sys.stderr)
        sys.exit(2)
    return store.read_rows(path)


def save(rows):
    store.replace(queue_path(), rows)


def resolve(rows: list[dict], key: str) -> dict:
    for rec in rows:
        if str(rec.get("_line")) == key or rec.get("id") == key:
            return rec
    print(f"找不到条目：{key}（用 list 看行号）", file=sys.stderr)
    sys.exit(1)


def bvid(url: str) -> str:
    for part in url.split("/"):
        if part.startswith(("BV", "av", "ep")):
            return part.split("?")[0]
    return "-"


def cmd_path(_args) -> None:
    print(ensure_queue())


def cmd_list(args: argparse.Namespace) -> None:
    rows = load()
    show = rows if args.all else [r for r in rows if r.get("status") == "pending"]
    if args.json:
        clean = [{k: v for k, v in r.items() if not k.startswith("_")} for r in show]
        print(json.dumps(clean, ensure_ascii=False, indent=2))
        return
    if not show:
        print(f"队列 {queue_path()} 没有待处理条目")
        return
    print(f"队列 {queue_path()}")
    print(f"{'#':>3}  {'状态':<7} {'时间':<19} {'稿件':<12} 标题")
    for rec in show:
        title = (rec.get("title") or "").replace("_哔哩哔哩_bilibili", "")
        print(
            f"{rec.get('_line'):>3}  {rec.get('status', '?'):<7} "
            f"{rec.get('ts', ''):<19} {bvid(rec.get('url', '')):<12} {title[:56]}"
        )
    pending = sum(1 for r in rows if r.get("status") == "pending")
    print(f"\n共 {len(rows)} 条，待处理 {pending} 条")


def cmd_add(args: argparse.Namespace) -> None:
    record = {
        "id": store.new_id(),
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "url": queue_source(args.url.strip()),
        "title": public_title(args.title or ""),
        "status": "pending",
    }
    store.enqueue(queue_path(),record)
    print(f"已入队 {record['id']}  {record['url']}")


def cmd_claim(args):
    rows = load()
    rec = resolve(rows,args.key)
    if rec['status'] != 'pending':
        sys.exit('已被认领或已处理')
    if args.library:
        import sqlite3
        import task
        from library_index import Library, resolve as source_key
        try:
            library = Library(task.cli_path(args.library))
            sid = source_key(rec['url'])
            for other in rows:
                if other.get('status') == 'processing' and other.get('library_source_id') == sid:
                    sys.exit('同来源已有处理中任务，请先核对')
            docs, report = library.scan()
            if report['conflicts'] or report['pending']:
                sys.exit('索引有冲突或待重建，请先核对知识库')
            rec['library_source_id'] = sid
            existing = [d for d in docs.values() if d['source_id']==sid]
            if args.revision_of:
                if not any(d['note_id']==args.revision_of and not d['provisional'] for d in existing):
                    sys.exit('请指定同来源且已确认标识的前版')
                rec['revision_of'] = args.revision_of
            elif existing:
                paths = ', '.join(d['path'] for d in existing[:5])
                sys.exit(f'已有笔记 {paths}，可查看、继续追问或指定 --revision-of 另建修订')
        except sqlite3.Error as exc:
            sys.exit(f'索引异常，请重建 {exc}')
    elif args.revision_of:
        sys.exit('指定前版需要 --library')
    if not rec.get('id') or rec['id'].isdigit():
        rec['id'] = store.new_id()
    rec.update(status='processing', task_id=rec['id'])
    save(rows)
    print(rec['id'])


def update_target(rows, key):
    rec = resolve(rows,key)
    if rec.get('task_id') and key != rec['id']:
        sys.exit('认领后请使用稳定 ID')
    return rec


def cmd_done(args: argparse.Namespace) -> None:
    rows = load()
    rec = update_target(rows, args.key)
    from publish import verify
    try:
        url = rec['url']
        if rec.get('revision_of'):
            import metadata
            from publish import source
            from library_index import resolve as source_key
            url = source(Path(args.out))
            if source_key(url) != source_key(rec['url']):
                raise ValueError('修订来源不符')
        receipt = verify(args.out, url, rec.get("task_id"), require_complete=True)
        if rec.get('revision_of'):
            fields, _ = metadata.split((Path(args.out)/receipt['note']).read_text(encoding='utf8'))
            if fields.get('revision_of') != rec['revision_of']:
                raise ValueError('修订前版不符')
    except (ValueError, KeyError, OSError, TypeError) as err:
        sys.exit(f"拒绝完成 {err}")
    rec["status"] = "done"
    rec["done_ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    if args.out:
        rec["out"] = str(Path(args.out).resolve())
    save(rows)
    print(f"已标记 done：第 {rec['_line']} 行 {rec.get('id', '')} -> {rec.get('out', '(未给产物路径)')}")


def cmd_fail(args: argparse.Namespace) -> None:
    rows = load()
    rec = update_target(rows, args.key)
    if rec["status"] == "done":
        sys.exit("已完成")
    rec["status"] = "fail"
    rec["note"] = args.note
    rec["done_ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    save(rows)
    print(f"已标记 fail：第 {rec['_line']} 行 {rec.get('id', '')} —— {args.note}")


def cmd_rm(args: argparse.Namespace) -> None:
    import shutil

    rows = load()
    if args.match:
        targets = [r for r in rows if args.match in (r.get("title", "") + r.get("url", ""))]
    elif args.key:
        targets = [resolve(rows, args.key)]
    else:
        print("需要 KEY 或 --match TEXT", file=sys.stderr)
        sys.exit(1)
    if not targets:
        print(f"没有匹配「{args.match}」的条目")
        return
    for rec in targets:
        title = (rec.get("title") or "").replace("_哔哩哔哩_bilibili", "")
        print(f"  #{rec['_line']:<3} {rec.get('status', '?'):<7} {bvid(rec.get('url', '')):<12} {title[:50]}")
    if args.dry_run:
        print(f"--dry-run：将删除 {len(targets)} 条，未改动")
        return
    drop = {rec["_line"] for rec in targets}
    keep = [r for r in rows if r["_line"] not in drop]
    src = queue_path()
    backup = src.parent / (src.name + ".bak-" + time.strftime("%Y%m%d-%H%M%S") + uuid.uuid4().hex)
    shutil.copy2(src, backup)
    save(keep)
    print(f"已删除 {len(targets)} 条，剩余 {len(keep)} 条；备份 {backup}")


def cmd_migrate(_args) -> None:
    rows = load()
    changed = 0
    for rec in rows:
        if not rec.get("id"):
            rec["id"] = store.new_id()
            changed += 1
    if changed:
        save(rows)
    print(f"共 {len(rows)} 条，补 id {changed} 条")


def main() -> None:
    parser = argparse.ArgumentParser(description="视频投递队列（全局，跨工作区）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("path", help="打印队列路径").set_defaults(func=cmd_path)

    p_list = sub.add_parser("list", help="列出条目（默认只看 pending）")
    p_list.add_argument("--all", action="store_true", help="包含已完成")
    p_list.add_argument("--json", action="store_true", help="输出 JSON")
    p_list.set_defaults(func=cmd_list)

    p_add = sub.add_parser("add", help="手动入队")
    p_add.add_argument("url")
    p_add.add_argument("--title", default="")
    p_add.set_defaults(func=cmd_add)

    claim = sub.add_parser("claim", help="认领 pending 并打印稳定 ID")
    claim.add_argument("key")
    claim.add_argument('--library')
    claim.add_argument('--revision-of')
    claim.set_defaults(func=cmd_claim)

    p_done = sub.add_parser("done", help="标记完成并记录产物目录")
    p_done.add_argument("key", help="行号或 id")
    p_done.add_argument("--out", required=True, help="产物目录")
    p_done.set_defaults(func=cmd_done)

    p_fail = sub.add_parser("fail", help="标记失败并写明原因")
    p_fail.add_argument("key", help="行号或 id")
    p_fail.add_argument("--note", required=True)
    p_fail.set_defaults(func=cmd_fail)

    sub.add_parser("migrate", help="给老记录补 id").set_defaults(func=cmd_migrate)

    p_rm = sub.add_parser("rm", help="删除条目（自动备份队列文件）")
    p_rm.add_argument("key", nargs="?", help="行号或 id")
    p_rm.add_argument("--match", default="", help="按标题/URL 子串批量删")
    p_rm.add_argument("--dry-run", action="store_true", help="只列出，不删")
    p_rm.set_defaults(func=cmd_rm)

    args = parser.parse_args()
    try:
        if args.cmd == "add":
            args.func(args)  # enqueue owns its lock
        else:
            with store.locked(queue_path()):
                args.func(args)
    except (OSError, ValueError) as err:
        sys.exit(str(err))


if __name__ == "__main__":
    main()
