"""Shared inline Markdown image references. Files stay directly below images/."""
import re
from urllib.parse import unquote

import task


START = re.compile(r'(?<!\\)!\[(?:\\.|[^\]\\])*\]\(')
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})')
STAMP = re.compile(r'images/\d+-(\d+)-([0-5]\d)-([0-5]\d)-(.+)\.jpg')


def prose(lines):
    """Keep line positions while excluding fenced, indented and inline code."""
    fence = None
    for line in lines:
        match = FENCE.match(line)
        if fence:
            if (match and match[1][0] == fence[0] and len(match[1]) >= len(fence)
                    and not line[match.end():].strip()):
                fence = None
            yield ''
        elif match:
            fence = match[1]
            yield ''
        elif line.startswith(('    ', '\t')):
            yield ''
        else:
            yield re.sub(r'(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)', ' ', line)


def canonical(raw, base):
    raw = raw.strip()
    if raw.startswith('<') and raw.endswith('>'):
        raw = raw[1:-1]
    raw = re.sub(r'\\([() ])', r'\1', raw)
    try:
        ref = unquote(raw, errors='strict')
    except UnicodeError as exc:
        raise ValueError(f'图片路径编码无效 {raw}') from exc
    if ref.startswith('./'):
        ref = ref[2:]
    if (not re.fullmatch(r'images/[^/\\:*?"<>|\x00-\x1f\x7f]+\.jpg', ref)
            or re.search(r'%[0-9a-fA-F]{2}', ref)):
        raise ValueError(f'非法图片路径 {raw}，请使用 images/文件名.jpg')
    task.safe(base/ref)
    return ref


def spans(line):
    pos = 0
    while match := START.search(line, pos):
        start = pos = match.end()
        depth = 1
        while pos < len(line) and depth:
            if line[pos] == '\\':
                pos += 2
                continue
            if line[pos] == '(':
                depth += 1
            elif line[pos] == ')':
                depth -= 1
            pos += 1
        if depth:
            raise ValueError(f'图片路径括号未闭合 {line[start:]}')
        yield start, pos-1


def references(line, base):
    for start, end in spans(line):
        yield canonical(line[start:end], base)


def slug(label):
    name = re.sub(r'[^\w.-]+', '-', label).strip('.-_')
    return name[:50] or '帧'
