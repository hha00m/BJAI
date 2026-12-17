"""Resolve placeholders, parse inline markup, render equations and check that every
in-text citation has a reference and every reference is cited."""
import json, os, re, subprocess, sys

N = json.load(open('results/paper_numbers.json'))
M = json.load(open('build/manuscript_raw.json', encoding='utf-8'))
PH = re.compile(r'(?<![_^\\])\{([A-Za-z][A-Za-z0-9_]*)\}')
missing = set()

def fill(t):
    def rep(m):
        k = m.group(1)
        if k not in N:
            missing.add(k)
            return '??'
        v = N[k]
        return re.sub(r'(?<![\w.])-(?=\d)', '\u2212', v)
    return PH.sub(rep, t)

TOK = re.compile(r'(\*\*.+?\*\*|\*.+?\*|_\{.+?\}|\^\{.+?\})')

def runs(t):
    out = []
    for part in TOK.split(t):
        if not part:
            continue
        if part.startswith('**'):
            out.append(dict(t=part[2:-2], b=True))
        elif part.startswith('*'):
            out.append(dict(t=part[1:-1], i=True))
        elif part.startswith('_{'):
            out.append(dict(t=part[2:-1], sub=True, i=True))
        elif part.startswith('^{'):
            out.append(dict(t=part[2:-1], sup=True))
        else:
            out.append(dict(t=part))
    return out

def render_eq(name, latex):
    os.makedirs('build/eq', exist_ok=True)
    tex = ('\\documentclass[border=2pt]{standalone}\n\\usepackage{amsmath,amssymb,mathptmx}\n\\newcommand{\\indic}{\\mathbf{1}}\n'
           '\\begin{document}\n$\\displaystyle ' + latex.replace('\\mathbb{1}', '\\indic') + '$\n\\end{document}\n')
    open(f'build/eq/{name}.tex', 'w').write(tex)
    r = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', f'{name}.tex'], cwd='build/eq',
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-1500:]); sys.exit(f'LaTeX failed for {name}')
    subprocess.run(['pdftoppm', '-png', '-r', '600', '-singlefile', f'{name}.pdf', name], cwd='build/eq', check=True)
    return f'build/eq/{name}.png'

out = dict(title=M['title'], author=M['author'], keywords=M['keywords'],
           highlights=[fill(h) for h in M['highlights']], abstract=runs(fill(M['abstract'])),
           decl=[[a, fill(b)] for a, b in M['decl']], blocks=[])
alltext = [fill(M['abstract'])]
for b in M['blocks']:
    b = dict(b)
    if b['type'] in ('p', 'h1', 'h2'):
        t = fill(b['text']); alltext.append(t); b['runs'] = runs(t)
    elif b['type'] == 'list':
        b['items'] = [runs(fill(i)) for i in b['items']]; alltext += [fill(i) for i in b['items_raw']] if 'items_raw' in b else []
    elif b['type'] == 'eq':
        b['png'] = render_eq(b['name'], b['latex'])
    elif b['type'] in ('fig',):
        b['caption'] = runs(fill(b['caption']))
    elif b['type'] == 'table':
        b['caption'] = fill(b['caption'])
        b['header'] = [fill(h) for h in b['header']]
        b['rows'] = [[fill(c) for c in r] for r in b['rows']]
        if b.get('note'):
            b['note'] = fill(b['note'])
    out['blocks'].append(b)
for b in M['blocks']:
    if b['type'] == 'list':
        alltext += [fill(i) for i in b['items']]
if missing:
    sys.exit('Unknown placeholders: ' + ', '.join(sorted(missing)))

# ------------------------------------------------ references
refs = json.load(open('refs/refs.json', encoding='utf-8'))
apa = [l.strip() for l in open('refs/refs_apa.txt', encoding='utf-8') if l.strip()]
body = ' '.join(alltext)
cited, unused = [], []
for r in refs:
    sur = r['authors'][0].split(',')[0]
    n = len(r['authors'])
    if n == 1:
        form = re.escape(sur)
    elif n == 2:
        form = re.escape(sur) + r' (?:&|and) ' + re.escape(r['authors'][1].split(',')[0])
    else:
        form = re.escape(sur) + r' et al\.'
    pat = form + r',? \(?' + str(r['year'])
    hit = re.search(pat, body)
    line = next((a for a in apa if a.startswith(sur + ',') and f'({r["year"]}' in a and
                 (n < 3 or True)), None)
    if hit:
        cited.append((r, line))
    else:
        unused.append(r['key'])
# in-text citations without a reference
intext = set(re.findall(r'([A-Z][A-Za-z\-]+)(?: et al\.| (?:&|and) [A-Z][A-Za-z\-]+)?,? \(?((?:19|20)\d\d)\)?', body))
known = {(r['authors'][0].split(',')[0], str(r['year'])) for r, _ in cited}
orphans = sorted({x for x in intext if x not in known and x[0] not in ('Section', 'Table', 'Figure', 'Eq', 'October', 'June', 'November', 'Python')})
print('cited', len(cited), 'unused', unused, 'orphans', orphans)
if any(l is None for _, l in cited):
    sys.exit('APA line missing for ' + str([r['key'] for r, l in cited if l is None]))
# disambiguate same first author + year is not needed here; sort APA alphabetically
out['references'] = [runs(l) for l in sorted({l for _, l in cited}, key=lambda s: s.lower())]
json.dump(out, open('build/manuscript.json', 'w', encoding='utf-8'), ensure_ascii=False)
words = len(re.findall(r'\w+', fill(M['abstract'])))
print('abstract words', words, '| blocks', len(out['blocks']))
