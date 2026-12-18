# Real local-LLM test on an entry-level laptop (17 December 2026)

**Machine:** Intel Core i5-1135G7 laptop, 7.7 GB RAM, NVIDIA GeForce MX330 (2 GB VRAM, driver 511.69) + Intel Iris Xe, Windows 11. (From `nvidia-smi` and Windows system info on the test machine.)
**Runtime:** Ollama 0.40.22 (`ollama --version`; runner shown by `ollama ps`: llamacpp).
**Model:** `llama3.2:3b` — 3.2B parameters, **Q4_K_M** quantization (`ollama show`), 2.0 GB on disk (`ollama list`), **2.6 GB loaded** at a 4,096-token context (`ollama ps`).
**Settings:** temperature 0, seed 42, num_ctx 4096, non-streaming `/api/generate`; three prompts (explain RAG in ~150 words; write an iterative Fibonacci function with a docstring and two doctests; summarise local vs cloud LLM trade-offs in five bullets). Script: `bench.py`; raw output: `result_llama3.2_3b_default.json`, `result_llama3.2_3b_cpu.json`.

| Mode | Placement (`ollama ps`) | Cold load | Prompt processing | Generation speed |
|---|---|---|---|---|
| Default (automatic offload) | 66% CPU / 34% GPU | 17.2 s | 15.7–98.9 tok/s | **7.5–9.1 tok/s** |
| CPU only (`num_gpu: 0`) | 100% CPU | 4.9 s | 50.8–121.9 tok/s | **7.3–8.3 tok/s** |

## Findings
- A 3B model at Q4_K_M is usable on an 8 GB laptop: about 8 tokens/s, so a 150-word answer takes roughly 25–45 s end to end.
- A 2 GB GPU barely helps: partial offload added about 0.2–0.8 tok/s to generation but made the cold load slower (17 s vs 5 s). On machines like this, CPU and RAM decide performance.
- Quality check: the generated `fibonacci()` was correct (we ran it: fib(0..9) = 0,1,1,2,3,5,8,13,21,34; fib(50) = 12,586,269,025; raises ValueError for negative n) but it **ignored the request for doctests**. Small models can miss parts of multi-part instructions, so check their output.

## Caveats
- One run per prompt and mode; results vary with background load, thermals and the laptop power plan (not recorded).
- Prompt-processing figures include very short prompts, so the range is wide.
