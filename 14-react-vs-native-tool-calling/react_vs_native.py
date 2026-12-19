"""Text-based ReAct (Thought/Action/Observation) vs native tool calling on the same questions.
Runs against a local Ollama server, standard library only. Wiki facts are fictional.
v2: tool-description examples no longer contain wiki values (v1 used 48000+31500 and 'Project Falcon')."""
import ast, json, operator, re, sys, time, urllib.request

MODEL, URL, MAX_STEPS = "llama3.2:3b", "http://localhost:11434/api/chat", 8
OPTS = {"temperature": 0, "seed": 42, "num_ctx": 4096}

WIKI = {  # a tiny fictional company wiki
    "Project Falcon": "Project Falcon is a data-pipeline rewrite led by Maya Okafor. Kickoff: 3 March 2026. Budget: 48,000 EUR.",
    "Project Heron": "Project Heron is a customer-support chatbot led by Daniel Reyes. Kickoff: 17 August 2026. Budget: 31,500 EUR.",
    "Maya Okafor": "Maya Okafor is a staff engineer based in the Lisbon office. She joined the company in 2021.",
    "Daniel Reyes": "Daniel Reyes is an engineering manager based in the Toronto office. He joined the company in 2019.",
    "Lisbon office": "The Lisbon office opened in 2018 and has 42 employees.",
    "Toronto office": "The Toronto office opened in 2015 and has 65 employees.",
}

def search(query: str) -> str:
    """Return the wiki page whose title best matches the query, or suggest titles."""
    generic = {"project", "office", "the", "of"}
    words = set(re.findall(r"\w+", query.lower())) - generic
    score, title = max((len(words & set(t.lower().split())), t) for t in WIKI)
    if score == 0:
        return f"No page found for '{query}'. Pages: {', '.join(WIKI)}."
    return WIKI[title]

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.USub: operator.neg}

def calculate(expression: str) -> str:
    """Evaluate + - * / on numbers without eval()."""
    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp): return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp): return OPS[type(n.op)](ev(n.operand))
        raise ValueError("unsupported expression")
    return str(ev(ast.parse(expression.replace(",", ""), mode="eval").body))

TOOLS = {"search": search, "calculate": calculate}

def chat(messages, **extra):
    body = {"model": MODEL, "messages": messages, "stream": False, "options": dict(OPTS)}
    if "stop" in extra: body["options"]["stop"] = extra.pop("stop")
    body.update(extra)
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0 = time.perf_counter()
    r = json.load(urllib.request.urlopen(req, timeout=600))
    return r["message"], time.perf_counter() - t0, r.get("prompt_eval_count", 0), r.get("eval_count", 0)

# ---------------------------------------------------------------- text ReAct
REACT_PROMPT = """Answer the question about our company wiki by interleaving Thought, Action and Observation steps.
Thought: reason about what you know and what to do next.
Action: exactly one of
  search[query]          look up a page in the company wiki
  calculate[expression]  evaluate arithmetic, e.g. calculate[12*(3+4)]
  finish[answer]         give the final answer and stop
Write one Thought and one Action, then stop and wait. The system will reply with the Observation.
Never write an Observation yourself. If the wiki does not contain the answer, use finish[unknown].

Example:
Question: How many employees work in the office where Lena Fischer is based?
Thought: I need to find which office Lena Fischer is based in.
Action: search[Lena Fischer]
Observation: Lena Fischer is a designer based in the Berlin office.
Thought: Now I need the number of employees in the Berlin office.
Action: search[Berlin office]
Observation: The Berlin office opened in 2020 and has 18 employees.
Thought: The Berlin office has 18 employees.
Action: finish[18]"""

ACTION_RE = re.compile(r"Action:\s*(\w+)\s*\[(.*?)\]", re.S)

def run_text_react(question, use_stop=True, log=print):
    messages = [{"role": "system", "content": REACT_PROMPT},
                {"role": "user", "content": f"Question: {question}"}]
    st = {"llm_calls": 0, "tool_calls": 0, "parse_failures": 0, "invented_observations": 0,
          "latency_s": 0.0, "prompt_tokens": 0, "output_tokens": 0, "answer": None}
    for step in range(1, MAX_STEPS + 1):
        msg, dt, pt, ot = chat(messages, **({"stop": ["Observation:"]} if use_stop else {}))
        st["llm_calls"] += 1; st["latency_s"] += dt; st["prompt_tokens"] += pt; st["output_tokens"] += ot
        text = msg.get("content", "")
        if "Observation:" in text:                      # model wrote its own observation
            st["invented_observations"] += 1
            log(f"    [model invented]: {text.split('Observation:', 1)[1].strip()[:160]!r}")
            text = text.split("Observation:", 1)[0]
        log(f"  step {step} model> {text.strip()}")
        m = ACTION_RE.search(text)
        if not m:
            st["parse_failures"] += 1
            obs = "Invalid format. Reply with one 'Thought:' line and one 'Action: tool[input]' line."
        else:
            tool, arg = m.group(1).lower(), m.group(2).strip()
            text = text[:m.end()]                       # drop anything after the first action
            if tool == "finish":
                st["answer"] = arg; return st
            st["tool_calls"] += 1
            try:
                obs = TOOLS[tool](arg)
            except Exception as e:
                obs = f"ERROR: {type(e).__name__}: {e}"
        log(f"  step {step} Observation: {obs}")
        messages += [{"role": "assistant", "content": text.strip()},
                     {"role": "user", "content": f"Observation: {obs}"}]
    st["answer"] = "STOPPED: step limit"; return st

# ---------------------------------------------------------------- native tools
SCHEMAS = [
    {"type": "function", "function": {"name": "search", "description": "Look up a page in the company wiki by name (a project, person or office).",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "calculate", "description": "Evaluate an arithmetic expression, e.g. '12*(3+4)'.",
     "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}}},
]
NATIVE_SYSTEM = ("Answer questions about our company wiki. Use the search tool to look things up and the "
                 "calculate tool for arithmetic. If the wiki does not contain the answer, say you don't know.")

def run_native(question, log=print):
    messages = [{"role": "system", "content": NATIVE_SYSTEM}, {"role": "user", "content": question}]
    st = {"llm_calls": 0, "tool_calls": 0, "parse_failures": 0, "invented_observations": 0,
          "latency_s": 0.0, "prompt_tokens": 0, "output_tokens": 0, "answer": None}
    for step in range(1, MAX_STEPS + 1):
        msg, dt, pt, ot = chat(messages, tools=SCHEMAS)
        st["llm_calls"] += 1; st["latency_s"] += dt; st["prompt_tokens"] += pt; st["output_tokens"] += ot
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            st["answer"] = msg.get("content", "").strip(); return st
        for c in calls:
            name, args = c["function"]["name"], c["function"]["arguments"]
            st["tool_calls"] += 1
            try:
                obs = TOOLS[name](**args)
            except Exception as e:
                st["parse_failures"] += 1 if isinstance(e, (KeyError, TypeError)) else 0
                obs = f"ERROR: {type(e).__name__}: {e}"
            log(f"  step {step} tool_call> {name}({json.dumps(args)}) -> {obs}")
            messages.append({"role": "tool", "tool_name": name, "content": obs})
    st["answer"] = "STOPPED: step limit"; return st

QUESTIONS = [
    ("Who leads Project Heron?", "Daniel Reyes"),
    ("In which city is the office of the person who leads Project Falcon?", "Lisbon"),
    ("What is the combined budget of Project Falcon and Project Heron in EUR?", "79,500"),
    ("How many years after their office opened did the leader of Project Heron join the company?", "4"),
    ("What is the budget of Project Osprey?", "unknown (no such page)"),
]

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    runners = {"react": lambda q: run_text_react(q, True), "react_nostop": lambda q: run_text_react(q, False),
               "native": run_native}
    results = []
    for name in ([mode] if mode != "all" else ["react", "native", "react_nostop"]):
        for q, expected in QUESTIONS:
            print(f"\n=== [{name}] Q: {q}  (expected: {expected})")
            st = runners[name](q)
            print(f"  ANSWER: {st['answer']!r} | llm_calls={st['llm_calls']} tool_calls={st['tool_calls']} "
                  f"parse_failures={st['parse_failures']} invented_obs={st['invented_observations']} "
                  f"latency={st['latency_s']:.1f}s tokens_in={st['prompt_tokens']} tokens_out={st['output_tokens']}")
            results.append({"mode": name, "question": q, "expected": expected, **st})
    out = f"results-{mode}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    json.dump(results, open(out, "w", encoding="utf-8"), indent=1)
    print("\nsaved", out)
