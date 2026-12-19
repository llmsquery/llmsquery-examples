"""One task, three architectures: chatbot, agentic workflow (chain), agent.

Task: quote prices from a tiny product catalogue, with 15% VAT.
Runs against a local Ollama server (llama3.2:3b), standard library only.
"""
import json
import re
import sys
import time
import urllib.request

OLLAMA = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096}
VAT = 0.15

CATALOGUE = {
    "KB-101": {"name": "mechanical keyboard", "price": 49.00},
    "MS-220": {"name": "wireless mouse", "price": 18.50},
    "CB-030": {"name": "USB-C cable (1 m)", "price": 6.75},
}
CATALOGUE_TEXT = "\n".join(
    f"{sku}: {p['name']}, ${p['price']:.2f}" for sku, p in CATALOGUE.items()
)

STATS = {"calls": 0, "tokens": 0}


def chat(messages, tools=None, fmt=None):
    """One LLM call. Counts calls and tokens (prompt + generated)."""
    body = {"model": MODEL, "messages": messages, "stream": False, "options": OPTIONS}
    if tools:
        body["tools"] = tools
    if fmt:
        body["format"] = fmt
    req = urllib.request.Request(OLLAMA, json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        data = json.load(r)
    STATS["calls"] += 1
    STATS["tokens"] += data.get("prompt_eval_count", 0) + data.get("eval_count", 0)
    return data["message"]


# ---------------------------------------------------------------- 1. chatbot
def chatbot(question):
    system = ("You are a shop assistant. Catalogue (prices exclude VAT):\n"
              f"{CATALOGUE_TEXT}\nVAT is 15%. Answer the customer briefly.")
    msg = chat([{"role": "system", "content": system},
                {"role": "user", "content": question}])
    return msg["content"]


# ------------------------------------------- 2. agentic workflow (fixed chain)
def workflow(question, trace=None):
    # Step 1 (LLM): extract the order as JSON.
    extract = chat([
        {"role": "system", "content":
            "Extract the order from the message. Catalogue:\n" + CATALOGUE_TEXT +
            '\nReply only with JSON: {"items": [{"sku": "...", "qty": 1}]}'},
        {"role": "user", "content": question}], fmt="json")
    if trace is not None:
        trace.append("step 1 extract -> " + extract["content"].strip())
    try:
        items = json.loads(extract["content"])["items"]
        subtotal = sum(CATALOGUE[i["sku"]]["price"] * int(i["qty"]) for i in items)
    except (KeyError, ValueError, TypeError) as e:
        return f"[workflow stopped: could not parse order: {e!r}]"
    # Step 2 (code): deterministic maths.
    total = round(subtotal * (1 + VAT), 2)
    facts = f"items={items}, subtotal=${subtotal:.2f}, total incl. 15% VAT=${total:.2f}"
    if trace is not None:
        trace.append("step 2 code -> " + facts)
    # Step 3 (LLM): write the reply from computed facts only.
    reply = chat([
        {"role": "system", "content":
            "Write a short reply to the customer using ONLY these facts: " + facts},
        {"role": "user", "content": question}])
    return reply["content"]


# ------------------------------------------------- 3. agent (tool-using loop)
def lookup_price(product):
    p = product.lower()
    for sku, item in CATALOGUE.items():
        if sku.lower() == p or any(w in item["name"].lower() for w in p.split() if len(w) > 3):
            return json.dumps({"sku": sku, "name": item["name"], "price": item["price"]})
    return json.dumps({"error": f"no product matching '{product}'"})


HELPFUL_ERRORS = False  # agent_v2 switches this on


def calculator(expression):
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        if HELPFUL_ERRORS:
            return json.dumps({"error": "calculator accepts plain numbers only. Call "
                               "lookup_price first, then pass the returned prices, "
                               "e.g. '2 * 10.5 + 4'."})
        return json.dumps({"error": "only numbers and + - * / ( ) allowed"})
    return json.dumps({"result": round(eval(expression), 4)})  # input is whitelisted


TOOLS = [
    {"type": "function", "function": {
        "name": "lookup_price",
        "description": "Look up one product's price (excluding VAT) by name or SKU.",
        "parameters": {"type": "object", "properties": {
            "product": {"type": "string", "description": "e.g. 'wireless mouse'"}},
            "required": ["product"]}}},
    {"type": "function", "function": {
        "name": "calculator",
        "description": "Evaluate an arithmetic expression, e.g. '2 * 10.5 + 4'.",
        "parameters": {"type": "object", "properties": {
            "expression": {"type": "string"}}, "required": ["expression"]}}},
]
FUNCS = {"lookup_price": lookup_price, "calculator": calculator}


AGENT_PROMPT = ("You are a shop assistant. VAT is 15%. Use lookup_price for every product "
                "and calculator for every calculation, then answer briefly.")
AGENT_V2_PROMPT = ("You are a shop assistant. VAT is 15%. First call lookup_price once for "
                   "each product. Then call calculator with plain numbers from those "
                   "results. Never guess a price. Then answer briefly.")


def agent(question, max_steps=6, trace=None, system=AGENT_PROMPT):
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": question}]
    for _ in range(max_steps):
        msg = chat(messages, tools=TOOLS)
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            return msg["content"]
        for c in calls:
            name, args = c["function"]["name"], c["function"]["arguments"]
            try:
                result = FUNCS[name](**args)
            except Exception as e:  # bad tool name or arguments
                result = json.dumps({"error": repr(e)})
            if trace is not None:
                trace.append(f"{name}({json.dumps(args)}) -> {result}")
            messages.append({"role": "tool", "content": result, "tool_name": name})
    return "[agent stopped: step limit reached]"


def agent_v2(question, trace=None):
    """Same loop; clearer instructions and a tool error that says how to recover."""
    global HELPFUL_ERRORS
    HELPFUL_ERRORS = True
    try:
        return agent(question, trace=trace, system=AGENT_V2_PROMPT)
    finally:
        HELPFUL_ERRORS = False


QUESTIONS = [
    ("Q1", "How much do 3 USB-C cables cost including VAT?", ["23.29"]),
    ("Q2", "I need 2 mechanical keyboards and 1 wireless mouse. What is the total with VAT?",
     ["133.97", "133.98"]),
    ("Q3", "Is it cheaper to buy 3 wireless mice or 1 mechanical keyboard, and by how much "
           "before VAT?", ["6.50", "6.5"]),
]

if __name__ == "__main__":
    chat([{"role": "user", "content": "hi"}])  # warm-up: load the model
    results = []
    for qid, q, expected in QUESTIONS:
        for name, fn in [("chatbot", chatbot), ("workflow", workflow), ("agent", agent),
                         ("agent_v2", agent_v2)]:
            STATS.update(calls=0, tokens=0)
            trace = []
            t0 = time.perf_counter()
            answer = fn(q) if name == "chatbot" else fn(q, trace=trace)
            secs = time.perf_counter() - t0
            hit = any(e in answer for e in expected)
            row = {"q": qid, "arch": name, "seconds": round(secs, 1),
                   "llm_calls": STATS["calls"], "tokens": STATS["tokens"],
                   "contains_expected": hit, "answer": answer, "trace": trace}
            results.append(row)
            print(f"\n=== {qid} | {name} | {secs:.1f}s | {STATS['calls']} calls | "
                  f"{STATS['tokens']} tokens | expected value present: {hit}")
            for t in trace:
                print("   tool:", t)
            print(answer.strip())
            sys.stdout.flush()
    with open(sys.argv[1] if len(sys.argv) > 1 else "results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
