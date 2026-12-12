#!/usr/bin/env python3
"""Repair math that does not render, block by block, and prove each repair with MathJax.

For every block (<p>, <li>, <td>, <dd>, caption, heading ...) whose math fails
the MathJax audit, fixer.py tries rule-based repairs: missing or mistyped
delimiters (\\( \\) \\[ \\] $$), split environments, lost backslashes, typo'd
macros, tags inside math. Each rule is marked:

  safe    mechanical, meaning unchanged (e.g. "\\] typed where \\[ opens")
  review  a guess about the author's intent (e.g. where an equation ends)

A repair is kept only if the block then renders with no errors and no raw TeX.
Verdicts:  auto (all rules safe, renders)  review (renders, some guesses)
           stuck (still broken: needs a person reading the context)

Usage:
  python3 repair.py page.html -o fixed.html [--report report.json] [--include-review]

By default only "auto" repairs go into fixed.html. Review the rest in the
report and apply them by hand, with context, before saving to the live page.
Needs audit.mjs and its MathJax install (setup.sh).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fixer import repair  # noqa: E402

BLOCK = re.compile(r'<(p|li|td|th|dd|dt|h[1-6]|figcaption|caption)\b[^>]*>.*?</\1>', re.S | re.I)
WRAP = '<html><body><section class="mt-content-container">{}</section></body></html>'


def audit(htmls: list[str]) -> list[dict]:
    with tempfile.TemporaryDirectory() as d:
        jobs = []
        for i, h in enumerate(htmls):
            p = os.path.join(d, f'{i}.html')
            open(p, 'w', encoding='utf-8').write(WRAP.format(h))
            jobs.append(json.dumps({'url': str(i), 'path': p}))
        r = subprocess.run(['node', os.path.join(HERE, 'audit.mjs')], input='\n'.join(jobs) + '\n',
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr.strip() or 'audit.mjs failed')
        res = {j['url']: j for j in map(json.loads, r.stdout.splitlines())}
        return [res[str(i)] for i in range(len(htmls))]


def main(argv):
    if not argv or argv[0].startswith('-'):
        print(__doc__)
        return 2
    src = open(argv[0], encoding='utf-8').read()
    blocks = [m for m in BLOCK.finditer(src) if not re.search(r'<(p|li|td)\b', m.group(0)[3:], re.I)]
    before = audit([m.group(0) for m in blocks])
    labels = set(re.findall(r'\\label\{([^}]+)\}', src))
    items, fixed_html = [], []
    for m, b in zip(blocks, before):
        fs = b.get('findings', [])
        if b.get('ok') and not fs:
            continue
        msgs = [f.get('message') for f in fs if f.get('message')]
        dup = [x.group(1) for s in msgs for x in [re.match(r"Label '([^']+)' multiply defined", s)] if x]
        fx = repair(m.group(0), msgs, labels, dup)
        items.append({'at': m.start(), 'before': m.group(0), 'after': fx.result(), 'rules': fx.applied,
                      'blockers': fx.blockers, 'before_findings': fs})
        fixed_html.append(fx.result())
    after = audit(fixed_html) if fixed_html else []
    for it, a in zip(items, after):
        it['after_findings'] = a.get('findings', [{'kind': 'audit_error', 'message': a.get('error')}])
        ok = a.get('ok') and not it['after_findings'] and it['rules'] and not it['blockers']
        it['verdict'] = ('auto' if all(c == 'safe' for _, c in it['rules']) else 'review') if ok else 'stuck'
    take = {'auto', 'review'} if '--include-review' in argv else {'auto'}
    out = src
    for it in sorted(items, key=lambda x: -x['at']):
        if it['verdict'] in take:
            out = out[:it['at']] + it['after'] + out[it['at'] + len(it['before']):]
    if out.count('{{') > src.count('{{'):
        sys.exit('refusing: repairs would add "{{" (DekiScript)')
    if '-o' in argv:
        open(argv[argv.index('-o') + 1], 'w', encoding='utf-8').write(out)
    if '--report' in argv:
        json.dump(items, open(argv[argv.index('--report') + 1], 'w'), ensure_ascii=False, indent=1)
    n = {k: sum(1 for i in items if i['verdict'] == k) for k in ('auto', 'review', 'stuck')}
    for it in items:
        print(f"[{it['verdict']}] {', '.join(r for r, _ in it['rules']) or 'no rule applied'}")
        print(f"   - {re.sub(r'<[^>]+>', '', it['before'])[:160]}")
        if it['verdict'] != 'stuck':
            print(f"   + {re.sub(r'<[^>]+>', '', it['after'])[:160]}")
        else:
            why = it['blockers'] or [f.get('message') or f.get('kind') for f in it['after_findings']] or ['no rule matched']
            print(f"   ! {why[0]}")
    print(f"{len(items)} broken block(s): {n['auto']} auto, {n['review']} review, {n['stuck']} stuck"
          + (f"; wrote {argv[argv.index('-o') + 1]}" if '-o' in argv else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
