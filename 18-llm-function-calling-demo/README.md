# 18-llm-function-calling-demo

The function-calling cycle in plain Python against a local model: parallel calls, argument validation and a tool_choice check.

Article: [How LLM Function Calling Works (with a Python Example)](https://llmsquery.com/llm-function-calling/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `fc_demo.py`
- `fc_inspect.py`
- `fc_toolchoice.py`
- `inspect1.txt`
- `run1.txt`
- `run2.txt`
- `toolchoice.txt`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
