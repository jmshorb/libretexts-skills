"""Rule-based repair of LibreTexts math blocks.

Works on one block's HTML. Tags are swapped for single private-use characters
so text rules see delimiters that are split by tags; afterwards tags inside math
are hoisted outside it. Every rule records (name, confidence) where confidence is
'safe' (mechanical delimiter/markup repair, meaning unchanged) or 'review'
(a guess about what the author meant).
"""
from __future__ import annotations

import re

TAG_BASE = 0xF0000
PH = re.compile(r'[\U000F0000-\U000FFFFD]')
MJX_LEFTOVER = re.compile(r'class="[^"]*\b(?:mtext|msup|msub|mfrac|mrow|mjx-[a-z]+|MathJax[^"]*)\b')
KNOWN = set('''frac dfrac tfrac sqrt bar vec hat dot ddot overline underline displaystyle text mathrm mathbf mathit
mathcal left right cdot cdotp times div pm mp leq geq neq approx sim propto infty partial nabla int iint oint sum prod
lim log ln exp sin cos tan sec csc cot arcsin arccos arctan sinh cosh tanh alpha beta gamma delta epsilon varepsilon
zeta eta theta vartheta iota kappa lambda mu nu xi pi rho sigma tau upsilon phi varphi chi psi omega Gamma Delta Theta
Lambda Xi Pi Sigma Upsilon Phi Psi Omega Rightarrow rightarrow leftarrow Leftarrow leftrightarrow to ldotp ldots cdots
quad qquad space nonumber label ref PageIndex parallel perp angle circ degree hbar ell prime begin end ce'''.split())


def _tok(html: str):
    tags: list[str] = []

    def sub(m):
        tags.append(m.group(0))
        return chr(TAG_BASE + len(tags) - 1)

    return re.sub(r'<[^>]+>', sub, html), tags


def _untok(s: str, tags: list[str]) -> str:
    return PH.sub(lambda m: tags[ord(m.group(0)) - TAG_BASE], s)


class Fixer:
    def __init__(self, html: str):
        self.orig = html
        self.s, self.tags = _tok(html)
        self.applied: list[tuple[str, str]] = []
        self.blockers: list[str] = []
        if MJX_LEFTOVER.search(html):
            self.blockers.append('Leftover rendered MathJax markup: part of the equation text was lost, so it cannot be rebuilt from the page.')

    # -- helpers -------------------------------------------------------
    def note(self, name, conf):
        if (name, conf) not in self.applied:
            self.applied.append((name, conf))

    def edit(self, start, end, new, name, conf):
        self.s = self.s[:start] + new + self.s[end:]
        self.note(name, conf)

    def visible(self, a, b):
        return PH.sub('', self.s[a:b])

    # -- rules ---------------------------------------------------------
    def fix_bracket_typos(self):
        """10^[4} -> 10^{4}: a [ typed for { in a super/subscript."""
        new, n = re.subn(r'([\^_])\[([^\]{}\s]{1,8})\}', r'\1{\2}', self.s)
        if n:
            self.s = new
            self.note('Typed [ for { in an exponent', 'safe')

    def fix_split_environment(self):
        """\\[ \\begin{align*} a \\] \\[ b \\end{align*} \\] -> one display."""
        pat = re.compile(r'(\\begin\{(\w+\*?)\}(?:(?!\\end\{\2\}).)*?)\\\]\s*' + PH.pattern + r'*\s*\\\[', re.S)
        while True:
            m = pat.search(self.s)
            if not m:
                break
            self.edit(m.start(), m.end(), m.group(1), 'Rejoined an environment split across two displays', 'safe')

    def fix_double_openers(self):
        new, n = re.subn(r'\\\((\s*\\\()+', r'\\(', self.s)
        if n:
            self.s = new
            self.note('Removed a doubled \\(', 'safe')

    def fix_display_inline_mix(self):
        """\\[ … \\) with no \\] anywhere after: the closer was typed as the inline one."""
        for m in reversed(list(re.finditer(r'(?<!\\)\\\[', self.s))):
            rest = self.s[m.end():]
            if re.search(r'(?<!\\)\\\]|\$\$', rest):
                continue
            c = re.search(r'(?<!\\)\\\)', rest)
            if c and not re.search(r'(?<!\\)\\\(', rest[:c.start()]):
                p = m.end() + c.start()
                self.edit(p, p + 2, '\\]', '\\) typed where \\] closes a display', 'safe')

    def fix_display_braces(self):
        for a, b in sorted(self._display_regions(), reverse=True):
            body = self.s[a:b]
            d = sum(1 if t == '{' else -1 for t in re.findall(r'(?<!\\)[{}]', body))
            if d > 0:
                pos = self._brace_insert_point(a + 2, b - 2)
                self.edit(pos, pos, '}', 'Added a missing } (an open brace hid the closing delimiter)', 'review')

    def fix_display(self):
        """Pair display delimiters (\\[ \\] $$) in order and make each pair match."""
        toks = [(m.start(), m.group(0)) for m in re.finditer(r'(?<!\\)\\\[|(?<!\\)\\\]|\$\$', self.s)]
        edits = []  # (pos, oldlen, new, name, conf)
        i = 0
        while i < len(toks):
            pos, t = toks[i]
            if t == '\\]':
                later = [x for x in toks[i + 1:] if x[1] in ('\\]', '$$')]
                if later:
                    edits.append((pos, 2, '\\[', '\\] typed where \\[ opens a display', 'safe'))
                    t = '\\['
                else:
                    # orphan closer: a bare [ earlier is the opener
                    seg_start = edits[-1][0] if edits else 0
                    j = self.s.rfind('[', seg_start, pos)
                    if j >= 0 and (j == 0 or self.s[j - 1] != '\\'):
                        edits.append((j, 1, '\\[', 'Missing \\ on a display opener', 'safe'))
                    else:
                        edits.append((self._text_start(pos), 0, '\\[', 'Inserted a missing display opener', 'review'))
                    i += 1
                    continue
            # t is an opener now
            if i + 1 < len(toks):
                cpos, c = toks[i + 1]
                want = '$$' if t == '$$' else '\\]'
                if c != want:
                    if t == '$$' and c == '\\]':
                        edits.append((pos, 2, '\\[', 'Mismatched display delimiters ($$ … \\])', 'safe'))
                    elif c == '\\[':
                        edits.append((cpos, 2, '\\]', '\\[ typed where \\] closes a display', 'safe'))
                    else:
                        edits.append((cpos, 2, want, 'Mismatched display delimiters (\\[ … $$)', 'safe'))
                i += 2
            else:
                end = self._text_end(len(self.s))
                edits.append((end, 0, '$$' if t == '$$' else '\\]', 'Added a missing display closer', 'review'))
                i += 1
        for pos, ln, new, name, conf in sorted(edits, key=lambda e: -e[0]):
            self.edit(pos, pos + ln, new, name, conf)

    def _display_regions(self):
        regs, opener = [], None
        for m in re.finditer(r'(?<!\\)\\\[|(?<!\\)\\\]|\$\$', self.s):
            if opener is None:
                opener = m.start()
            else:
                regs.append((opener, m.end()))
                opener = None
        return regs

    STOP = {'in', 'of', 'to', 'at', 'is', 'as', 'by', 'on', 'or', 'an', 'be', 'if', 'it', 'we', 'so', 'no', 'up', 'and', 'the', 'for'}

    def _mathy(self, tok):
        t = tok.strip(',;:.')
        if not t:
            return False
        if re.search(r'[\\^_=/+\-−×·{}\[\]0-9<>±]', t):
            return True
        bare = t.strip('()')
        if bare in ('sin', 'cos', 'tan', 'ln', 'log', 'exp'):
            return True
        return bool(re.fullmatch(r'[A-Za-z]{1,2}', bare)) and bare.lower() not in self.STOP

    def _tokens(self, a, b):
        """Whitespace tokens in s[a:b] (brace groups kept whole); stops at tags."""
        out, i, depth, start = [], a, 0, None
        while i < b:
            ch = self.s[i]
            if PH.match(ch):
                if start is not None:
                    out.append((start, i))
                out.append((i, None))  # tag boundary
                start = None
            elif ch.isspace() and depth == 0:
                if start is not None:
                    out.append((start, i))
                start = None
            else:
                if start is None:
                    start = i
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth = max(0, depth - 1)
            i += 1
        if start is not None:
            out.append((start, b))
        return out

    def _text_start(self, pos, floor=0):
        """Start of the run of math-looking words that ends at pos."""
        j = pos
        for a, e in reversed(self._tokens(floor, pos)):
            if e is None or not self._mathy(self.s[a:e]):
                break
            j = a
        return j

    def _run_end(self, a, b):
        """End of the run of math-looking words that starts at a."""
        j = a
        for s0, e in self._tokens(a, b):
            if e is None or not self._mathy(self.s[s0:e]):
                break
            j = e
        while j > a and self.s[j - 1] in ';:,.':
            j -= 1
        return j

    def _text_end(self, limit):
        j = limit
        while j > 0 and (self.s[j - 1].isspace() or PH.match(self.s[j - 1])):
            j -= 1
        while j > 0 and self.s[j - 1] in ';:,.':
            j -= 1
        return j

    def fix_inline(self):
        """Pair \\( \\) outside display math, repairing typo'd and missing delimiters."""
        for _ in range(40):  # each pass fixes one problem, then rescans
            if not self._inline_pass():
                return

    @staticmethod
    def _paren_score(s):
        """How unbalanced the ordinary ( ) outside math are: lower is better."""
        t = re.sub(r'\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)', ' ', s, flags=re.S)
        t = re.sub(r'\\[()\[\]]', ' ', t)
        depth, dips = 0, 0
        for ch in t:
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth < 0:
                    dips += 1
                    depth = 0
        return depth + dips

    def _keeps_parens(self, a, b, replace_new, insert_at, insert_new):
        """True when inserting a delimiter beside a paren balances the text better than replacing it."""
        rep = self.s[:a] + replace_new + self.s[b:]
        ins = self.s[:insert_at] + insert_new + self.s[insert_at:]
        return self._paren_score(ins) < self._paren_score(rep)

    def _inline_pass(self) -> bool:
        regs = self._display_regions()
        in_disp = lambda p: any(a <= p < b for a, b in regs)
        toks = [(m.start(), m.group(0)) for m in re.finditer(r'(?<!\\)\\\(|(?<!\\)\\\)', self.s) if not in_disp(m.start())]
        opener, last_close = None, 0
        for pos, t in toks:
            if t == '\\(' and opener is None:
                opener = pos
            elif t == '\\)' and opener is not None:
                if self._fix_braces(opener, pos):
                    return True
                opener, last_close = None, pos + 2
            elif t == '\\(' and opener is not None:
                return self._close_before(opener, pos)
            elif t == '\\)' and opener is None:
                return self._open_before(last_close, pos)
        if opener is not None:
            seg_end = min([a for a, _ in regs if a > opener] or [len(self.s)])
            return self._close_unclosed(opener, seg_end)
        return False

    def _fix_braces(self, a, b) -> bool:
        body = self.s[a + 2:b]
        depth = 0
        for m in re.finditer(r'\\[{}]|[{}]', body):
            if m.group(0) == '{':
                depth += 1
            elif m.group(0) == '}':
                depth -= 1
        if depth > 0:
            conf = 'safe' if re.search(r'\\PageIndex\{[^}]*$', body) else 'review'
            pos = self._brace_insert_point(a + 2, b)
            self.edit(pos, pos, '}', 'Added a missing } (an open brace hid the closing delimiter)', conf)
            return True
        return False

    def _brace_insert_point(self, a, b):
        stack = []
        i = a
        while i < b:
            if self.s.startswith('\\{', i) or self.s.startswith('\\}', i):
                i += 2
                continue
            ch = self.s[i]
            if ch == '{':
                stack.append(i)
            elif ch == '}' and stack:
                stack.pop()
            i += 1
        q = stack[-1]
        depth, i = 0, q + 1
        while i < b:
            ch = self.s[i]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
            elif depth == 0 and (ch in '=&' or self.s.startswith('\\right', i) or self.s.startswith('\\\\', i)):
                return i
            i += 1
        return b

    CLOSER_TYPOS = [
        (r'\|\)', '\\)', '|) typed for \\)'),
        (r'\\0(?=\s|$)', '\\)', '\\0 typed for \\) (same key as ")")'),
        (r'\\\.\)', '\\).', '\\.) typed for \\).'),
        (r'\\\.(?=\s|$)', '\\).', '\\. typed for \\).'),
        (r'\\_(?=\s)', '\\)', '\\_ typed for \\)'),
        (r'(?<!\\)\)_(?=\s)', '\\)', ')_ typed for \\)'),
        (r'\\\}(?=[\s,.;])', '\\)', '\\} typed for \\)'),
        (r'\\:', '\\):', '\\: typed for \\):'),
        (r'\\(?=[\U000F0000-\U000FFFFD]|\s|$)', '\\)', 'Closing \\) is missing its parenthesis'),
    ]

    def _find_closer_typo(self, a, b):
        sub = self.s[a:b]
        for pat, new, name in self.CLOSER_TYPOS:
            m = re.search(pat, sub)
            if m:
                return a + m.start(), a + m.end(), new, name
        # an unmatched ) after the opener
        depth = 0
        for k, ch in enumerate(sub):
            if ch == '(':
                depth += 1
            elif ch == ')':
                if depth == 0 and (k == 0 or sub[k - 1] != '\\'):
                    if self._keeps_parens(a + k, a + k + 1, '\\)', a + k, '\\)'):
                        return a + k, a + k, '\\)', 'Inserted \\) just inside a closing parenthesis'
                    return a + k, a + k + 1, '\\)', 'Missing \\ on a closing \\)'
                depth -= 1
        return None

    def _close_before(self, opener, nxt) -> bool:
        hit = self._find_closer_typo(opener + 2, nxt)
        if hit:
            self.edit(hit[0], hit[1], hit[2], hit[3], 'safe')
            return True
        m = re.match(r'\\\((\\displaystyle\s*)?(?=\s*[A-Za-z]{2,}[a-z]*\s+[a-z])', self.s[nxt:])
        if m:  # "\(\displaystyle is the density" -> a corrupted closer
            self.edit(nxt, nxt + m.end(), '\\) ', 'A second \\( was typed where \\) closes', 'review')
            return True
        end = self._run_end(opener + 2, nxt)
        if end <= opener + 2:
            end = nxt
        self.edit(end, end, '\\)', 'Inserted a missing \\) (end of equation guessed)', 'review')
        return True

    def _open_before(self, start, closer) -> bool:
        seg = self.s[start:closer]
        cands = [
            (r'\|\((?!.*\|\()', '\\(', '|( typed for \\(', 'safe'),
            (r'[\\|]9(?=\S)(?!.*[\\|]9)', '\\(', '\\9 typed for \\( (same key as "(")', 'safe'),
            (r'\\(?=\\[A-Za-z])(?!.*\\\\[A-Za-z])', '\\(', '\\\\ typed for \\(', 'safe'),
        ]
        for pat, new, name, conf in cands:
            m = re.search(pat, seg, re.S)
            if m:
                self.edit(start + m.start(), start + m.end(), new, name, conf)
                return True
        # "(\U\)" or "(\Rightarrow\)": the backslash slid to the wrong side of (
        m = re.search(r'\((\\)([A-Za-z]+)(\{[^{}]*\})?$', seg)
        if m:
            name = m.group(2)
            new = ('\\(\\' + name if name in KNOWN and len(name) > 2 else '\\(' + name) + (m.group(3) or '')
            self.edit(start + m.start(), closer, new, 'Backslash on the wrong side of (', 'safe')
            return True
        # an unmatched bare ( that hugs the math: "(x\\)", "( \\gamma\\)"
        depth = 0
        for k in range(len(seg) - 1, -1, -1):
            ch = seg[k]
            if ch == ')':
                depth += 1
            elif ch == '(' and (k == 0 or seg[k - 1] != '\\'):
                if depth == 0:
                    inner = re.sub(r'\{[^{}]*\}', '', seg[k + 1:]).strip()
                    if ' ' not in inner or seg[k + 1:].lstrip().startswith('\\'):
                        j = start + k
                        b = j - 1
                        while b >= 0 and PH.match(self.s[b]):
                            b -= 1
                        if b >= 0 and self.s[b] == '\\':  # stray backslash left before a tag
                            self.s = self.s[:b] + self.s[b + 1:]
                            j -= 1
                        if self._keeps_parens(j, j + 1, '\\(', j + 1, '\\('):
                            self.edit(j + 1, j + 1, '\\(', 'Inserted \\( just inside an opening parenthesis', 'safe')
                        else:
                            self.edit(j, j + 1, '\\(', 'Missing \\ on an opening \\(', 'safe')
                        return True
                    break
                depth -= 1
        p = self._text_start(closer, start)
        if p == closer:
            return False
        self.edit(p, p, '\\(', 'Inserted a missing \\( (start of equation guessed)', 'review')
        return True

    def _close_unclosed(self, opener, seg_end) -> bool:
        hit = self._find_closer_typo(opener + 2, seg_end)
        if hit:
            self.edit(hit[0], hit[1], hit[2], hit[3], 'safe')
            return True
        if not PH.sub('', self.s[opener + 2:seg_end]).strip():
            self.edit(opener, opener + 2, '', 'Deleted a stray \\( with nothing after it', 'safe')
            return True
        end = self._run_end(opener + 2, seg_end)
        if end <= opener + 2:
            return False
        self.edit(end, end, '\\)', 'Inserted a missing \\) (end of equation guessed)', 'review')
        return True

    def fix_bare_tex(self, page_labels):
        """TeX commands sitting in plain text with no delimiters at all."""
        regs = self._display_regions()
        inline = [(m.start(), m.end()) for m in re.finditer(r'\\\(.*?\\\)', self.s, re.S)]
        envs = [(m.start(), m.end()) for m in re.finditer(r'\\begin\{(\w+\*?)\}.*?\\end\{\1\}', self.s, re.S)]
        inside = lambda p: any(a <= p < b for a, b in regs + inline + envs)
        for m in reversed(list(re.finditer(r'\\[;,]', self.s))):
            if not inside(m.start()):
                self.edit(m.start(), m.end(), ' ', 'TeX spacing (\\; or \\,) left in plain text', 'safe')
        for m in reversed(list(re.finditer(r'\\red\{([^}]+)\}', self.s))):
            if not inside(m.start()) and m.group(1) in page_labels:
                self.edit(m.start(), m.end(), '\\ref{%s}' % m.group(1), '\\red typed for \\ref (equation link)', 'safe')
        pat = re.compile(r'(?:[A-Za-z0-9]+\s*)?\\(cdot|times|pm|Rightarrow)\s*[A-Za-z0-9]+'
                         r'|\\(?:ln|log|sin|cos)\s+[\U000F0000-\U000FFFFD]*[A-Za-z][\U000F0000-\U000FFFFD]*'
                         r'|\\(?:mathbf|vec|hat|bar|varepsilon)(?:\{[^}]*\})?')
        for m in reversed(list(pat.finditer(self.s))):
            if inside(m.start()) or self.s[m.start() - 1:m.start()] == '\\':
                continue
            new = '\\(%s\\)' % m.group(0).strip()
            a = m.start()
            g = re.match(r'\\(varepsilon|epsilon)', m.group(0))
            while g and a > 0 and self.s[a - 1] in 'εϵ':  # duplicated plain-text copy of the symbol
                a -= 1
            self.edit(a, m.end(), new, 'Wrapped bare TeX in \\( \\)', 'review')

    def fix_lost_backslash(self):
        names = '|'.join(sorted((k for k in KNOWN if len(k) >= 4), key=len, reverse=True))
        pat = re.compile(r'(?<![\\A-Za-z])(' + names + r')(?=\{)')
        for m in reversed(list(re.finditer(r'(?<!\\)\\\((.*?)(?<!\\)\\\)', self.s, re.S))):
            body = m.group(1)
            new = pat.sub(lambda g: '\\' + g.group(1), body)
            if new != body:
                self.s = self.s[:m.start(1)] + new + self.s[m.end(1):]
                self.note('Command lost its backslash (mathbf{v} → \\mathbf{v})', 'review')

    def fix_macros(self, messages):
        for msg in dict.fromkeys(messages):
            m = re.match(r'Undefined control sequence \\([A-Za-z]+)', msg)
            if not m:
                continue
            bad = m.group(1)
            if len(bad) == 1:
                if re.search(r'\\\(\s*\\' + bad + r'\s*\\\)', self.s):
                    self.s = re.sub(r'\\\(\s*\\' + bad + r'\s*\\\)', lambda _: '\\(' + bad + '\\)', self.s)
                    self.note(f'\\{bad} typed for the variable {bad}', 'review')
                else:
                    self.blockers.append(f'Unknown command \\{bad}: the intended symbol is unclear.')
                continue
            for good in sorted(KNOWN, key=len, reverse=True):
                if bad.startswith(good) and len(bad) > len(good) and len(good) >= 2:
                    self._replace_macro(bad, f'\\{good} {bad[len(good):]}', f'\\{bad} is \\{good} run into a unit', 'review')
                    break
            else:
                near = [k for k in KNOWN if len(k) == len(bad) and sum(a != b for a, b in zip(k, bad)) == 1]
                if len(near) == 1:
                    self._replace_macro(bad, '\\' + near[0], f'\\{bad} looks like a typo for \\{near[0]}', 'review')
                else:
                    self.blockers.append(f'Unknown command \\{bad}: the intended symbol is unclear.')

    def _replace_macro(self, bad, new, name, conf):
        new_s, n = re.subn(r'\\' + bad + r'(?![A-Za-z])', lambda _: new, self.s)
        if n:
            self.s = new_s
            self.note(name, conf)

    def fix_aligned_labels(self):
        if re.search(r'\\begin\{aligned\}(?:(?!\\end\{aligned\}).)*\\label(?:(?!\\end\{aligned\}).)*\\label', self.s, re.S):
            self.s = self.s.replace('\\begin{aligned}', '\\begin{align}').replace('\\end{aligned}', '\\end{align}')
            self.note('aligned cannot hold one \\label per line; switched to align', 'review')

    def drop_labels(self, labels):
        for lab in labels:
            new_s, n = re.subn(r'\s*\\label\{' + re.escape(lab) + r'\}', '', self.s, count=1)
            if n:
                self.s = new_s
                self.note('Removed a \\label that repeats one already on the page', 'review')

    # -- tag hoisting --------------------------------------------------
    def hoist_tags(self):
        """Move tags that sit inside math to just outside it; <sub>/<sup> become _{ } / ^{ }."""
        spans = [(m.start(), m.end(), 2) for m in re.finditer(r'(?<!\\)\\\((.*?)(?<!\\)\\\)', self.s, re.S)]
        spans += [(a, b, 2) for a, b in self._display_regions()]
        for a, b, w in sorted(spans, reverse=True):
            body = self.s[a + w:b - w]
            if not PH.search(body):
                continue
            body2 = body
            for name, tex in (('sub', '_'), ('sup', '^')):
                pat = re.compile('([\U000F0000-\U000FFFFD])([^\U000F0000-\U000FFFFD]*)(?=([\U000F0000-\U000FFFFD]))')
                out, i = [], 0
                for m in pat.finditer(body2):
                    if m.start() < i:
                        continue
                    if self._is(m.group(1), name, False) and self._is(m.group(3), name, True):
                        out.append(body2[i:m.start()] + tex + '{' + m.group(2) + '}')
                        i = m.end() + 1
                out.append(body2[i:])
                body2 = ''.join(out)
            before, after, keep = [], [], []
            for ch in PH.findall(body2):
                tag = self.tags[ord(ch) - TAG_BASE]
                if re.match(r'<br\b', tag, re.I):
                    continue
                (after if tag.startswith('</') else before).append(ch)
            body3 = ''.join(c for c in body2 if not (PH.match(c) and not re.match(r'<br\b', self.tags[ord(c) - TAG_BASE], re.I)))
            new = ''.join(before) + self.s[a:a + w] + body3 + self.s[b - w:b] + ''.join(after)
            self.s = self.s[:a] + new + self.s[b:]
            self.note('Moved HTML tags out of the equation', 'safe')

    def _is(self, ch, name, closing):
        tag = self.tags[ord(ch) - TAG_BASE].lower()
        return tag.startswith(('</' if closing else '<') + name + ('>' if closing else '')) and (closing or re.match(r'<%s[\s>]' % name, tag))

    def check_content(self):
        for m in re.finditer(r'(?<!\\)\\\((.*?)(?<!\\)\\\)', self.s, re.S):
            body = PH.sub('', m.group(1)).replace('\\displaystyle', '').strip()
            if not body or re.fullmatch(r'(?:[A-Za-z]{2,}\.?\s*)+', body):
                self.blockers.append('Equation text is missing from the source (only words like "vs." remain between the delimiters).')
                return

    def result(self) -> str:
        return _untok(self.s, self.tags)


def repair(html: str, messages: list[str], page_labels: set[str], dup_labels: list[str]) -> Fixer:
    f = Fixer(html)
    f.fix_bracket_typos()
    f.fix_double_openers()
    f.fix_display_inline_mix()
    f.fix_split_environment()
    f.fix_aligned_labels()
    f.fix_display()
    f.fix_display_braces()
    f.fix_inline()
    f.fix_bare_tex(page_labels)
    f.fix_lost_backslash()
    f.fix_macros(messages)
    if dup_labels:
        f.drop_labels(dup_labels)
    f.hoist_tags()
    f.check_content()
    return f
