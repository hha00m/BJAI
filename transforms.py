"""Counterfactual, behaviour-preserving rewrites used to isolate the causal
effect of single surface traits on detector scores.

Linguistic traits
  strip      remove all comments and docstrings
  cmt_<L>    replace comments with phrasebook comments in language L (en/pt/zh/ar);
             cmt_en is the matched control for every cmt_L
  l2eng      inject learner-English errors into English comments/docstrings
  ids_pt     translate local identifiers word-by-word into Portuguese
  ids_en     translate Portuguese/Spanish local identifiers into English
Novice/expert traits (all compared against the `rt` round-trip control,
which applies ast.unparse without any change)
  rt         ast.unparse round trip (normalised layout, comments dropped)
  deidiom    comprehension -> loop+append, enumerate -> range(len), x+=k -> x=x+k
  idiom      the reverse rewrites where they apply
Formatting traits (applied to the original text)
  black      black formatting (professional layout)
  noise      novice-like spacing irregularities (whitespace only)
"""
import ast, io, keyword, random, re, tokenize, builtins, warnings
warnings.filterwarnings('ignore', category=SyntaxWarning)

KW = set(keyword.kwlist) | set(dir(builtins))

# ------------------------------------------------------------- helpers
def _toks(code):
    return list(tokenize.generate_tokens(io.StringIO(code).readline))

def _apply_edits(code, edits):
    """edits: list of (row, col_start, col_end, text) with str (not byte) columns."""
    lines = code.splitlines(keepends=True)
    for r, a, b, t in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        L = lines[r - 1]
        lines[r - 1] = L[:a] + t + L[b:]
    return ''.join(lines)

def _byte2char(line, bcol):
    return len(line.encode('utf-8')[:bcol].decode('utf-8', errors='ignore'))

def docstring_spans(tree):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            s = n.body[0]
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str):
                out.append((s, n))
    return out

# ------------------------------------------------------------- strip comments
def strip(code):
    tree = ast.parse(code)
    lines = code.splitlines(keepends=True)
    kill = set()
    repl = {}
    for s, parent in docstring_spans(tree):
        for r in range(s.lineno, s.end_lineno + 1):
            kill.add(r)
        if len(parent.body) == 1:  # keep the body non-empty
            ind = lines[s.lineno - 1][:len(lines[s.lineno - 1]) - len(lines[s.lineno - 1].lstrip())]
            repl[s.lineno] = ind + 'pass\n'
    out = []
    for i, L in enumerate(lines, 1):
        if i in repl:
            out.append(repl[i])
        elif i not in kill:
            out.append(L)
    code = ''.join(out)
    edits = []
    for t in _toks(code):
        if t.type == tokenize.COMMENT:
            edits.append((t.start[0], t.start[1], t.end[1], ''))
    code = _apply_edits(code, edits)
    code = '\n'.join(l.rstrip() for l in code.splitlines())
    code = re.sub(r'\n{3,}', '\n\n', code).strip('\n') + '\n'
    ast.parse(code)
    return code

# ------------------------------------------------------------- phrasebook comments
PHRASES = {
 'def':    {'en': 'Define the function', 'pt': 'Define a função', 'zh': '定义函数', 'ar': 'تعريف الدالة'},
 'for':    {'en': 'Loop over the values', 'pt': 'Percorre os valores', 'zh': '遍历所有的值', 'ar': 'المرور على القيم'},
 'while':  {'en': 'Repeat until the condition fails', 'pt': 'Repete até a condição falhar', 'zh': '循环直到条件不成立', 'ar': 'التكرار حتى يفشل الشرط'},
 'if':     {'en': 'Check the condition', 'pt': 'Verifica a condição', 'zh': '检查条件', 'ar': 'التحقق من الشرط'},
 'return': {'en': 'Return the result', 'pt': 'Retorna o resultado', 'zh': '返回结果', 'ar': 'إرجاع النتيجة'},
 'print':  {'en': 'Show the result', 'pt': 'Mostra o resultado', 'zh': '输出结果', 'ar': 'عرض النتيجة'},
 'input':  {'en': 'Read the input from the user', 'pt': 'Lê a entrada do usuário', 'zh': '读取用户输入', 'ar': 'قراءة المدخلات من المستخدم'},
 'assign': {'en': 'Store the value', 'pt': 'Guarda o valor', 'zh': '保存这个值', 'ar': 'حفظ القيمة'},
}

def _stmt_kind(s, line):
    if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return 'def'
    if isinstance(s, ast.For):
        return 'for'
    if isinstance(s, ast.While):
        return 'while'
    if isinstance(s, ast.If):
        return 'if'
    if isinstance(s, ast.Return):
        return 'return'
    if 'input(' in line:
        return 'input'
    if line.lstrip().startswith('print('):
        return 'print'
    if isinstance(s, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
        return 'assign'
    return None

def comments(code, lang, density=0.5, seed=0):
    """Strip existing comments, then add phrasebook comments above a fixed,
    seed-determined subset of statements. The subset does not depend on lang,
    so cmt_L and cmt_en differ only in the natural language of the comments."""
    code = strip(code)
    tree = ast.parse(code)
    lines = code.splitlines(keepends=True)
    rng = random.Random(seed)
    ins = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.stmt) and not isinstance(n, ast.Expr) or (isinstance(n, ast.Expr) and 'print(' in lines[n.lineno - 1]):
            L = lines[n.lineno - 1]
            k = _stmt_kind(n, L)
            if k and n.lineno not in ins and rng.random() < density:
                # comment goes on its own line with the statement's indentation
                ind = L[:len(L) - len(L.lstrip())]
                first = n.lineno
                if getattr(n, 'decorator_list', None):
                    first = n.decorator_list[0].lineno
                    ind = lines[first - 1][:len(lines[first - 1]) - len(lines[first - 1].lstrip())]
                ins[first] = ind + '# ' + PHRASES[k][lang] + '\n'
    out = []
    for i, L in enumerate(lines, 1):
        if i in ins:
            out.append(ins[i])
        out.append(L)
    code = ''.join(out)
    ast.parse(code)
    return code

# ------------------------------------------------------------- learner English
L2_RULES = [
    (r'\b(the|a|an) ', '', 0.6),            # article omission
    (r'\b(\w+)s\b(?= (the|a|an|it|this|that|all|each|every)\b)', r'\1', 0.6),  # 3rd-person -s drop
    (r'\bis\b', 'are', 0.25), (r'\bdoes not\b', 'not', 0.5), (r'\bdoesn\'t\b', 'not', 0.5),
    (r'\binformation\b', 'informations', 1.0), (r'\bto\b', 'for to', 0.15),
    (r'\breceive', 'recieve', 1.0), (r'\bseparate', 'seperate', 1.0), (r'\bnumber of\b', 'quantity of', 0.5),
    (r'\bcalculates?\b', 'make calculate', 0.3),
]

def _l2ify(text, rng):
    for pat, rep, p in L2_RULES:
        text = re.sub(pat, lambda m: m.expand(rep) if rng.random() < p else m.group(0), text, flags=re.I)
    return text

def l2eng(code, seed=0):
    rng = random.Random(seed)
    tree = ast.parse(code)
    lines = code.splitlines(keepends=True)
    edits = []
    for t in _toks(code):
        if t.type == tokenize.COMMENT:
            edits.append((t.start[0], t.start[1], t.end[1], _l2ify(t.string, rng)))
    code2 = _apply_edits(code, edits)
    # docstrings: only single-line-safe rewrite of the literal text
    tree = ast.parse(code2)
    lines = code2.splitlines(keepends=True)
    for s, _ in docstring_spans(tree):
        seg = ''.join(lines[s.lineno - 1:s.end_lineno])
        new = _l2ify(seg, rng)
        if new != seg:
            lines[s.lineno - 1:s.end_lineno] = [new]
            try:
                ast.parse(''.join(lines))
            except Exception:
                lines = code2.splitlines(keepends=True)
    out = ''.join(lines)
    ast.parse(out)
    return out

# ------------------------------------------------------------- identifier translation
EN_PT = dict(number='numero', numbers='numeros', num='num', value='valor', values='valores', result='resultado',
    total='total', sum='soma', count='contador', counter='contador', average='media', mean='media', name='nome',
    names='nomes', age='idade', list='lista', lst='lista', item='item', items='itens', word='palavra',
    words='palavras', sentence='frase', text='texto', price='preco', salary='salario', year='ano', years='anos',
    day='dia', days='dias', month='mes', months='meses', first='primeiro', second='segundo', last='ultimo',
    new='novo', old='antigo', max='maior', min='menor', largest='maior', biggest='maior', smallest='menor',
    index='indice', idx='ind', key='chave', keys='chaves', data='dados', line='linha', lines='linhas',
    char='caractere', letter='letra', letters='letras', string='texto', message='mensagem', msg='msg',
    user='usuario', answer='resposta', option='opcao', choice='escolha', score='nota', scores='notas',
    grade='nota', grades='notas', student='aluno', students='alunos', person='pessoa', people='pessoas',
    temp='temp', tmp='aux', current='atual', next='proximo', prev='anterior', start='inicio', end='fim',
    found='achou', size='tamanho', length='tamanho', width='largura', height='altura', area='area',
    distance='distancia', speed='velocidade', time='tempo', money='dinheiro', amount='quantia',
    birthday='aniversario', birthdays='aniversarios', date='data', dates='datas', element='elemento',
    elements='elementos', output='saida', input='entrada', file='arquivo', path='caminho', table='tabela',
    row='linha', col='coluna', column='coluna', node='no', tree='arvore', left='esquerda', right='direita',
    sorted='ordenado', unique='unico', seen='vistos', other='outro', parts='partes', part='parte',
    flag='flag', ok='ok', valid='valido', error='erro', errors='erros', even='par', odd='impar', square='quadrado',
    guess='palpite', secret='segredo', game='jogo', player='jogador', board='tabuleiro', point='ponto',
    points='pontos', vowels='vogais', total_sum='soma_total', is_='eh')
PT_EN = {v: k for k, v in EN_PT.items() if v not in ('total', 'num', 'item', 'temp', 'flag', 'ok', 'area', 'msg')}
PT_EN.update(dict(numero='number', valor='value', soma='total', media='average', maior='largest', menor='smallest',
    nome='name', idade='age', lista='items', palavra='word', frase='sentence', contador='count', resposta='answer',
    opcao='option', aluno='student', nota='grade', pessoa='person', dobro='double', triplo='triple',
    metade='half', raiz='root', ano='year', dia='day', salario='salary', preco='price', desconto='discount',
    aumento='increase', quantidade='quantity', pares='evens', impares='odds', cont='count', tot='total',
    n1='n1', n2='n2', res='res', vezes='times', tabuada='table', letra='letter', vogais='vowels',
    nombre='name', edad='age', numeros='numbers', resultado='result', suma='total', promedio='average',
    mayor='largest', menor_='smallest', cadena='text', usuario='user', datos='data', fecha='date'))

def _split_words(name):
    return [p for p in re.split(r'(_)|(?<=[a-z])(?=[A-Z])', name) if p]

def _translate(name, table):
    parts = _split_words(name)
    out = []
    changed = False
    for p in parts:
        lo = p.lower()
        if lo in table:
            t = table[lo]
            t = t.capitalize() if p[:1].isupper() else t
            out.append(t)
            changed = changed or t != p
        else:
            out.append(p)
    return ''.join(out) if changed else None

def rename(code, table):
    tree = ast.parse(code)
    stored, params, defs, attrs = set(), set(), set(), set()
    loaded = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            (stored if isinstance(n.ctx, ast.Store) else loaded).add(n.id)
        elif isinstance(n, ast.arg):
            params.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs.add(n.name)
        elif isinstance(n, ast.Attribute):
            attrs.add(n.attr)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            params.update(n.names)  # never rename declared globals
        elif isinstance(n, ast.keyword) and n.arg:
            attrs.add(n.arg)
    if re.search(r'\b(locals|globals|vars|eval|exec|getattr|setattr)\s*\(', code):
        return None
    cand = stored - params - defs - KW - attrs
    existing = stored | loaded | params | defs | attrs | KW
    mapping = {}
    for nme in sorted(cand):
        t = _translate(nme, table)
        if t and t not in existing and t not in mapping.values() and t.isidentifier() and not keyword.iskeyword(t):
            mapping[nme] = t
    if not mapping:
        return None
    lines = code.splitlines(keepends=True)
    edits = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id in mapping:
            L = lines[n.lineno - 1]
            a, b = _byte2char(L, n.col_offset), _byte2char(L, n.end_col_offset)
            edits.append((n.lineno, a, b, mapping[n.id]))
    out = _apply_edits(code, edits)
    ast.parse(out)
    return out

# ------------------------------------------------------------- idiom rewrites (AST)
class DeIdiom(ast.NodeTransformer):
    def __init__(self):
        self.k = 0
    def visit_For(self, node):
        self.generic_visit(node)
        it = node.iter
        if (isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == 'enumerate'
                and len(it.args) == 1 and not it.keywords and isinstance(it.args[0], ast.Name)
                and isinstance(node.target, ast.Tuple) and len(node.target.elts) == 2
                and all(isinstance(e, ast.Name) for e in node.target.elts)):
            i, v = node.target.elts
            seq = it.args[0]
            node.target = ast.Name(i.id, ast.Store())
            node.iter = ast.Call(ast.Name('range', ast.Load()), [ast.Call(ast.Name('len', ast.Load()), [ast.Name(seq.id, ast.Load())], [])], [])
            node.body.insert(0, ast.Assign([ast.Name(v.id, ast.Store())], ast.Subscript(ast.Name(seq.id, ast.Load()), ast.Name(i.id, ast.Load()), ast.Load())))
            self.k += 1
        return node
    def visit_AugAssign(self, node):
        self.generic_visit(node)
        if isinstance(node.target, ast.Name) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, (int, float)) and not isinstance(node.value.value, bool):
            self.k += 1
            return ast.Assign([ast.Name(node.target.id, ast.Store())], ast.BinOp(ast.Name(node.target.id, ast.Load()), node.op, node.value))
        return node
    def _comp_to_loop(self, target, comp):
        if not isinstance(comp, ast.ListComp) or len(comp.generators) != 1 or comp.generators[0].is_async:
            return None
        g = comp.generators[0]
        body = [ast.Expr(ast.Call(ast.Attribute(ast.Name(target, ast.Load()), 'append', ast.Load()), [comp.elt], []))]
        for cond in reversed(g.ifs):
            body = [ast.If(cond, body, [])]
        return [ast.Assign([ast.Name(target, ast.Store())], ast.List([], ast.Load())),
                ast.For(g.target, g.iter, body, [])]
    def visit_Assign(self, node):
        self.generic_visit(node)
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            r = self._comp_to_loop(node.targets[0].id, node.value)
            if r:
                self.k += 1
                return r
        return node

class Idiom(ast.NodeTransformer):
    def __init__(self):
        self.k = 0
    def visit_For(self, node):
        self.generic_visit(node)
        it = node.iter
        # for i in range(len(s)): v = s[i] ...  ->  for i, v in enumerate(s)
        if (isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == 'range' and len(it.args) == 1
                and isinstance(it.args[0], ast.Call) and isinstance(it.args[0].func, ast.Name) and it.args[0].func.id == 'len'
                and len(it.args[0].args) == 1 and isinstance(it.args[0].args[0], ast.Name) and isinstance(node.target, ast.Name)
                and node.body and isinstance(node.body[0], ast.Assign) and len(node.body[0].targets) == 1
                and isinstance(node.body[0].targets[0], ast.Name)):
            a = node.body[0]
            seq, i = it.args[0].args[0].id, node.target.id
            v = a.value
            if (isinstance(v, ast.Subscript) and isinstance(v.value, ast.Name) and v.value.id == seq
                    and isinstance(v.slice, ast.Name) and v.slice.id == i):
                node.iter = ast.Call(ast.Name('enumerate', ast.Load()), [ast.Name(seq, ast.Load())], [])
                node.target = ast.Tuple([ast.Name(i, ast.Store()), ast.Name(a.targets[0].id, ast.Store())], ast.Store())
                node.body = node.body[1:] or [ast.Pass()]
                self.k += 1
        return node
    def visit_Assign(self, node):
        self.generic_visit(node)
        # x = x + k  ->  x += k   (numeric constant only)
        if (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.BinOp)
                and isinstance(node.value.left, ast.Name) and node.value.left.id == node.targets[0].id
                and isinstance(node.value.right, ast.Constant) and isinstance(node.value.right.value, (int, float))):
            self.k += 1
            return ast.AugAssign(ast.Name(node.targets[0].id, ast.Store()), node.value.op, node.value.right)
        return node
    def visit_Module(self, node):
        self.generic_visit(node)
        node.body = self._fold(node.body)
        return node
    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        node.body = self._fold(node.body)
        return node
    def _fold(self, body):
        # r = []; for t in it: [if c:] r.append(e)  ->  r = [e for t in it if c]
        out, i = [], 0
        while i < len(body):
            a = body[i]
            b = body[i + 1] if i + 1 < len(body) else None
            if (isinstance(a, ast.Assign) and len(a.targets) == 1 and isinstance(a.targets[0], ast.Name)
                    and isinstance(a.value, ast.List) and not a.value.elts and isinstance(b, ast.For) and not b.orelse
                    and len(b.body) == 1):
                r = a.targets[0].id
                s, conds = b.body[0], []
                while isinstance(s, ast.If) and not s.orelse and len(s.body) == 1:
                    conds.append(s.test)
                    s = s.body[0]
                uses_r = sum(1 for x in ast.walk(b) if isinstance(x, ast.Name) and x.id == r)
                tgt = {x.id for x in ast.walk(b.target) if isinstance(x, ast.Name)}
                later = {x.id for st in body[i + 2:] for x in ast.walk(st) if isinstance(x, ast.Name)}
                if (uses_r == 1 and not (tgt & later) and isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)
                        and isinstance(s.value.func, ast.Attribute)
                        and s.value.func.attr == 'append' and isinstance(s.value.func.value, ast.Name)
                        and s.value.func.value.id == r and len(s.value.args) == 1):
                    out.append(ast.Assign([ast.Name(r, ast.Store())],
                               ast.ListComp(s.value.args[0], [ast.comprehension(b.target, b.iter, conds, 0)])))
                    self.k += 1
                    i += 2
                    continue
            out.append(a)
            i += 1
        return out

def roundtrip(code):
    return ast.unparse(ast.parse(code)) + '\n'

def _ast_tf(code, T):
    tree = ast.parse(code)
    t = T()
    tree = t.visit(tree)
    if t.k == 0:
        return None
    ast.fix_missing_locations(tree)
    return ast.unparse(tree) + '\n'

def deidiom(code):
    return _ast_tf(code, DeIdiom)

def idiom(code):
    return _ast_tf(code, Idiom)

# ------------------------------------------------------------- layout
def black_fmt(code):
    import black
    try:
        return black.format_str(code, mode=black.Mode())
    except Exception:
        return None

SPACED = {'=', '==', '!=', '<=', '>=', '+', '-', '*', '/', '//', '%', '<', '>', '+=', '-=', '*=', '/='}

def noise(code, seed=0, p=0.6):
    """Novice-like whitespace irregularities: unspaced operators and commas,
    occasional double spaces, stray blank lines. Strings/comments untouched."""
    rng = random.Random(seed)
    toks = _toks(code)
    edits = []
    for a, b in zip(toks, toks[1:]):
        if a.end[0] != b.start[0]:
            continue
        gap_a, gap_b = a.end[1], b.start[1]
        if gap_b - gap_a < 1:
            continue
        if (a.type == tokenize.OP and (a.string in SPACED or a.string == ',')) or (b.type == tokenize.OP and b.string in SPACED):
            r = rng.random()
            if r < p:
                edits.append((a.end[0], gap_a, gap_b, ''))
            elif r < p + 0.1:
                edits.append((a.end[0], gap_a, gap_b, '  '))
    out = _apply_edits(code, edits)
    lines = out.splitlines()
    res = []
    for L in lines:
        res.append(L)
        if L.strip() and rng.random() < 0.08:
            res.append('')
    out = '\n'.join(res) + '\n'
    ast.parse(out)
    return out

TRANSFORMS = {
    'strip': strip,
    'cmt_en': lambda c: comments(c, 'en'), 'cmt_pt': lambda c: comments(c, 'pt'),
    'cmt_zh': lambda c: comments(c, 'zh'), 'cmt_ar': lambda c: comments(c, 'ar'),
    'l2eng': l2eng,
    'ids_pt': lambda c: rename(c, EN_PT), 'ids_en': lambda c: rename(c, PT_EN),
    'rt': roundtrip, 'deidiom': deidiom, 'idiom': idiom,
    'black': black_fmt, 'noise': noise,
}

def apply(name, code):
    try:
        out = TRANSFORMS[name](code)
    except Exception:
        return None
    if out is None or out.strip() == code.strip():
        return None
    return out
