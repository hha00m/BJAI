"""Expert-written scripts (EXP-SCR): example programs shipped in PyPI source
distributions released in 2020 by English-language projects. Used as a
scripts-vs-scripts control for the learner groups. Read-only parsing; no code is run.
Output: data/extra.jsonl"""
import ast, hashlib, json, os, random, re, warnings
warnings.filterwarnings('ignore')
S = os.environ.get('AICF_DL', '/tmp/claude-0/-home-claude/1495947e-75e1-5990-8904-25853731cb87/scratchpad/dl')
B3 = os.path.join(S, 'pypi', 'B3')
PKGS = ['matplotlib==3.3.3', 'scikit-learn==0.23.2', 'pyqtgraph==0.11.1', 'pygame==2.0.0', 'sympy==1.7.1']
rng = random.Random(20261011)
seen = {hashlib.md5(re.sub(r'\s+', '', json.loads(l)['code']).encode()).hexdigest()
        for l in open('data/all.jsonl', encoding='utf-8')}
out = []
for pkg in PKGS:
    files = []
    for root, _, fs in os.walk(os.path.join(B3, pkg)):
        if 'example' not in root.lower():
            continue
        for f in fs:
            p = os.path.join(root, f)
            if f.endswith('.py') and f != '__init__.py' and os.path.isfile(p) and not os.path.islink(p):
                files.append(p)
    files.sort(); rng.shuffle(files)
    k = 0
    for p in files:
        if k >= 40:
            break
        try:
            c = open(p, encoding='utf-8').read().replace('\r\n', '\n').replace('\t', '    ').rstrip() + '\n'
            ast.parse(c)
        except Exception:
            continue
        n = len([l for l in c.splitlines() if l.strip()])
        h = hashlib.md5(re.sub(r'\s+', '', c).encode()).hexdigest()
        if not (3 <= n <= 150) or h in seen:
            continue
        seen.add(h)
        out.append(dict(id=f'EXP-SCR-{len(out):05d}', label=0, pool='EXP-SCR', source=pkg, unit_type='script',
                        task='', model='human', persona='', lang='', code=c, nlines=n))
        k += 1
with open('data/extra.jsonl', 'w', encoding='utf-8') as fh:
    for u in out:
        fh.write(json.dumps(u, ensure_ascii=False) + '\n')
from collections import Counter
print(len(out), Counter(u['source'] for u in out), 'median lines', sorted(u['nlines'] for u in out)[len(out) // 2])
