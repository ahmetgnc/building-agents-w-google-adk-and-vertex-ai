import os

from google.adk.agents import Agent
from google.adk.sessions import InMemorySessionService
from toolbox_core import ToolboxSyncClient

from .datastore import datastore_search_tool
from .search_agent import bird_search_agent_tool

# Configure short-term session to use the in-memory service.
# Sessions keep the history of the current conversation so the agent can
# answer follow-up questions ("What kind of bird did she own?"). Nothing is
# stored after the conversation ends, which is all this project requires.
session_service = InMemorySessionService()

# Read the instructions from a file in the same
# directory as this agent.py file.
script_dir = os.path.dirname(os.path.abspath(__file__))
instruction_file_path = os.path.join(script_dir, "agent-prompt.txt")
with open(instruction_file_path, "r") as f:
    instruction = f.read()

# Model choice: gemini-3.5-flash
# The root agent must pick the right tool for each question, keep track of
# the conversation ("she", "they", "that") and write a friendly reply.
# Models considered:
# - gemini-3.5-flash-lite: fastest and cheapest, but lite models are less
#   reliable at choosing between several tools and resolving follow-ups.
# - gemini-3.8-flash: strongest reasoning, but slower per turn.
# - gemini-3.5-flash: reliable tool selection with low latency, which suits
#   a customer-facing chat on the store website.
model = "gemini-3.5-flash"

# Connect to the MCP Toolbox server that exposes the product database.
toolbox_url = os.environ.get("TOOLBOX_URL", "http://127.0.0.1:5000")
db_client = ToolboxSyncClient(toolbox_url)

# Set up the tools that we will be using for the root agent
tools = [
    # Product prices from the Cloud SQL for MySQL database (MCP Toolbox)
    db_client.load_tool("get-product-price"),
    # Store hours, history and staff from the Vertex AI Search datastore
    datastore_search_tool,
    # General bird questions answered with Grounding with Google Search
    bird_search_agent_tool,
]

# Create our agent
root_agent = Agent(
    name="bettys_bird_boutique_agent",
    description=(
        "Customer support agent for Betty's Bird Boutique that answers "
        "questions about the store, its products and prices, and birds in general."
    ),
    instruction=instruction,
    model=model,
    tools=tools,
)
