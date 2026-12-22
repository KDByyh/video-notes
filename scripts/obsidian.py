"""One-way, preview-bound Vault snapshots. Never follow paths from a manifest."""
import hashlib
import json
from pathlib import Path

import image_paths
from library_index import Conflict, fingerprint
import metadata
import navigation
import task


MANIFEST = '.video-notes-export.json'


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def payload(lib, rendered=None):
    pages, pending, docs = rendered or navigation.render(lib)
    if lib.videos.relative_to(lib.root).parts[0].casefold() == 'navigation':
        raise Conflict('公开笔记与导航重叠')
    for nid, doc in docs.items():
        rel = Path(doc['path'])
        source = lib.root/rel
        data = navigation.current(source)
        if data is None or fingerprint(digest(data),doc['source_id'],nid) != doc['fingerprint']:
            raise Conflict(f'原稿已变化 {rel}')
        pages[rel] = data
        _, body = metadata.split(data.decode())
        for line in image_paths.prose(body.splitlines()):
            for ref in image_paths.references(line,source.parent):
                image = rel.parent/ref
                if image not in pages:
                    raw = navigation.current(lib.root/image)
                    if not raw:
                        raise Conflict(f'图片缺失或为空 {image}')
                    pages[image] = raw
    if len({p.as_posix().casefold() for p in pages}) != len(pages):
        raise Conflict('导出路径大小写冲突')
    return pages, pending


def destination(lib, vault, folder, *, cards_mode=False):
    vault = task.cli_path(vault)
    rel = Path(folder)
    if not vault.is_dir() or not vault.name or vault.name.startswith('.'):
        raise Conflict('请先建立 Vault 目录')
    if vault.is_relative_to(lib.root) or lib.root.is_relative_to(vault):
        raise Conflict('请使用与知识库分开的 Vault')
    if cards_mode and folder == '.':
        return vault
    if (not rel.parts or rel.anchor or '\\' in folder or ':' in folder
            or any(p.startswith('.') or p.casefold() == 'learning' for p in rel.parts)):
        raise Conflict('请选择 Vault 内的公开相对子目录')
    return task.safe(vault/rel)


def check_parent(path):
    for parent in path.parents:
        if parent.exists():
            if not parent.is_dir():
                raise Conflict(f'目录被文件占用 {parent}')
            break


def export(lib, args):
    cards_mode = getattr(args, 'cards', False)
    base = destination(lib, args.vault, args.folder, cards_mode=cards_mode)
    manifest = base/MANIFEST
    check_parent(manifest)
    before = navigation.current(manifest)
    old = json.loads(before) if before is not None else {}
    if before is not None and (not isinstance(old,dict) or set(old) != {'version','files'}
                               or old['version'] != 'video-notes-export-v1'
                               or not isinstance(old.get('files'),dict)):
        raise Conflict('导出清单格式不符')
    if before is not None and any(not isinstance(v,str) or len(v) != 64
                                  for v in old['files'].values()):
        raise Conflict('导出清单摘要格式不符')
    report = dict(target=str(base), mode='解除管理' if args.detach else '导出',
                  created=[], updated=[], conflicts=[], retained=[], unconfirmed=[])
    changes = []
    after = None
    if not args.detach:
        if cards_mode:
            import cards
            rendered = navigation.render(lib)
            public, pending = payload(lib, rendered)
            pages = cards.render(lib, public, rendered[2])
            report['unconfirmed'] = pending
        else:
            pages, report['unconfirmed'] = payload(lib)
        previous = old.get('files',{})
        files = {}
        for rel,data in sorted(pages.items()):
            name = rel.as_posix()
            path = base/rel
            check_parent(path)
            current = navigation.current(path)
            files[name] = digest(data)
            if current is not None and digest(current) != previous.get(name):
                report['conflicts'].append(name)
            elif current != data:
                report['created' if current is None else 'updated'].append(name)
                changes.append((path,current,data))
        # Never delete stale copies or adopt unrelated existing files.
        report['retained'] = sorted(previous.keys()-files.keys())
        after = json.dumps(dict(version='video-notes-export-v1',files=files),ensure_ascii=False,sort_keys=True).encode()
    if before != after:
        report['manifest'] = '移除' if args.detach else '更新'
        changes.append((manifest,before,after))
    if report['conflicts']:
        return report
    token = digest(json.dumps([str(lib.root), report, digest(before), digest(after)],
                              sort_keys=True).encode())
    if args.apply is None:
        report['token'] = token
        report['status'] = '仅预览'
    else:
        if args.apply != token:
            raise Conflict('预览不匹配，请重新预览')
        for change in changes:
            navigation.replace(*change)
        report['status'] = '已应用'
    return report
