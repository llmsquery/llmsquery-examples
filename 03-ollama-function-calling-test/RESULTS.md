# Real tool-calling test: Ollama + llama3.2:3b (18 December 2026)

**Machine:** same laptop as `tests/ollama-laptop` (Intel Core i5-1135G7, 7.7 GB RAM, GeForce MX330 2 GB), Windows 11.
**Runtime:** Ollama 0.40.22. **Model:** `llama3.2:3b` (3.2B, Q4_K_M, `ollama show` lists capabilities `completion`, `tools`).
**Settings:** temperature 0, seed 42, num_ctx 4096, non-streaming. Three tools: `get_weather(city, unit enum)`, `convert_currency(amount: number, from_currency, to_currency)`, `get_time(timezone)`. Scripts: `fc_test.py` (+ `fc_test_lib.py`), `fc_followup.py`, `fc_escape_hatch.py`. Raw output: `fc_results_run1.json`, `fc_results_run2.json`, `fc_followup_results.json`, `fc_escape_hatch_results.json`. Tools were never executed against real services; the weather result fed back in the round trip was a hard-coded illustrative value.

## Results (native `/api/chat`; `/v1/chat/completions` gave the same calls)

| Prompt | Expected | What came back | Verdict |
|---|---|---|---|
| "What's the weather in Dhaka right now, in celsius?" | 1 call get_weather | `get_weather {"city":"Dhaka","unit":"celsius"}` | Correct |
| "What's the weather in Paris and in Tokyo?" | 2 parallel calls | two `get_weather` calls (Paris, Tokyo), both with `unit: celsius` (not asked for) | Correct calls; filled an optional argument on its own |
| "Convert 250 US dollars to euros, and tell me the current time in London." | 2 different calls | `convert_currency {"amount":"250","from_currency":"USD","to_currency":"EUR"}` + `get_time {"timezone":"Europe/London"}` | Right tools, but `amount` is the string "250" although the schema says number |
| "What is the capital of France?" | no call | `get_weather {"city":"Paris","unit":"celsius"}` | Wrong: unneeded call |
| Same, with a system prompt "only call tools when needed" | no call | `get_weather` Paris again | Wrong |
| "Explain in one sentence what a REST API is." (with system prompt) | no call | `convert_currency {"amount":"100","from_currency":"USD","to_currency":"EUR"}` | Wrong: invented call |
| Same, no system prompt | no call | `get_time {"timezone":"UTC"}` | Wrong |
| Round trip: tool result `{"temperature":24,"condition":"haze"...}` sent back as `role: tool` | final answer | "The current weather in Dhaka is haze with a temperature of 24 degrees Celsius." | Correct |
| Mitigation: added an `answer_directly(answer)` tool; capital question | answer_directly | `get_weather` Paris | Still wrong |
| Mitigation; REST API question | answer_directly | `answer_directly` with an answer that expands REST as "Representational State of Resource" | Used the escape hatch, answer factually wrong (REST = Representational State Transfer) |
| Mitigation; weather and two-tool prompts | unchanged | same correct calls as above (amount still a string) | No regression |

- Run 1 and run 2 of `fc_test.py` returned identical tool calls (temperature 0, seed 42).
- Format difference: native `/api/chat` returns `arguments` as a JSON **object**; `/v1/chat/completions` returns `arguments` as a JSON **string** (OpenAI format) with `finish_reason: "tool_calls"`. Both include an `id` per call (e.g. `call_xphiq4t5`) and an `index`.
- Latency (warm model, 4K context, mostly CPU): 3.6–11.6 s per request; one run each, not a benchmark.

## Why the model calls a tool for everything
`ollama show llama3.2:3b --template` shows that when tools are present, the template appends to the **last user message**: "Given the following functions, please respond with a JSON for a function call with its proper arguments that best answers the given prompt." So the prompt format itself pushes the model to call something. This matches BFCL V4's irrelevance-detection score for Llama-3.2-3B-Instruct (FC): 52.06% (leaderboard last updated 2026-04-12).

## Takeaways
1. A 3B model handles clear single and parallel calls well.
2. It cannot be trusted to decide *whether* to call a tool; route or gate tool access in code, or use a larger model.
3. Validate argument types against the schema (string "250" vs number).
4. Parse `arguments` differently depending on the endpoint (object vs string).

## Caveats
One machine, one small model, 4–8 prompts per test, one run each (two for the main script). Not a benchmark.

## Article snippets (run 18 Dec 2026)
- `snippet_native.py` (requests + /api/chat loop, one tool): printed "The current weather in Dhaka is haze with a temperature of 24 degrees Celsius." on 3 of 3 runs after a first run hit a transient error (`KeyError: 'message'`; the script now prints the raw response if `message` is missing).
- `snippet_openai.py` (openai 2.32.0 client, /v1, only the convert_currency tool, prompt "Convert 250 US dollars to euros."): returned `amount: 250` as a number, so validation passed. With the two-part prompt ("...and tell me the current time in London.") and the same single tool it returned `amount: '250'` and jsonschema reported "'250' is not of type 'number'". Argument types vary with the prompt.
