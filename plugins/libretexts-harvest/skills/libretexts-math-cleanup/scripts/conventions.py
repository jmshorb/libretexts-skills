#!/usr/bin/env python3
"""Rewrite degrees and temperatures inside math to the LibreTexts accessible forms.

  2850^{\\circ}C, 20^\\circ \\mathrm{C}, 95^o \\, F   ->  {2850°\\textrm{C}}, {20°\\textrm{C}}, {95°\\textrm{F}}
  J/kg \\cdot ^{\\circ}C                            ->  J/kg \\cdot {°\\textrm{C}}
  30^{\\circ}, \\cos(-90^{o})                       ->  {30°}, \\cos({-90°})

Screen readers then say "2850 degrees cap C" and "30 degrees" instead of
"2850 to the circ power C". Only text inside \\( \\), \\[ \\] and $$ $$ changes.

Safety rules built in (each one comes from a real incident):
  * Never adds "{{" (MindTouch runs it as DekiScript: "ParseError: EOF expected").
    A temperature that was already braced, {273^{o} C}, becomes {273°\\textrm{C}},
    not {{273°\\textrm{C}}}.
  * Skips math that contains HTML tags, nested delimiters or is > 3000 chars:
    those need a person (see fixer.py / repair.py).
  * Leaves variables alone: x^{\\circ}C and 5^{\\circ}Cat are not changed.

Usage:
  python3 conventions.py page.html -o fixed.html [--report changes.json]
  python3 conventions.py --test
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signs import brace  # noqa: E402

NUM = r'-?\d[\d,]*(?:\.\d+)?(?:\s*\\times\s*\{?\s*10\^\{?[−\-–]?\d+\}?\s*\}?)?'
DEGM = (r'\s*(?:\\[;,:!]\s*)?(?:\^\s*\{\s*o\s*\}|\^o(?![A-Za-z])|\^\s*\{\s*\\circ\s*\}|\^\s*\\circ(?![a-zA-Z])'
        r'|\^\s*\{\s*°\s*\}|°)')
UNIT = (r'\s*(?:\\[;,:!]\s*)?(?:\\mathrm\s*\{\s*([CFK])\s*\}|\\text(?:rm)?\s*\{\s*([CFK])\s*\}|\\rm\s+([CFK])|([CFK]))'
        r'(?![A-Za-z])')
T_NUM = re.compile(r'(?<![\w.^_\\])(' + NUM + ')' + DEGM + UNIT)
T_BARE = re.compile(r'(\\cdot|/)(\s*)' + DEGM.replace(r'\s*', '', 1) + UNIT)
O_NORM = re.compile(r'(?<=[\d.])(\s*)\^\s*(?:\{\s*o\s*\}|o(?![A-Za-z]))')
DOUBLED = re.compile(r'\{\{([^{}]*°(?:\\textrm\{[CFK]\})?)\}\}')
MATH = re.compile(r'\\\((.*?)\\\)|\$\$(.*?)\$\$|\\\[(.*?)\\\]', re.S)
HAS_DEG = re.compile(r'°|\\circ|\^\s*\{?\s*o\b')


def _unit(m, k):
    return next(g for g in m.groups()[k:] if g)


def temps(t: str) -> str:
    t = T_NUM.sub(lambda m: '{' + m.group(1).strip() + '°\\textrm{' + _unit(m, 1) + '}}', t)
    t = T_BARE.sub(lambda m: m.group(1) + m.group(2) + '{°\\textrm{' + _unit(m, 2) + '}}', t)
    return DOUBLED.sub(r'{\1}', t)


TEMP_FORM = re.compile(r'\{[^{}]*°\\textrm\{[CFK]\}\}|°\\textrm\{[CFK]\}')


def angles(t: str) -> str:
    # Hide finished temperature forms so brace() cannot re-brace their number:
    # that is how {2850°\textrm{C}} became {{2850°}\textrm{C}} in December 2026.
    kept = []

    def hide(m):
        kept.append(m.group(0))
        return f'\uE000{len(kept) - 1}\uE001'

    h = TEMP_FORM.sub(hide, t)
    n = O_NORM.sub(lambda m: m.group(1) + '^{\\circ}', h)
    b, _ = brace(n, degrees_only=True)
    if b == n:
        return t
    b = re.sub('\uE000(\\d+)\uE001', lambda m: kept[int(m.group(1))], b)
    return DOUBLED.sub(r'{\1}', b)


def fix_tex(tex: str) -> str:
    new = angles(temps(tex))
    if new.count('{{') > tex.count('{{'):
        return tex  # never introduce DekiScript braces
    return new


def fix_page(src: str) -> tuple[str, list[dict]]:
    changes = []

    def sub(m):
        g = next(k for k in (1, 2, 3) if m.group(k) is not None)
        tex = m.group(g)
        if len(tex) > 3000 or '<' in tex or re.search(r'(?<!\\)\\[()\[\]]', tex):
            return m.group(0)
        raw = html.unescape(tex)
        if not HAS_DEG.search(raw):
            return m.group(0)
        new = fix_tex(raw)
        if new == raw:
            return m.group(0)
        out = new if tex == raw else html.escape(new, quote=False)
        whole = m.group(0)
        res = whole[:m.start(g) - m.start()] + out + whole[m.end(g) - m.start():]
        changes.append({'old': whole, 'new': res})
        return res

    out = MATH.sub(sub, src)
    assert out.count('{{') <= src.count('{{'), 'refusing to add {{'
    return out, changes


TESTS = [
    (r'2850^{\circ}C', r'{2850°\textrm{C}}'),
    (r'(20^\circ \mathrm{C})', r'({20°\textrm{C}})'),
    (r'1.5\times{10^{7}}^{\circ}C', r'{1.5\times{10^{7}}°\textrm{C}}'),
    (r'J/kg \cdot ^{\circ}C', r'J/kg \cdot {°\textrm{C}}'),
    (r'10^{-3} /^{\circ}C', r'10^{-3} /{°\textrm{C}}'),
    (r'100^{\circ} C - 34^{\circ} C', r'{100°\textrm{C}} - {34°\textrm{C}}'),
    (r'95^o \, F', r'{95°\textrm{F}}'),
    (r'{273 \;^{o} C}', r'{273°\textrm{C}}'),
    (r'\frac{T_C}{273^{\circ}C}', r'\frac{T_C}{273°\textrm{C}}'),
    (r'x^{\circ}C', r'x^{\circ}C'),
    (r'5^{\circ}Cat', r'5^{\circ}Cat'),
]


def selftest() -> int:
    bad = 0
    for a, want in TESTS:
        got = fix_tex(a)
        if got != want:
            bad += 1
            print(f'FAIL {a!r}: got {got!r}, want {want!r}')
    for a, want in [(r'\(30^{\circ}\)', '{30°}'), (r'\(\cos (-90^{o})\)', '{-90°}')]:
        got, _ = fix_page(a)
        if want not in got:
            bad += 1
            print(f'FAIL page {a!r}: got {got!r}')
    print('ok' if not bad else f'{bad} failure(s)')
    return 1 if bad else 0


def main(argv):
    if '--test' in argv:
        return selftest()
    if not argv or argv[0].startswith('-'):
        print(__doc__)
        return 2
    src = open(argv[0], encoding='utf-8').read()
    out, changes = fix_page(src)
    dest = argv[argv.index('-o') + 1] if '-o' in argv else None
    if dest:
        open(dest, 'w', encoding='utf-8').write(out)
    if '--report' in argv:
        json.dump(changes, open(argv[argv.index('--report') + 1], 'w'), ensure_ascii=False, indent=1)
    for c in changes:
        print(f"- {c['old'][:100]}\n+ {c['new'][:100]}")
    print(f'{len(changes)} change(s)' + (f', written to {dest}' if dest else ' (dry run: pass -o to write)'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
