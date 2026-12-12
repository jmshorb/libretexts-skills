#!/usr/bin/env python3
"""Scan LibreTexts page *source* (editor HTML) for math damage that renders quietly.

The MathJax audit (audit.mjs) finds math that does not display. This scan finds
the fingerprints of damage that often still displays, plus convention problems:

  mathjax_spans     MathJax output markup pasted back into the source
                    (<span class="mtext|mrow|msup|mn|mi|mo|...">). It hides
                    digits, minus signs and variables: ".67" for 1.67.
  size12            Old OpenStax equation-editor annotation: size 12{...} {}.
                    Usually repeats the value just before it.
  bare_decimal      A number starting with "." (often a lost leading digit).
  lost_variable     Prose with a hole where math was: "the vs. graph",
                    "Although varies", "\\( vs. \\(", empty \\(\\).
  dekiscript        "{{" in the source that is not a real template call. MindTouch
                    runs it as DekiScript and shows "ParseError: EOF expected".
  degree_tex        Degrees written ^{\\circ}, ^\\circ or ^{o} (read aloud badly).
  plain_power       Powers typed as text outside math: 50.0x10^9 W.
  tex_outside_math  TeX commands in text with no delimiters around them.
  unbalanced        \\( / \\) or \\[ / \\] counts that do not match in a block.

Usage:
  python3 scan.py page.html [more.html ...]          human-readable report
  python3 scan.py --json page.html                   JSON lines
  python3 scan.py --summary-html summary.txt          text of a page summary property

Exit status 1 when anything is found. Standard library only.
"""
from __future__ import annotations

import html as H
import json
import re
import sys

MATH = re.compile(r'\\\((.*?)\\\)|\\\[(.*?)\\\]|\$\$(.*?)\$\$', re.S)
BLOCK = re.compile(r'<(p|li|td|th|dd|dt|h[1-6]|figcaption|caption|div)\b[^>]*>(.*?)</\1>', re.S | re.I)
TAG = re.compile(r'<[^>]+>')

CHECKS = [
    ('mathjax_spans', re.compile(
        r'<span[^>]*class="[^"]*\b(?:mtext|mrow|msup|msub|msubsup|mn|mi|mo|mfrac|mstyle|mspace|msqrt|mroot|'
        r'mover|munder|munderover|mtable|mtr|mtd|menclose|mpadded|mjx-[a-z-]+|MathJax[^"]*)\b')),
    ('size12', re.compile(r'size\s*\d+\s*\{|\brSup\s*\{|\brSub\s*\{|\bital\s*\{')),
    ('dekiscript', re.compile(r'\{\{(?!\s*template\.|\s*wiki\.|\s*page\.|\s*user\.|\s*site\.)')),
    ('degree_tex', re.compile(r'\^\s*\{\s*\\circ\s*\}|\^\s*\\circ(?![A-Za-z])|\^\s*\{\s*o\s*\}|(?<=\d)\^o(?![A-Za-z])')),
]
TEXT_CHECKS = [
    ('bare_decimal', re.compile(r'(?:^|(?<=[\s(=,;:<>\[{−-]))\.\d+(?!\.\d)')),
    ('lost_variable', re.compile(
        r'\bthe\s+vs\.|\b(?:a|the|of)\s+vs\.\s+(?:graph|plot)|\bAlthough\s+varies\b|\bwhere\s+is\s+the\b(?=\s*[,.])|'
        r'\(\s*\)|\bthen\s+=|^\s*=\s|\s=\s*[,.]')),
    ('plain_power', re.compile(r'\d\s*[x×*]\s*10\^\s*\{?[−-]?\d+\}?|\b10\^\s*\{?[−-]?\d+\}?(?=\s*[A-Za-z])')),
    ('tex_outside_math', re.compile(r'\\(?:frac|times|mathrm|text|cdot|sqrt|alpha|beta|gamma|delta|theta|omega|pi|mu|Delta|left|right|circ)\b')),
]
EMPTY_MATH = re.compile(r'\\\(\s*\\\)|\\\[\s*\\\]')


def strip_math(s: str) -> str:
    return MATH.sub(' \u2063 ', s)


def context(s: str, a: int, b: int, n: int = 70) -> str:
    return re.sub(r'\s+', ' ', s[max(0, a - n):b + n]).strip()


def scan(src: str) -> list[dict]:
    out = []
    raw = H.unescape(src) if '&lt;' not in src[:2000] else src
    for kind, rx in CHECKS:
        for m in rx.finditer(src):
            before = H.unescape(TAG.sub('', src[max(0, m.start() - 600):m.start()]))[-90:]
            after = H.unescape(TAG.sub('', src[m.start():m.end() + 600]))[:90]
            out.append({'kind': kind, 'at': m.start(), 'match': m.group(0)[:60],
                        'context': re.sub(r'\s+', ' ', before + after).strip()})
    for bm in BLOCK.finditer(src):
        inner = bm.group(2)
        if re.search(r'<(p|li|td|div)\b', inner, re.I):
            continue  # nested blocks: the inner ones are scanned on their own
        text = H.unescape(TAG.sub('', inner))
        for d_open, d_close, name in ((r'\(', r'\)', 'inline'), (r'\[', r'\]', 'display')):
            o, c = text.count(d_open), text.count(d_close)
            if o != c:
                out.append({'kind': 'unbalanced', 'at': bm.start(), 'match': f'{name} {o} open / {c} close',
                            'context': re.sub(r'\s+', ' ', text).strip()[:240]})
        for m in EMPTY_MATH.finditer(text):
            out.append({'kind': 'lost_variable', 'at': bm.start(), 'match': m.group(0),
                        'context': context(text, m.start(), m.end())})
        prose = strip_math(text)
        for kind, rx in TEXT_CHECKS:
            for m in rx.finditer(prose):
                if kind == 'bare_decimal' and re.match(r'\.\d+\s*(?:caliber|com|org|net|edu)\b', prose[m.start():]):
                    continue
                out.append({'kind': kind, 'at': bm.start(), 'match': m.group(0).strip()[:60],
                            'context': context(prose, m.start(), m.end()).replace('\u2063', '[math]')})
        for mm in MATH.finditer(text):
            tex = next(g for g in mm.groups() if g is not None)
            for m in re.finditer(r'(?:^|(?<=[\s(=,{+−-]))\.\d', tex):
                out.append({'kind': 'bare_decimal', 'at': bm.start(), 'match': tex[max(0, m.start() - 10):m.end() + 10],
                            'context': context(text, mm.start(), mm.end())})
    # One finding per cluster of pasted MathJax spans (they come in runs).
    spans = sorted((f for f in out if f['kind'] == 'mathjax_spans'), key=lambda f: f['at'])
    merged = []
    for f in spans:
        if merged and f['at'] - merged[-1]['last'] < 400:
            merged[-1]['last'] = f['at']
            merged[-1]['spans'] += 1
        else:
            merged.append(dict(f, last=f['at'], spans=1))
    for f in merged:
        f['match'] = f"{f.pop('spans')} pasted MathJax span(s)"
        f.pop('last')
    out = [f for f in out if f['kind'] != 'mathjax_spans'] + merged
    seen, uniq = set(), []
    for f in sorted(out, key=lambda f: f['at']):
        k = (f['kind'], f['match'], f['context'][:80])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq


def main(argv: list[str]) -> int:
    as_json = '--json' in argv
    files = [a for a in argv if not a.startswith('--')]
    if not files:
        print(__doc__)
        return 2
    found = 0
    for f in files:
        src = open(f, encoding='utf-8', errors='replace').read()
        res = scan(src)
        found += len(res)
        if as_json:
            print(json.dumps({'file': f, 'findings': res}, ensure_ascii=False))
            continue
        print(f'== {f}: {len(res)} finding(s)')
        for r in res:
            print(f"  [{r['kind']}] {r['match']!r}\n      … {r['context']}")
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
