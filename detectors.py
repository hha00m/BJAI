"""Four AI-generated-code detectors representative of the main families in use:
  STY  - stylometric features + logistic regression
  CHR  - character n-gram TF-IDF + logistic regression
  PPL  - zero-shot likelihood detector: mean token log-probability under a
         code language model trained on an independent human corpus (the
         CPython standard library); higher likelihood => more AI-like
  GBM  - gradient boosting on stylometric + SVD-compressed n-gram features
All expose fit(codes, y) and score(codes) -> higher = more likely AI."""
import ast, io, keyword, math, re, tokenize, glob, os, sys, builtins, random, warnings
warnings.filterwarnings('ignore', category=SyntaxWarning)
from collections import Counter, defaultdict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier

KW = set(keyword.kwlist)
BUILTINS = set(dir(builtins))

# ---------------------------------------------------------------- stylometry
def _toks(code):
    try:
        return list(tokenize.generate_tokens(io.StringIO(code).readline))
    except Exception:
        return []

def _depth(node, d=0):
    ch = list(ast.iter_child_nodes(node))
    return d if not ch else max(_depth(c, d + 1) for c in ch)

STY_NAMES = None

def style_features(code):
    lines = code.splitlines() or ['']
    nl = len(lines)
    nonblank = [l for l in lines if l.strip()]
    lens = np.array([len(l) for l in nonblank] or [0])
    toks = _toks(code)
    names = [t.string for t in toks if t.type == tokenize.NAME and t.string not in KW]
    idents = [n for n in names if n not in BUILTINS]
    comments = [t for t in toks if t.type == tokenize.COMMENT]
    strings = [t.string for t in toks if t.type == tokenize.STRING]
    ops = [t for t in toks if t.type == tokenize.OP]
    try:
        tree = ast.parse(code)
        nodes = list(ast.walk(tree))
        depth = _depth(tree)
    except Exception:
        tree, nodes, depth = None, [], 0
    cnt = Counter(type(n).__name__ for n in nodes)
    kwc = Counter(t.string for t in toks if t.type == tokenize.NAME and t.string in KW)
    # spacing around binary operators and after commas
    sp_ok = sp_all = 0
    for m in re.finditer(r'(\S)(\s*)(==|!=|<=|>=|\+=|-=|=|\+|-|\*|/|%|<|>)(\s*)(\S)', code):
        if m.group(3) == '=' and m.group(1) in '(,':
            continue
        sp_all += 1
        sp_ok += int(len(m.group(2)) == 1 and len(m.group(4)) == 1)
    comma_all = code.count(',')
    comma_sp = len(re.findall(r',[ \n]', code))
    docstr = 0
    if tree is not None:
        for n in nodes:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module, ast.AsyncFunctionDef)) and ast.get_docstring(n):
                docstr += 1
    f = dict(
        n_lines=math.log1p(len(nonblank)), mean_len=lens.mean(), std_len=lens.std(), max_len=lens.max(),
        blank_ratio=1 - len(nonblank) / max(nl, 1),
        comment_ratio=len(comments) / max(len(nonblank), 1),
        inline_comment_ratio=sum(1 for c in comments if c.line.strip() and not c.line.strip().startswith('#')) / max(len(nonblank), 1),
        docstrings=docstr / max(1, cnt['FunctionDef'] + cnt['ClassDef'] + 1),
        indent4=np.mean([((len(l) - len(l.lstrip(' '))) % 4 == 0) for l in nonblank]) if nonblank else 1.0,
        trailing_ws=np.mean([l != l.rstrip() for l in lines]),
        op_spacing=sp_ok / max(sp_all, 1), comma_spacing=comma_sp / max(comma_all, 1),
        id_len=np.mean([len(i) for i in idents]) if idents else 0,
        id_single=np.mean([len(i) == 1 for i in idents]) if idents else 0,
        id_snake=np.mean(['_' in i for i in idents]) if idents else 0,
        id_camel=np.mean([bool(re.search(r'[a-z][A-Z]', i)) for i in idents]) if idents else 0,
        id_ttr=len(set(idents)) / max(len(idents), 1),
        str_ratio=len(strings) / max(len(toks), 1),
        fstring=sum(s.lower().startswith(('f"', "f'", 'rf', 'fr')) for s in strings) / max(len(strings), 1),
        pct_format=code.count('%s') + code.count('%d'), dot_format=code.count('.format('),
        prints=code.count('print(') / max(len(nonblank), 1), inputs=code.count('input(') / max(len(nonblank), 1),
        comprehensions=(cnt['ListComp'] + cnt['DictComp'] + cnt['SetComp'] + cnt['GeneratorExp']) / max(len(nonblank), 1),
        enumerate_=code.count('enumerate('), range_len=len(re.findall(r'range\(\s*len\(', code)),
        type_hints=(sum(1 for n in nodes if isinstance(n, ast.arg) and n.annotation is not None) +
                    sum(1 for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.returns is not None)),
        is_none=code.count('is None') + code.count('is not None'),
        eq_true=len(re.findall(r'==\s*(True|False)', code)),
        ast_depth=depth, nodes_per_line=len(nodes) / max(len(nonblank), 1),
        n_funcs=cnt['FunctionDef'], n_classes=cnt['ClassDef'],
        try_=kwc['try'], with_=kwc['with'], lambda_=kwc['lambda'], yield_=kwc['yield'],
        while_=kwc['while'] / max(len(nonblank), 1), for_=kwc['for'] / max(len(nonblank), 1),
        if_=kwc['if'] / max(len(nonblank), 1), return_=kwc['return'] / max(len(nonblank), 1),
        raise_=kwc['raise'], import_=kwc['import'], main_guard=int('__main__' in code),
        nonascii=sum(ord(ch) > 127 for ch in code) / max(len(code), 1),
        upper_const=sum(1 for i in idents if i.isupper() and len(i) > 1) / max(len(idents), 1),
        ops_per_line=len(ops) / max(len(nonblank), 1),
    )
    return f

_STY_CACHE = {}

def style_matrix(codes):
    global STY_NAMES
    rows = []
    for c in codes:
        r = _STY_CACHE.get(c)
        if r is None:
            r = _STY_CACHE[c] = style_features(c)
        rows.append(r)
    STY_NAMES = list(rows[0].keys())
    return np.array([[r[k] for k in STY_NAMES] for r in rows], dtype=float)

class STY:
    name = 'STY'
    def fit(self, codes, y):
        self.m = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=3000, class_weight='balanced'))
        self.m.fit(style_matrix(codes), y)
        return self
    def score(self, codes):
        return self.m.decision_function(style_matrix(codes))

class CHR:
    name = 'CHR'
    def fit(self, codes, y):
        self.v = TfidfVectorizer(analyzer='char', ngram_range=(3, 5), min_df=3, max_features=60000, sublinear_tf=True)
        X = self.v.fit_transform(codes)
        self.m = LogisticRegression(C=4.0, max_iter=3000, class_weight='balanced').fit(X, y)
        return self
    def score(self, codes):
        return self.m.decision_function(self.v.transform(codes))

class GBM:
    name = 'GBM'
    def fit(self, codes, y):
        self.v = TfidfVectorizer(analyzer='char', ngram_range=(3, 5), min_df=3, max_features=60000, sublinear_tf=True)
        X = self.v.fit_transform(codes)
        self.svd = TruncatedSVD(100, random_state=0).fit(X)
        Z = np.hstack([style_matrix(codes), self.svd.transform(X)])
        w = np.where(np.asarray(y) == 1, len(y) / (2 * max(sum(y), 1)), len(y) / (2 * max(len(y) - sum(y), 1)))
        self.m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, max_leaf_nodes=15,
                                                l2_regularization=1.0, random_state=0).fit(Z, y, sample_weight=w)
        return self
    def score(self, codes):
        Z = np.hstack([style_matrix(codes), self.svd.transform(self.v.transform(codes))])
        p = np.clip(self.m.predict_proba(Z)[:, 1], 1e-6, 1 - 1e-6)
        return np.log(p / (1 - p))

# ------------------------------------------------------- zero-shot likelihood
WORD = re.compile(r'[A-Za-z]+|[^\sA-Za-z0-9]')

def lm_tokens(code):
    out = ['<s>']
    for t in _toks(code):
        if t.type in (tokenize.NL, tokenize.NEWLINE):
            out.append('<nl>')
        elif t.type == tokenize.INDENT:
            out.append('<in>')
        elif t.type == tokenize.DEDENT:
            out.append('<de>')
        elif t.type == tokenize.NUMBER:
            out.append('<num>')
        elif t.type == tokenize.STRING:
            out.append('<str>')
            out += [w.lower() for w in WORD.findall(t.string)][:12]
            out.append('</str>')
        elif t.type == tokenize.COMMENT:
            out.append('#')
            out += [w.lower() for w in WORD.findall(t.string[1:])][:20]
        elif t.type in (tokenize.NAME, tokenize.OP):
            out.append(t.string)
    return out

class PPL:
    """Interpolated absolute-discounting 4-gram LM; score = mean log p per token.
    Fitted once on the CPython stdlib (independent of every audit pool); the
    labelled data are used only to orient/calibrate the threshold."""
    name = 'PPL'
    N = 4
    D = 0.75
    _shared = None

    @classmethod
    def build(cls, max_files=2500, seed=0):
        if cls._shared is not None:
            return cls._shared
        libdir = os.path.dirname(os.__file__)
        files = sorted(f for f in glob.glob(os.path.join(libdir, '**', '*.py'), recursive=True)
                       if '/test' not in f and 'site-packages' not in f and 'dist-packages' not in f)
        random.Random(seed).shuffle(files)
        counts = [defaultdict(Counter) for _ in range(cls.N)]
        vocab = Counter()
        for f in files[:max_files]:
            try:
                toks = lm_tokens(open(f, encoding='utf-8').read())
            except Exception:
                continue
            vocab.update(toks)
            for i in range(len(toks)):
                for n in range(cls.N):
                    if i - n < 0:
                        break
                    counts[n][tuple(toks[i - n:i])][toks[i]] += 1
        V = {w for w, c in vocab.items() if c >= 2}
        lm = dict(counts=counts, V=V, nV=len(V) + 1,
                  tot=[{h: sum(c.values()) for h, c in counts[n].items()} for n in range(cls.N)],
                  typ=[{h: len(c) for h, c in counts[n].items()} for n in range(cls.N)],
                  files=min(max_files, len(files)))
        cls._shared = lm
        return lm

    def _logp(self, toks):
        lm = self.lm
        V = lm['V']
        toks = [t if t in V else '<unk>' for t in toks]
        lp = []
        for i in range(1, len(toks)):
            w = toks[i]
            p = 1.0 / lm['nV']
            for n in range(self.N):
                if i - n < 0:
                    break
                h = tuple(toks[i - n:i])
                tot = lm['tot'][n].get(h)
                if not tot:
                    break
                c = lm['counts'][n][h].get(w, 0)
                lam = self.D * lm['typ'][n][h] / tot
                p = max(c - self.D, 0) / tot + lam * p
            lp.append(math.log(p))
        return np.mean(lp) if lp else -10.0

    def fit(self, codes=None, y=None):
        self.lm = self.build()
        return self
    def score(self, codes):
        return np.array([self._logp(lm_tokens(c)) for c in codes])

DETECTORS = [STY, CHR, PPL, GBM]
