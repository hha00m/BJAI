"""Check that every counterfactual rewrite preserves behaviour on the Refactory
test suites: original and rewritten programs must give identical outputs on all
test inputs. Programs run in an isolated subprocess (python -I) with a timeout."""
import json, os, subprocess, sys, glob, tempfile
import transforms as T

REF = os.environ.get('AICF_REF', '/tmp/claude-0/-home-claude/1495947e-75e1-5990-8904-25853731cb87/scratchpad/dl/refactory/data')
RUNNER = r'''
import sys, json, io, contextlib, signal, copy
codes = json.load(open(sys.argv[1], encoding="utf-8"))
tests = json.load(open(sys.argv[2]))
def alarm(*a): raise TimeoutError()
signal.signal(signal.SIGALRM, alarm)
res = []
for code in codes:
    g, out = {}, []
    try:
        signal.alarm(3)
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(code, "unit", "exec"), g)
            for t in tests:
                try:
                    r = eval(t, dict(g))
                    out.append(repr(r))
                except TimeoutError:
                    raise
                except Exception as e:
                    out.append("ERR " + type(e).__name__)
        signal.alarm(0)
    except BaseException as e:
        signal.alarm(0)
        out = ["FAIL " + type(e).__name__]
    res.append(out)
print(json.dumps(res))
'''

def tests_for(q):
    d = os.path.join(REF, f'question_{q[1:]}', 'ans')
    return [open(f).read().strip() for f in sorted(glob.glob(os.path.join(d, 'input_*.txt')))]

def run(codes, tests, tmp):
    cp = os.path.join(tmp, 'units.json')
    json.dump(codes, open(cp, 'w', encoding='utf-8'))
    tp = os.path.join(tmp, 'tests.json')
    json.dump(tests, open(tp, 'w'))
    try:
        r = subprocess.run([sys.executable, '-I', os.path.join(tmp, 'runner.py'), cp, tp],
                           capture_output=True, text=True, timeout=120, cwd=tmp)
        return json.loads(r.stdout)
    except subprocess.TimeoutExpired:
        return 'TIMEOUT'

def main():
    U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
    units = [u for u in U if u['pool'] in ('NOV-EN', 'NOV-BUG') and u['task']]
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, 'runner.py'), 'w').write(RUNNER)
        cache = {}
        for u in units:
            tests = cache.setdefault(u['task'], tests_for(u['task']))
            names, codes = [], [u['code']]
            for name in T.TRANSFORMS:
                c = T.apply(name, u['code'])
                if c is not None:
                    names.append(name); codes.append(c)
            outs = run(codes, tests, tmp)
            for name, o in zip(names, outs[1:]):
                ok = o == outs[0]
                a, b = res.get(name, (0, 0))
                res[name] = (a + ok, b + 1)
    print(f'{"transform":10s} preserved/applied')
    for k, (a, b) in res.items():
        print(f'{k:10s} {a}/{b} = {100 * a / b:.1f}%')
    json.dump({k: dict(preserved=a, applied=b) for k, (a, b) in res.items()},
              open('results/semantics_check.json', 'w'), indent=1)

if __name__ == '__main__':
    os.makedirs('results', exist_ok=True)
    main()
