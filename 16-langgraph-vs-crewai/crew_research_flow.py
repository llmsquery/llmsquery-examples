"""Variant C (CrewAI): the same two steps as a Flow (no agents), with typed state."""
import os, pathlib
from pydantic import BaseModel
from crewai import LLM
from crewai.flow.flow import Flow, start, listen

SOURCE = pathlib.Path(__file__).parent / "data" / "mcp-notes.txt"
QUESTION = "What changed in the MCP 2026-07-28 specification revision?"
llm = LLM(model="ollama/llama3.2:3b", temperature=0, seed=42,
          base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"))

class ResearchState(BaseModel):
    facts: str = ""
    summary: str = ""

class ResearchFlow(Flow[ResearchState]):
    @start()
    def research(self):
        notes = SOURCE.read_text(encoding="utf-8")
        self.state.facts = llm.call(f"Source text:\n{notes}\n\nList the facts from the source text "
                                    f"that answer: {QUESTION}\nUse only the source. One fact per line.")

    @listen(research)
    def summarise(self):
        self.state.summary = llm.call(f"Facts:\n{self.state.facts}\n\nWrite a 3-sentence summary "
                                      f"answering: {QUESTION}\nUse only these facts.")
        return self.state.summary

if __name__ == "__main__":
    flow = ResearchFlow()
    out = flow.kickoff()
    print("FACTS:\n" + flow.state.facts + "\n\nSUMMARY:\n" + out)
