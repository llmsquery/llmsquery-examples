"""Research-and-summarise in CrewAI: two agents, two tasks, sequential crew."""
import os, pathlib
from crewai import Agent, Task, Crew, Process, LLM

SOURCE = pathlib.Path(__file__).parent / "data" / "mcp-notes.txt"
QUESTION = "What changed in the MCP 2026-07-28 specification revision?"
llm = LLM(model="ollama/llama3.2:3b", temperature=0, seed=42,
          base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"))

researcher = Agent(role="Researcher", goal="Find the facts in the source text that answer {question}",
                   backstory="You extract facts from documents and never add outside knowledge.", llm=llm)
writer = Agent(role="Writer", goal="Summarise the researcher's facts accurately",
               backstory="You write short, precise summaries.", llm=llm)

research = Task(description="Source text:\n{notes}\n\nList the facts from the source text that answer: "
                            "{question}\nUse only the source. One fact per line.",
                expected_output="A list of facts, one per line", agent=researcher)
summarise = Task(description="Write a 3-sentence summary answering: {question}\nUse only the facts "
                             "from the previous task.",
                 expected_output="A 3-sentence summary", agent=writer, context=[research])

crew = Crew(agents=[researcher, writer], tasks=[research, summarise], process=Process.sequential)

if __name__ == "__main__":
    out = crew.kickoff(inputs={"question": QUESTION, "notes": SOURCE.read_text(encoding="utf-8")})
    print("FACTS:\n" + research.output.raw + "\n\nSUMMARY:\n" + out.raw)
