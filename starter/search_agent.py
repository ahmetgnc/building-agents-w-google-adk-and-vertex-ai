import os

from google.adk.agents import Agent
from google.adk.tools import AgentTool, google_search

# Definition of an agent tool that accesses Grounding with Google Search

# Read the instructions from a file in the same
# directory as this file.
script_dir = os.path.dirname(os.path.abspath(__file__))
instruction_file_path = os.path.join(script_dir, "search-prompt.txt")
with open(instruction_file_path, "r") as f:
  instruction = f.read()

# Model choice: gemini-3.5-flash
# - The search agent has a single, narrow job: run Google Search and summarize
#   what it finds. It does not need the extra reasoning of a larger model.
# - It is called from inside the root agent's turn, so its latency adds
#   directly to the customer's wait. Flash answers quickly at a low cost.
# - gemini-3.5-flash-lite is faster still, but lite models are more likely
#   to answer from their own knowledge instead of calling the search tool,
#   which defeats the purpose of a grounded search agent.
# - gemini-3.8-flash is a newer model, but this simple search task does not
#   benefit enough from it to justify the extra latency.
model = "gemini-3.5-flash"

# The Google Search grounding tool is the only tool this agent uses.
tools = [
  google_search,
]

bird_search_agent = Agent(
  name="bird_search_agent",
  description=(
    "Searches the web with Google Search to answer general questions about "
    "birds, such as species facts, diet, care, behavior and health."
  ),
  instruction=instruction,
  model=model,
  tools=tools,
)

# Wrap the search agent so the root agent can call it like any other tool.
bird_search_agent_tool = AgentTool(agent=bird_search_agent)
