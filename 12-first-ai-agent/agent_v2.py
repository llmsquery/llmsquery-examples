"""v2: same loop + clearer tool description, error-retry instruction and a repeated-call guard.
A minimal AI agent loop: LLM + tools + loop + memory + goal.
Runs against a local Ollama server (no framework, standard library only)."""
import ast, json, operator, pathlib, sys, urllib.request

MODEL, URL, MAX_STEPS = "llama3.2:3b", "http://localhost:11434/api/chat", 6
WORKSPACE = pathlib.Path(__file__).parent / "workspace"
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}

def calculator(expression: str) -> str:
    """Safely evaluate + - * / ** on numbers (no eval())."""
    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp): return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp): return OPS[type(n.op)](ev(n.operand))
        raise ValueError("unsupported expression")
    return str(ev(ast.parse(expression, mode="eval").body))

def read_file(filename: str) -> str:
    """Read a text file from the workspace folder only."""
    path = (WORKSPACE / filename).resolve()
    if WORKSPACE.resolve() not in path.parents: raise ValueError("outside workspace")
    return path.read_text(encoding="utf-8")

TOOLS = {"calculator": calculator, "read_file": read_file}
SCHEMAS = [
    {"type": "function", "function": {"name": "calculator", "description": "Evaluate an arithmetic expression with + - * / ** and parentheses, e.g. '0.175*2480+99'. Write percentages as decimals.",
     "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read a text file from the workspace, e.g. 'notes.txt'.",
     "parameters": {"type": "object", "properties": {"filename": {"type": "string"}}, "required": ["filename"]}}},
]

def chat(messages):
    body = json.dumps({"model": MODEL, "messages": messages, "tools": SCHEMAS, "stream": False,
                       "options": {"temperature": 0, "seed": 42}}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["message"]

def run_agent(goal: str) -> str:
    messages = [{"role": "system", "content": "You are a careful assistant. Use the tools when they help. "
                 "Never guess numbers: use the calculator for arithmetic. "
                 "When a tool returns a result, use it; do not call the same tool again with the same arguments. "
                 "If a tool returns an ERROR, fix the arguments and call it again."},
                {"role": "user", "content": goal}]                      # short-term memory
    seen = set()
    for step in range(1, MAX_STEPS + 1):
        reply = chat(messages)                                         # think
        messages.append(reply)
        calls = reply.get("tool_calls") or []
        if not calls:                                                  # no tool call = final answer
            return reply.get("content", "")
        for call in calls:                                             # act
            name, args = call["function"]["name"], call["function"]["arguments"]
            key = name + json.dumps(args, sort_keys=True)
            try:
                if key in seen: raise RuntimeError("repeated call; you already have this result, answer now")
                seen.add(key)
                result = TOOLS[name](**args)
            except Exception as e:                                     # errors go back to the model
                result = f"ERROR: {type(e).__name__}: {e}"
            print(f"  step {step}: {name}({json.dumps(args)}) -> {result!r}")
            messages.append({"role": "tool", "tool_name": name, "content": result})  # observe
    return "Stopped: step limit reached."

if __name__ == "__main__":
    for goal in sys.argv[1:]:
        print(f"GOAL: {goal}")
        print(f"FINAL: {run_agent(goal)}\n")
