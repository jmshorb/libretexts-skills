"""Brace quantities in TeX math: {[sign]number[ × 10^n][unit]}.

A + or − is taken as the quantity's sign (unary) only when the token before it,
ignoring spaces, cannot end an operand: nothing, an opening bracket, a relation,
punctuation, another operator, or ^/_. After a number, letter, closing bracket or
} it is a binary operator and stays outside the braces. A bar (|, \\vert) before
the sign is ambiguous (opening or closing), so the sign is left out.
"""
import re

TOK = re.compile(r'\\[A-Za-z]+|\\.|\d+(?:\.\d+)?|\.\d+|\s+|.', re.S)
SPACE = {'\\,', '\\;', '\\:', '\\!', '\\ ', '\\quad', '\\qquad', '~', '\\thinspace', '\\enspace'}
OPEN = {'(', '[', '{', '\\{', '\\left', '\\langle', '\\lbrack', '\\lbrace', '\\big', '\\Big', '\\bigl', '\\Bigl'}
REL = {'=', '<', '>', '\\le', '\\leq', '\\ge', '\\geq', '\\approx', '\\sim', '\\simeq', '\\neq', '\\ne', '\\equiv',
       '\\propto', '\\to', '\\rightarrow', '\\Rightarrow', '\\Leftrightarrow', '\\longrightarrow', '\\mapsto',
       '\\leftarrow', '\\gets', '\\lt', '\\gt', '\\cong', '\\ll', '\\gg', '\\implies', '\\iff', ':'}
PUNCT = {',', ';', '&', '\\\\', '\\cr'}
BINOP = {'+', '-', '−', '\\times', '\\cdot', '\\div', '/', '\\pm', '\\mp', '*', '\\ast', '\\cdotp'}
AMBIG = {'|', '\\|', '\\vert', '\\Vert', '\\mid'}
SIGN = {'+', '-', '−'}
TEXTCMD = {'\\text', '\\textrm', '\\mathrm', '\\rm', '\\textit', '\\textbf', '\\mathbf', '\\operatorname', '\\mbox',
           '\\label', '\\ref', '\\eqref', '\\tag', '\\PageIndex', '\\color', '\\textcolor', '\\begin', '\\end', '\\hat', '\\vec'}
DEG = '°'


UNITS = set("""m s g N J W Pa Hz V A C K mol cd rad sr eV L l min h hr d day days yr y rev rpm atm bar cal Cal lb lbs ft in mi
mph T G Wb H F S Da u Bq Gy Sv Ci R dB Ohm ohm W h Wh kWh psi gal oz ton tons t AU ly pc nmi kn kt D""".split())
PREFIX = ('Y', 'Z', 'E', 'P', 'T', 'G', 'M', 'k', 'h', 'da', 'd', 'c', 'm', 'u', 'n', 'p', 'f', 'a', 'z', 'y')


def is_unit_word(w):
    if w in UNITS: return True
    return any(w.startswith(p) and w[len(p):] in UNITS for p in PREFIX)


def tokens(s):
    return TOK.findall(s)


def _group_end(t, i):
    """t[i] == '{': index of the matching '}'."""
    d = 0
    for k in range(i, len(t)):
        if t[k] == '{': d += 1
        elif t[k] == '}':
            d -= 1
            if d == 0: return k
    return len(t) - 1


def _skip_space(t, i):
    while i < len(t) and (t[i].isspace() or t[i] in SPACE): i += 1
    return i


def _prev_sig(t, i):
    k = i - 1
    while k >= 0 and (t[k].isspace() or t[k] in SPACE): k -= 1
    return k


def sign_kind(t, i):
    """'unary', 'binary' or 'ambiguous' for the sign token t[i]."""
    k = _prev_sig(t, i)
    if k < 0: return 'unary'
    p = t[k]
    if p in AMBIG: return 'ambiguous'
    if p in OPEN or p in REL or p in PUNCT or p in BINOP or p in ('^', '_'): return 'unary'
    if p.startswith('\\left') or p.startswith('\\big') or p.startswith('\\Big'): return 'unary'
    return 'binary'


def unit_end(t, j):
    """If a unit starts at/after t[j] (after optional spacing), return index just past it, else None."""
    k = _skip_space(t, j)
    if k >= len(t): return None
    if t[k] == DEG: return k + 1
    if t[k] == '\\%': return k + 1
    if t[k] == '^':
        m = _skip_space(t, k + 1)
        if m < len(t) and t[m] in (DEG, '\\circ'): return m + 1
        if m < len(t) and t[m] == '{':
            e = _group_end(t, m)
            if ''.join(t[m + 1:e]).strip() in (DEG, '\\circ'): return e + 1
        return None
    if t[k] in ('\\mathrm', '\\text', '\\textrm'):
        m = _skip_space(t, k + 1)
        if m < len(t) and t[m] == '{':
            e = _group_end(t, m)
            inner = ''.join(t[m + 1:e])
            # a unit: letters, µ, °, Ω, /, ^digits, \cdot, spaces — no words longer than 5 letters
            if re.fullmatch(r'(\\[,;:! ]|\s)*([A-Za-zµμΩ°/^{}\-0-9\s().]|\\cdot|\\mu|\\Omega|\\,|\\%)+', inner) and \
               all(is_unit_word(w) for w in re.findall(r'[A-Za-z]+', inner.replace('\\cdot', ' ').replace('\\mu', ' ').replace('\\Omega', ' '))):
                return e + 1
    return None


def unit_tail(t, u):
    """Extend a unit past exponents (^{-1}, ^2) and /, \\cdot continuations with more units."""
    while True:
        k = _skip_space(t, u)
        if k < len(t) and t[k] == '^':
            m = _skip_space(t, k + 1)
            if m < len(t) and t[m] == '{': u = _group_end(t, m) + 1; continue
            if m < len(t) and re.fullmatch(r'\d', t[m]): u = m + 1; continue
            return u
        if k < len(t) and t[k] in ('/', '\\cdot', '\\cdotp'):
            nxt = unit_end(t, k + 1)
            if nxt is not None and t[_skip_space(t, k + 1)] not in (DEG,): u = nxt; continue
        return u


def sci_end(t, j):
    """× 10^{n} after a mantissa: return index past it, else j."""
    k = _skip_space(t, j)
    if k < len(t) and t[k] in ('\\times', '\\cdot'):
        m = _skip_space(t, k + 1)
        if m < len(t) and t[m] == '10':
            n = _skip_space(t, m + 1)
            if n < len(t) and t[n] == '^':
                q = _skip_space(t, n + 1)
                if q < len(t) and t[q] == '{': return _group_end(t, q) + 1
                if q < len(t) and re.fullmatch(r'\d', t[q]): return q + 1
    return j


def brace(tex, require_unit=True, degrees_only=False):
    """Return (new_tex, report) with quantities wrapped in braces."""
    t = tokens(tex)
    out, i, rep = [], 0, []
    skip_until = -1   # inside a script or text group
    stack = []        # (end_index) of groups we must not touch
    while i < len(t):
        tk = t[i]
        # do not enter scripts or text-like command arguments
        if tk in ('^', '_') or tk in TEXTCMD:
            m = _skip_space(t, i + 1)
            if m < len(t) and t[m] == '{':
                e = _group_end(t, m); out.extend(t[i:e + 1]); i = e + 1; continue
            if tk in ('^', '_') and m < len(t):
                out.extend(t[i:m + 1]); i = m + 1; continue
        # optional [..] arguments: \\[4pt], \sqrt[3], \begin{array}[t]
        if tk in ('\\\\', '\\sqrt', '\\cr') or (tk == ']' and False):
            m = _skip_space(t, i + 1)
            if m < len(t) and t[m] == '[':
                e = m
                while e < len(t) and t[e] != ']': e += 1
                out.extend(t[i:e + 1]); i = e + 1; continue
        if re.fullmatch(r'\d+(?:\.\d+)?|\.\d+', tk):
            # number must not be glued to a preceding identifier/number (x2, 3.0.1)
            pk = i - 1
            glued = pk >= 0 and (re.fullmatch(r'[A-Za-z.]', t[pk]) or re.fullmatch(r'\d+(?:\.\d+)?', t[pk]))
            if not glued:
                j = sci_end(t, i + 1)
                u = unit_end(t, j)
                if u is not None: u = unit_tail(t, u)
                if degrees_only and u is not None:
                    ut = [x for x in t[j:u] if not x.isspace() and x not in SPACE]
                    is_deg = ut in ([DEG], ['^', DEG], ['^', '\\circ'], ['^', '{', DEG, '}'], ['^', '{', '\\circ', '}'])
                    nk = _skip_space(t, u)
                    temp = nk < len(t) and re.fullmatch(r'[CFK]|\\mathrm|\\text|\\rm', t[nk] or '')
                    u = u if (is_deg and not temp) else None
                    if u is None: require_unit = True
                if u is not None or not require_unit:
                    end = u if u is not None else j
                    # sign?
                    s = _prev_sig(t, i)
                    start_out = len(out)
                    sign_tok = None
                    if s >= 0 and t[s] in SIGN and out and s == i - 1 - (i - 1 - s):
                        kind = sign_kind(t, s)
                        rep.append((t[s], kind, ''.join(t[i:end])))
                        if kind == 'unary':
                            # pull the sign (and spaces after it) back out of `out`
                            back = i - s
                            moved = out[-back:]; del out[-back:]
                            sign_tok = moved
                    body = (sign_tok or []) + t[i:end]
                    if degrees_only and u is not None:
                        body = (sign_tok or []) + t[i:j] + [DEG] + t[u:end]   # ^{\circ} etc. -> the ° character
                    already = (len(out) and out[-1] == '{' and end < len(t) and t[end] == '}')
                    out.extend(body if already else ['{'] + body + ['}'])
                    i = end; continue
        out.append(tk); i += 1
    return ''.join(out), rep


if __name__ == '__main__':
    tests = [
        (r'\theta = -23° + 270°', r'\theta = {-23°} + {270°}'),
        (r'\theta = -23° - 270° = +247°', r'\theta = {-23°} - {270°} = {+247°}'),
        (r'x = 3.0\mathrm{\,m} - 2.0\mathrm{\,m}', r'x = {3.0\mathrm{\,m}} - {2.0\mathrm{\,m}}'),
        (r'x = 3.0\mathrm{\,m} + -2.0\mathrm{\,m}', r'x = {3.0\mathrm{\,m}} + {-2.0\mathrm{\,m}}'),
        (r'\Delta x = 12\mathrm{\,m} - (-4\mathrm{\,m})', r'\Delta x = {12\mathrm{\,m}} - ({-4\mathrm{\,m}})'),
        (r'c = 3.00 \times 10^{8}\mathrm{\,m/s}', r'c = {3.00 \times 10^{8}\mathrm{\,m/s}}'),
        (r'F = -kx + 5\mathrm{\,N}', r'F = -kx + {5\mathrm{\,N}}'),
        (r'v_0 = 2.0\mathrm{\,m/s}', r'v_0 = {2.0\mathrm{\,m/s}}'),
        (r'x^{-2} - 3°', r'x^{-2} - {3°}'),
        (r'\frac{8.00\mathrm{\,cm}}{2.00\mathrm{\,cm/s}}', r'\frac{8.00\mathrm{\,cm}}{2.00\mathrm{\,cm/s}}'),
        (r'\frac{1}{4.00\mathrm{\,s}} = 0.25\mathrm{\,Hz}', r'\frac{1}{4.00\mathrm{\,s}} = {0.25\mathrm{\,Hz}}'),
        (r'x = 5.0\mathrm{\,m} \cdot -2', r'x = {5.0\mathrm{\,m}} \cdot -2'),
        (r'\left(-3.0\mathrm{\,m}\right)', r'\left({-3.0\mathrm{\,m}}\right)'),
        (r'a &= -9.8\mathrm{\,m/s^2} \\ b &= 2 - 1.0\mathrm{\,m}', r'a &= {-9.8\mathrm{\,m/s^2}} \\ b &= 2 - {1.0\mathrm{\,m}}'),
        (r'\sin(30°) - 0.5', r'\sin({30°}) - 0.5'),
        (r'x_{2} - 3°', r'x_{2} - {3°}'),
        (r'(5.0\mathrm{\,m})\hat{i} - (4.0\mathrm{\,m})\hat{j}', r'({5.0\mathrm{\,m}})\hat{i} - ({4.0\mathrm{\,m}})\hat{j}'),
        (r'90° - \theta', r'{90°} - \theta'),
        (r'\pm 0.5\mathrm{\,mm}', r'\pm {0.5\mathrm{\,mm}}'),
        (r'x = 2\mathrm{\,so\,} y', r'x = 2\mathrm{\,so\,} y'),
        (r'v = 7.5\mathrm{\,km/h} + 2\mathrm{\,kg \cdot m^2/s}', r'v = {7.5\mathrm{\,km/h}} + {2\mathrm{\,kg \cdot m^2/s}}'),
        (r'P = 101\mathrm{\,kPa}', r'P = {101\mathrm{\,kPa}}'),
        (r'10\textrm{ meters long}', r'10\textrm{ meters long}'),
        (r'\frac{1.57 \: \mathrm{s}^{-1}}{6.28 \: \mathrm{m}^{-1}}=0.25 \: \mathrm{m} / \mathrm{s}', r'\frac{1.57 \: \mathrm{s}^{-1}}{6.28 \: \mathrm{m}^{-1}}={0.25 \: \mathrm{m} / \mathrm{s}}'),
        (r'F = 2\mathrm{\,kg}\cdot\mathrm{m/s^2} - 1\mathrm{\,N}', r'F = {2\mathrm{\,kg}\cdot\mathrm{m/s^2}} - {1\mathrm{\,N}}'),
        (r'x = 3\mathrm{\,m}^2 / 2', r'x = {3\mathrm{\,m}^2} / 2'),
        (r'a &= 5°\\[4pt] b &= -2°', r'a &= {5°}\\[4pt] b &= {-2°}'),
        (r'\sqrt[3]{8\mathrm{\,m^3}}', r'\sqrt[3]{8\mathrm{\,m^3}}'),
        (r'2\times -5°', r'2\times {-5°}'),
        (r'|-3°|', r'|-{3°}|'),
        (r'\theta = 23^{°}', r'\theta = {23^{°}}'),
        (r'T = -5\mathrm{\,°C}', r'T = {-5\mathrm{\,°C}}'),
        (r'p = 5\% - 3\%', r'p = {5\%} - {3\%}'),
        (r'\theta_5 = {-23°} + {270°}', r'\theta_5 = {-23°} + {270°}'),
        (r'C_2\textrm{ so }x(t_0) = 2', r'C_2\textrm{ so }x(t_0) = 2'),
        (r'(t − 30.0)', r'(t − 30.0)'),
        (r'a = 1 - 2', r'a = 1 - 2'),
    ]
    bad = 0
    for a, want in tests:
        got, _ = brace(a)
        ok = got == want; bad += not ok
        print('ok ' if ok else 'BAD', a, '->', got, '' if ok else f'   (want {want})')
    print('failures:', bad)
