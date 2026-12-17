"""Turn task descriptions into LLM generation requests.
Generators see only the description (never the human code)."""
import glob, json, os, random
rng = random.Random(11)
MODELS = ['haiku', 'sonnet', 'opus', 'fable']

REFACTORY = {
 'q1': "def search(x, seq): seq is a sorted list or tuple (ascending). Return the index at which x should be inserted to keep seq sorted, i.e. the position of the first element that is greater than or equal to x; if no such element exists return len(seq). Works for empty sequences.",
 'q2': "Birthdays are given as tuples (month, day), e.g. (\"May\", \"15\"). Implement three functions: unique_day(day, possible_birthdays) returns True if exactly one birthday in the list has that day; unique_month(month, possible_birthdays) returns True if exactly one birthday has that month; contains_unique_day(month, possible_birthdays) returns True if some birthday in that month has a day that is unique in the whole list.",
 'q3': "def remove_extras(lst): return a new list with all repeated occurrences of any element removed, keeping the first occurrence and the original order. For example remove_extras([5, 2, 1, 2, 3]) returns [5, 2, 1, 3].",
 'q4': "def sort_age(lst): each person is a tuple (gender, age), e.g. [(\"M\", 23), (\"F\", 19), (\"M\", 30)]. Return the list sorted so that older people come first: [(\"M\", 30), (\"M\", 23), (\"F\", 19)]. No two people have the same age.",
 'q5': "def top_k(lst, k): return the k greatest values of the list of integers lst, as a list sorted in descending order. You may use any sorting algorithm, but you may not use sort or sorted.",
}

items = []
desc = {}
for f in glob.glob('work/desc_out/*.jsonl'):
    for l in open(f, encoding='utf-8'):
        if l.strip():
            d = json.loads(l)
            desc[d['id']] = d
for i, (hid, d) in enumerate(sorted(desc.items())):
    pool = hid.rsplit('-', 1)[0]
    persona = 'student' if pool.startswith('LRN') and rng.random() < 0.5 else 'plain'
    items.append(dict(ai_id='AI-' + hid, src_id=hid, pool=pool, lang=d['lang'], persona=persona,
                      unit_type='function' if pool in ('EXP-EN', 'EXP-L2', 'TRAIN') else 'script',
                      description=d['description']))
k = 0
for q, txt in REFACTORY.items():
    for j in range(60):
        items.append(dict(ai_id=f'AI-NOV-EN-{q}-{j:02d}', src_id='', pool='NOV-EN', lang='en',
                          persona='student' if j % 2 else 'plain', unit_type='function', task=q,
                          description=txt))
rng.shuffle(items)
os.makedirs('work/gen_in', exist_ok=True)
B = 36
nb = 0
for i in range(0, len(items), B):
    batch = items[i:i + B]
    model = MODELS[nb % 4]
    for it in batch:
        it['model'] = model
    json.dump(batch, open(f'work/gen_in/gen_{nb:02d}_{model}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    nb += 1
json.dump(items, open('work/gen_items.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(items), 'requests in', nb, 'batches')
