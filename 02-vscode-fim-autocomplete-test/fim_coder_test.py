"""Real FIM (autocomplete) test with qwen2.5-coder:1.5b-base on Ollama. Sends the same /api/generate + suffix
request an autocomplete extension sends, then runs prefix+completion+suffix to check the code."""
import json, time, urllib.request, subprocess, io, contextlib
URL = 'http://127.0.0.1:11434/api/generate'
MODEL = 'qwen2.5-coder:1.5b-base'
TASKS = [
 ('is_even', 'def is_even(n: int) -> bool:\n    ', '\n\nprint(is_even(4), is_even(7))\n', 'True False'),
 ('mean', 'def mean(xs: list[float]) -> float:\n    ', '\n\nprint(mean([1, 2, 3, 4]))\n', '2.5'),
 ('count_vowels', 'def count_vowels(s: str) -> int:\n    count = 0\n    for ch in s.lower():\n        ', '\n    return count\n\nprint(count_vowels("Hello World"))\n', '3'),
 ('f_to_c', 'def fahrenheit_to_celsius(f: float) -> float:\n    """Convert Fahrenheit to Celsius."""\n    ', '\n\nprint(fahrenheit_to_celsius(212))\n', '100.0'),
 ('dedupe', 'def dedupe(items: list) -> list:\n    """Remove duplicates, keeping the first occurrence order."""\n    ', '\n\nprint(dedupe([3, 1, 3, 2, 1]))\n', '[3, 1, 2]'),
]
def gen(prefix, suffix):
    body = json.dumps({'model': MODEL, 'prompt': prefix, 'suffix': suffix, 'stream': False,
                       'options': {'temperature': 0, 'seed': 42, 'num_predict': 64, 'num_ctx': 2048}}).encode()
    t = time.time(); r = json.load(urllib.request.urlopen(urllib.request.Request(URL, body, {'Content-Type': 'application/json'}), timeout=600))
    return r, time.time() - t
def run(src):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): exec(src, {})
        return buf.getvalue().strip()
    except Exception as e: return f'ERROR {type(e).__name__}: {e}'
subprocess.run(['ollama', 'stop', MODEL], capture_output=True); subprocess.run(['ollama', 'stop', 'llama3.2:3b'], capture_output=True); time.sleep(2)
out = {'model': MODEL, 'runs': []}
for rnd in (1, 2):
    for name, pre, suf, want in TASKS:
        r, wall = gen(pre, suf); comp = r['response']
        got = run(pre + comp + suf)
        row = {'round': rnd, 'task': name, 'wall_s': round(wall, 2), 'server_total_s': round(r.get('total_duration',0)/1e9, 2), 'prompt_eval_s': round(r.get('prompt_eval_duration',0)/1e9, 2), 'load_s': round(r.get('load_duration', 0)/1e9, 2),
               'gen_tokens': r.get('eval_count'), 'gen_tok_s': round(r['eval_count']/(r['eval_duration']/1e9), 1) if r.get('eval_duration') else None,
               'completion': comp, 'output': got, 'expected': want, 'correct': got == want}
        out['runs'].append(row)
        if rnd == 1 and name == 'is_even':
            out['ollama_ps'] = subprocess.run(['ollama', 'ps'], capture_output=True, text=True).stdout
json.dump(out, open('result_fim_coder.json', 'w'), indent=1)
for x in out['runs']:
    print(x['round'], x['task'], 'wall', x['wall_s'], 'server', x['server_total_s'], 'load', x['load_s'], 'tok', x['gen_tokens'], '@', x['gen_tok_s'], 'correct', x['correct'], '|', repr(x['completion'])[:90])
print(out['ollama_ps'])
