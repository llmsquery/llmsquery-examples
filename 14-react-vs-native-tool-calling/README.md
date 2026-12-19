# 14-react-vs-native-tool-calling

Text ReAct vs native tool calls on the same 5 questions with a local 3B model; JSON results and logs.

Article: [ReAct Prompting Explained: How LLM Agents Reason and Act](https://llmsquery.com/react-prompting/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `react_vs_native.py`
- `react_vs_native_v1.py`
- `results-run1-v1-all.json`
- `results-run2-v2-native.json`
- `results-run2-v2-react.json`
- `run-log-1.txt`
- `run-log-2-v2.txt`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
