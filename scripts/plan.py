"""Generate the shared extraction and writing plan."""
import argparse
import json

PRESETS = {
    'talk': ('auto', 1280, 'interval', 48),
    'screen': ('auto', 1920, 'interval', 64),
    'board': ('auto', 1920, 'interval', 72),
    'math-code': ('auto', 1920, 'stable', 150),
}
DEPTH = {'quick': (1,5,5), 'standard': (10,14,15), 'deep': (1,20,20)}
LIMITS = dict(sheet=3, frame=6, crop=4, total=9)


def build(depth, kind, preset=None, zero=False, reason='', choice='original', b5_excel=False):
    if b5_excel and (kind != 'tutorial' or choice != 'original'):
        raise ValueError('B5 仅适用于原目标 Excel 教程')
    if zero and kind != 'interview':
        raise ValueError('仅纯访谈可选零图')
    if kind == 'math-code':
        preset = 'math-code'
    preset = preset or {'tutorial':'screen','explainer':'board'}.get(kind, 'talk')
    zero = zero or choice == "text"
    low, target, high = (0,0,0) if zero else DEPTH[depth]
    extract = dict(zip(('every','width','mode','maxf'), PRESETS[preset]))
    return dict(delivery=dict(original="text" if zero and choice=="original" else "illustrated",
                              choice=choice, height=1080 if kind in ("tutorial","math-code") else 720),
                depth=depth, kind=kind, preset=preset, extract=extract,
                images=dict(min=low,target=target,max=high,reason=reason.strip()),
                reads=LIMITS, **({"benchmark":"b5-excel"} if b5_excel else {}), strict_code=preset=='math-code')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('depth', choices=DEPTH)
    ap.add_argument('kind', choices=['tutorial','explainer','opinion','interview','math-code'])
    ap.add_argument('--preset',choices=PRESETS)
    ap.add_argument('--choice', choices=['original','preview','text'],default='original')
    ap.add_argument('--b5-excel', action='store_true', help='仅限 B5 Excel 第三版，读图超额记录为警告')
    ap.add_argument('--zero',action='store_true')
    ap.add_argument('--reason',default='')
    args = ap.parse_args()
    try:
        print(json.dumps(build(**vars(args)), ensure_ascii=False, indent=2))
    except ValueError as exc:
        ap.error(str(exc))
