# L6 test: chat vs fill-in-the-middle (FIM) on local Ollama (18 December 2026)

**Machine:** same i5-1135G7 laptop as `tests/ollama-laptop` (7.7 GB RAM, 2 GB MX330), Windows 11.
**Runtime:** Ollama 0.40.22. **Model:** `llama3.2:3b` (Q4_K_M, 2.0 GB on disk; `ollama ps`: 2.6 GB loaded, 66%/34% CPU/GPU, 4,096 context).
**Script:** `fim_chat_test.py` (run with `python -I fim_chat_test.py`); raw output in `result.json`. Temperature 0, seed 42. No VS Code or extension was installed; the script sends the same kinds of HTTP requests the extensions send.

| Request | Endpoint | Result |
|---|---|---|
| Chat: "Write is_palindrome(s) ignoring case and non-alphanumerics" | `POST /v1/chat/completions` (OpenAI-compatible) | HTTP 200, 41 completion tokens, 11.6 s wall time (model already loaded). Code correct when we ran it on 5 cases (Panama sentence True, "race a car" False, "No lemon, no melon" True, "" True, " " True). |
| FIM: prefix `def is_even(n: int) -> bool:\n    ` + suffix `\n\nprint(is_even(4))\n` | `POST /api/generate` with `suffix` | **HTTP 400**: `registry.ollama.ai/library/llama3.2:3b does not support insert` (2.0 s) |
| Same FIM request | `POST /v1/completions` with `suffix` | **HTTP 400**, same "does not support insert" error |
| Same prefix, no suffix, `raw: true` | `POST /api/generate` | HTTP 200, 64 tokens in 6.28 s eval (about 10.2 tok/s). The model wrote a docstring and comment and hit the 64-token limit before finishing `return n % 2 == 0`: it "chatters" instead of completing. |
| `POST /api/show` | | capabilities: `completion`, `tools` (no `insert`) |

## Findings
- A chat/instruct model like Llama 3.2 3B works for the chat side (Copilot Chat via the Ollama extension, Cline, Continue chat) on a basic laptop.
- It cannot do real autocomplete: Ollama refuses `suffix` requests for models whose template has no FIM slot, and reports this as the missing `insert` capability. Ollama sets `insert` when the model's template uses `.Suffix` (server/images.go). `qwen2.5-coder:*-base` templates on ollama.com contain `<|fim_prefix|>…<|fim_suffix|>…<|fim_middle|>`, so they qualify.
- Check before configuring an autocomplete model: `ollama show <model>` → Capabilities must list `insert`.

## Caveats
One run per request on one machine; not a benchmark. We did not test a FIM model (pulling one was outside this test's scope) and did not install VS Code extensions.

---

# Follow-up: real FIM autocomplete test with `qwen2.5-coder:1.5b-base` (18 December 2026)

**Model:** `qwen2.5-coder:1.5b-base`: 1.5B parameters, Q4_K_M, 986 MB download, Apache 2.0. `ollama show` lists the capabilities `completion` and **`insert`**; llama3.2:3b has no `insert`. Loaded size 758 MB at a 2,048-token context. Ollama placed it **100% on CPU** on this laptop.
**Request:** `POST /api/generate` with `prompt` (code before the cursor) and `suffix` (code after it), the same shape an autocomplete extension sends. Settings: temperature 0, seed 42, `num_predict` 64. Five Python tasks, each run twice. We then ran prefix + completion + suffix and compared the printed output with the expected result. Script: `fim_coder_test.py`; raw output: `result_fim_coder.json`.

| Task (cursor inside the function) | Completion | Correct when run |
|---|---|---|
| `is_even(n)` | `return n % 2 == 0` | Yes |
| `mean(xs)` | `return sum(xs) / len(xs)` | Yes |
| `count_vowels`, inside the loop | `if ch in "aeiou": count += 1` | Yes |
| `fahrenheit_to_celsius` (with docstring) | `return (f - 32) * 5 / 9` | Yes |
| `dedupe(items) -> list` (keep order) | `seen = set()` loop with `yield item` | **No**: the logic is right, but `yield` turns it into a generator, so it prints a generator object instead of `[3, 1, 2]` |

Both rounds gave identical completions.

**Latency (time for Ollama to answer, from its `total_duration`):**
- **Cold start**, first request with the model loading: **4.4 s**, of which 3.6 s was loading the model.
- **Warm**: **0.56–1.8 s per completion**. One- and two-line completions took about 0.56–1.29 s; the 27-token `dedupe` completion took about 1.6–1.8 s.
- Generation speed was about **16–18 tokens/s**. Prompt processing took under 0.1 s for these short files.

**Side finding (Windows):** our Python client (`urllib`) took about **2 s longer per request** when the URL used `localhost` instead of `127.0.0.1`. Ollama's own timing was the same either way, so the extra time came from resolving the name `localhost` on this machine, not from the model. If local requests feel slow on Windows, try `http://127.0.0.1:11434` as the endpoint.

## Findings
- A 1 GB FIM model gives working one-line autocomplete on a basic laptop with no usable GPU: 4 of 5 completions were correct, and warm latency was under a second for short completions.
- Expect subtle mistakes. The wrong completion looked right at a glance; only running it showed the bug. Ghost text still needs review.
- The first suggestion after the model loads is slow (about 4 s). Ollama unloads idle models after 5 minutes by default, so expect another cold start after a pause.

## Caveats
One laptop, five small Python tasks, two runs each. This is not a benchmark of model quality, and no VS Code extension was installed.
