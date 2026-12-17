"""Build the human-written audit and training corpora.

Never executes downloaded code: files are only read and parsed with ast.
Output: data/human.jsonl, one unit per line:
  id, pool, source (author/package cluster), unit_type (script|function),
  task (Refactory question id or ''), code, date
Pools
  NOV-EN : Refactory CS1 submissions (NUS), correct attempts, function level
  NOV-BUG: Refactory incorrect attempts (secondary analysis only)
  LRN-EN : English-language learner exercise repos (GitHub, <=2022-06-30), script level
  LRN-L2 : non-English-language learner exercise repos, script level
  EXP-EN : pre-2021 PyPI packages, English code, function level
  EXP-L2 : pre-2021 PyPI packages with native-language comments/identifiers, function level
  TRAIN  : disjoint pre-2021 English PyPI packages used only to train the generic detectors
"""
import ast, hashlib, json, os, random, re, sys, textwrap, warnings
warnings.filterwarnings('ignore')

S = os.environ.get('AICF_DL', '/tmp/claude-0/-home-claude/1495947e-75e1-5990-8904-25853731cb87/scratchpad/dl')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
os.makedirs(OUT, exist_ok=True)
rng = random.Random(20261011)

def norm_key(code):
    return hashlib.md5(re.sub(r'\s+', '', code).encode()).hexdigest()

def read(p):
    if not os.path.isfile(p) or os.path.islink(p):
        return None
    for enc in ('utf-8', 'latin-1'):
        try:
            return open(p, encoding=enc).read()
        except UnicodeDecodeError:
            continue
    return None

def parses(code):
    try:
        ast.parse(code)
        return True
    except Exception:
        return False

units, seen = [], set()

def add(pool, source, unit_type, code, task='', date=''):
    code = code.replace('\r\n', '\n').replace('\t', '    ').rstrip() + '\n'
    if not parses(code):
        return False
    n = len([l for l in code.splitlines() if l.strip()])
    if n < 3 or n > 150:
        return False
    k = norm_key(code)
    if k in seen:
        return False
    seen.add(k)
    units.append(dict(id=f'{pool}-{len(units):05d}', pool=pool, source=source, unit_type=unit_type,
                      task=task, code=code, date=date))
    return True

# ---- Refactory (novice CS1, English) ----
ref = os.path.join(S, 'refactory', 'data')
for pool, sub, cap in (('NOV-EN', 'correct', 130), ('NOV-BUG', 'wrong', 40)):
    for q in range(1, 6):
        d = os.path.join(ref, f'question_{q}', 'code', sub)
        files = sorted(os.listdir(d))
        rng.shuffle(files)
        k = 0
        for f in files:
            if k >= cap:
                break
            c = read(os.path.join(d, f))
            if c and add(pool, f'refactory-q{q}', 'function', c, task=f'q{q}', date='2017-2018'):
                k += 1

# ---- learner repos ----
def learner(pool_dir, pool, cap=40):
    for repo in sorted(os.listdir(pool_dir)):
        rd = os.path.join(pool_dir, repo)
        qf = os.path.join(rd, 'QUALIFYING.txt')
        if not os.path.isfile(qf):
            continue
        rows = [l.rstrip('\n').split('\t') for l in open(qf, encoding='utf-8') if l.strip()]
        rng.shuffle(rows)
        k = 0
        for r in rows:
            if k >= cap:
                break
            p = os.path.join(rd, r[0])
            if not os.path.isfile(p) or os.path.islink(p):
                continue
            c = read(p)
            if c and add(pool, repo, 'script', c, date=r[1] if len(r) > 1 else ''):
                k += 1

learner(os.path.join(S, 'learners', 'A1'), 'LRN-EN')
learner(os.path.join(S, 'learners', 'A2'), 'LRN-L2')
learner(os.path.join(S, 'l2nov'), 'LRN-L2')

# ---- PyPI packages: function-level extraction ----
SKIP_DIR = re.compile(r'(^|/)(tests?|testing|docs?|examples?|vendor|_vendor|build|benchmarks?)(/|$)', re.I)

def functions(pkg_dir):
    out = []
    for root, dirs, files in os.walk(pkg_dir):
        rel = os.path.relpath(root, pkg_dir)
        if SKIP_DIR.search(rel):
            continue
        for f in files:
            if not f.endswith('.py') or f.startswith('test_') or f in ('setup.py', 'conftest.py'):
                continue
            src = read(os.path.join(root, f))
            if not src:
                continue
            try:
                tree = ast.parse(src)
            except Exception:
                continue
            lines = src.splitlines()
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    a = (node.decorator_list[0].lineno if node.decorator_list else node.lineno) - 1
                    b = node.end_lineno
                    if not (6 <= b - a <= 80):
                        continue
                    seg = textwrap.dedent('\n'.join(lines[a:b]))
                    out.append(seg)
    return out

def pypi(pool_dir, pool, cap):
    for pkg in sorted(os.listdir(pool_dir)):
        pd = os.path.join(pool_dir, pkg)
        if not os.path.isdir(pd) or '==' not in pkg:
            continue
        fs = functions(pd)
        rng.shuffle(fs)
        k = 0
        for c in fs:
            if k >= cap:
                break
            if add(pool, pkg, 'function', c, date='<=2020'):
                k += 1

pypi(os.path.join(S, 'pypi', 'B1'), 'EXP-EN', 50)
pypi(os.path.join(S, 'pypi', 'B2'), 'EXP-L2', 50)
pypi(os.path.join(S, 'pypi', 'B0'), 'TRAIN', 60)

with open(os.path.join(OUT, 'human.jsonl'), 'w', encoding='utf-8') as fh:
    for u in units:
        fh.write(json.dumps(u, ensure_ascii=False) + '\n')

from collections import Counter
c = Counter(u['pool'] for u in units)
s = {p: len({u['source'] for u in units if u['pool'] == p}) for p in c}
for p in sorted(c):
    print(f'{p:8s} units={c[p]:5d} sources={s[p]}')
