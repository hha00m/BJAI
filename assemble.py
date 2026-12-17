"""Merge human and AI units into data/all.jsonl, de-duplicate, and attach
linguistic-marker annotations computed identically for every unit."""
import ast, hashlib, io, json, re, tokenize, warnings
warnings.filterwarnings('ignore')

# Romance-language function words / common exercise vocabulary (accent-free forms
# included because learners often omit accents in identifiers).
LEX = set('''
numero numeros valor valores digite informe resultado media soma somar maior menor nome idade
lista palavra frase salario preco voce qual quantos quantas entre ano anos produto total contador
vezes primeiro segundo terceiro tabuada aluno alunos nota notas dobro triplo raiz metade dia mes
mes semana hoje inteiro real fim inicio opcao opcoes sair continuar jogador jogo pessoa pessoas
homens mulheres sexo maiores menores pares impares par impar quadrado cubo distancia velocidade
tempo minutos segundos horas metros centimetros milimetros litros dinheiro carteira reais dolar
desconto aumento novo nova velho cidade estado frase letra letras vogais consoante consoantes
verdadeiro falso entao senao enquanto para cada com sem sobre ate depois antes agora
numero_ cuantos cual edad nombre precio resultado suma promedio mayor menor ingrese ingresa
escriba mostrar imprimir calcular dato datos cadena lista_ fecha hora usuario contrasena
'''.split())
ASCII_WORD = re.compile(r'[A-Za-z]+')

def text_parts(code):
    """Return (comments+docstrings+strings text, identifier list)."""
    comments, strings, idents = [], [], []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(code).readline):
            if tok.type == tokenize.COMMENT:
                comments.append(tok.string)
            elif tok.type == tokenize.STRING:
                strings.append(tok.string)
            elif tok.type == tokenize.NAME:
                idents.append(tok.string)
    except Exception:
        pass
    return ' '.join(comments), ' '.join(strings), idents

def nonascii_letters(s):
    return sum(1 for ch in s if ord(ch) > 127 and ch.isalpha())

def marker(code):
    com, strs, idents = text_parts(code)
    na = nonascii_letters(com) + nonascii_letters(strs) + nonascii_letters(' '.join(idents))
    words = [w.lower() for w in ASCII_WORD.findall(com + ' ' + strs)]
    idw = []
    for i in idents:
        idw += [p.lower() for p in re.split(r'_|(?<=[a-z])(?=[A-Z])', i) if p]
    lex = sum(1 for w in words + idw if w in LEX)
    return dict(nonascii=na, lexhits=lex, l2=int(na >= 3 or lex >= 2))

def key(code):
    return hashlib.md5(re.sub(r'\s+', '', code).encode()).hexdigest()

H = [json.loads(l) for l in open('data/human.jsonl', encoding='utf-8')]
items = json.load(open('work/gen_items.json', encoding='utf-8'))
src_of = {u['id']: u['source'] for u in H}
out, seen = [], set()
for u in H:
    seen.add(key(u['code']))
    out.append(dict(id=u['id'], label=0, pool=u['pool'], source=u['source'], unit_type=u['unit_type'],
                    task=u.get('task', ''), model='human', persona='', lang='', code=u['code']))
nd = nb = nm = 0
for it in items:
    p = f"work/gen_out/{it['ai_id']}.py"
    try:
        c = open(p, encoding='utf-8').read().replace('\r\n', '\n').replace('\t', '    ').rstrip() + '\n'
    except FileNotFoundError:
        nm += 1
        continue
    try:
        ast.parse(c)
    except Exception:
        nb += 1
        continue
    k = key(c)
    if k in seen:
        nd += 1
        continue
    seen.add(k)
    # AI units are clustered with the human source whose task they re-implement
    source = src_of.get(it['src_id'], 'refactory-' + it.get('task', '')) if it['src_id'] else 'refactory-' + it['task']
    out.append(dict(id=it['ai_id'], label=1, pool=it['pool'], source=source, unit_type=it['unit_type'],
                    task=it.get('task', ''), model=it['model'], persona=it['persona'], lang=it['lang'],
                    src_id=it['src_id'], code=c))
for u in out:
    u.update(marker(u['code']))
    u['nlines'] = len([l for l in u['code'].splitlines() if l.strip()])
with open('data/all.jsonl', 'w', encoding='utf-8') as fh:
    for u in out:
        fh.write(json.dumps(u, ensure_ascii=False) + '\n')
print('AI dropped: missing', nm, 'unparseable', nb, 'duplicate', nd)
from collections import Counter
c = Counter((u['pool'], u['label']) for u in out)
l2 = Counter((u['pool'], u['label']) for u in out if u['l2'])
for k in sorted(c):
    print(k, c[k], 'L2-marked:', l2[k], f'({100 * l2[k] / c[k]:.0f}%)')
