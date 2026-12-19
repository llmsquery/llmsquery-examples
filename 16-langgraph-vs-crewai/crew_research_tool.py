"""Variant B (CrewAI): the researcher agent must call a read_notes tool itself."""
import os, pathlib
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool

DATA = pathlib.Path(__file__).parent / "data"
QUESTION = "What changed in the MCP 2026-07-28 specification revision?"
llm = LLM(model="ollama/llama3.2:3b", temperature=0, seed=42,
          base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"))

@tool("read_notes")
def read_notes(filename: str) -> str:
    """Read a research notes file from the data folder, e.g. 'mcp-notes.txt'."""
    path = (DATA / filename).resolve()
    if path.parent != DATA.resolve() or not path.exists():
        return f"Error: no file named {filename!r}"
    return path.read_text(encoding="utf-8")

researcher = Agent(role="Researcher", goal="Find the facts in the notes file that answer {question}",
                   backstory="You extract facts from documents and never add outside knowledge.",
                   tools=[read_notes], llm=llm, max_iter=5)
writer = Agent(role="Writer", goal="Summarise the researcher's facts accurately",
               backstory="You write short, precise summaries.", llm=llm)

research = Task(description="Use the read_notes tool to read 'mcp-notes.txt'. Then list the facts from it "
                            "that answer: {question}\nUse only the file. One fact per line.",
                expected_output="A list of facts, one per line", agent=researcher)
summarise = Task(description="Write a 3-sentence summary answering: {question}\nUse only the facts "
                             "from the previous task.",
                 expected_output="A 3-sentence summary", agent=writer, context=[research])

crew = Crew(agents=[researcher, writer], tasks=[research, summarise], process=Process.sequential)

if __name__ == "__main__":
    out = crew.kickoff(inputs={"question": QUESTION})
    print("FACTS:\n" + research.output.raw + "\n\nSUMMARY:\n" + out.raw)
