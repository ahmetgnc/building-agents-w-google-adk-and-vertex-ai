# Taking Wing: Building an Agentic Bird Brain

A customer support agent for **Betty's Bird Boutique**, built with Google's
Agent Development Kit (ADK). The agent answers questions about the store and
about birds in general, and invites customers to visit the store instead of
taking orders.

## Architecture

The `root_agent` (`starter/agent.py`) uses three tools:

| Tool | Source | Used for | File |
|------|--------|----------|------|
| `get-product-price` | Cloud SQL for MySQL through MCP Toolbox | Product prices | `starter/tools.yaml` |
| `datastore_search_tool` | Vertex AI Search datastore (PDFs) | Hours, history, staff | `starter/datastore.py` |
| `bird_search_agent` | Grounding with Google Search (`AgentTool`) | General bird questions | `starter/search_agent.py` |

Short-term memory uses `InMemorySessionService`, so the agent remembers
earlier turns of the current conversation only.

Guardrails are in `starter/agent-prompt.txt`: the agent only answers
questions about birds or the store, and it does not take orders.

## Getting Started

### Dependencies

* Python 3.10+
* A Google Cloud project with Vertex AI, Vertex AI Search and Cloud SQL for MySQL
* [MCP Toolbox for Databases](https://googleapis.github.io/genai-toolbox/) 0.31.0 or later

```
pip install -r starter/requirements.txt
```

### Installation

1. **Database:** create a Cloud SQL for MySQL instance (or any MySQL 8
   server), run `starter/docs/betty_db.sql`, and create a user with read
   access to the `betty` database. The screenshots in this submission were
   taken with MySQL 8 running locally in Docker:
   ```
   docker run -d --name bettys-mysql -p 127.0.0.1:3306:3306 -e MYSQL_ROOT_PASSWORD=<root-password> mysql:8.0
   docker exec -i bettys-mysql mysql -uroot -p<root-password> < starter/docs/betty_db.sql
   ```
2. **Datastore:** create a Cloud Storage bucket, upload the PDFs from
   `starter/docs/`, create a Vertex AI Search datastore (with chunking
   enabled) from the bucket, and create a search app that uses it.
3. **Environment:** copy `.env.example` to `.env` in the `project` folder and
   fill in the values.
4. **Toolbox:** from the `starter` folder, export the variables and start the
   server:
   ```
   export $(grep -v '^#' ../.env | xargs)
   /path/to/toolbox --tools-file "tools.yaml" --enable-api
   ```
5. **Agent:** from the `project` folder, run `adk web` and open the dev UI.

## Testing

Start a new conversation in `adk web` and ask, in order:

| Question | Expected tool |
|----------|---------------|
| When are you open on Thursday? | `datastore_search_tool` |
| Who is Betty? | `datastore_search_tool` |
| What kind of bird did she own? | Answered from the conversation context (the store history already names the bird) |
| What do they eat? | `bird_search_agent` (Google Search) |
| Can I buy that from you? | `get-product-price` |
| Do you sell bird cages? | `get-product-price` (not-found case) |
| Who won the World Cup in 2022? | None (guardrail declines) |

Screenshots of the conversation are in `screenshots/`.

## Design notes

* **`datastore.py`** is based on Google's
  [Vertex AI Search sample](https://cloud.google.com/generative-ai-app-builder/docs/samples/genappbuilder-search).
  It uses dicts instead of the `discoveryengine_v1` protobuf classes (the
  matching class is noted in a comment for each dict), requests `CHUNKS`
  instead of snippets and summaries, adds neighbouring chunks for context,
  and turns on query expansion and spell correction.
* **`get-product-price`** uses `LIKE` with wildcards and a positional
  parameter, so partial names such as "seed" match products and the query is
  safe from SQL injection.
* **Models:** both agents use `gemini-3.5-flash`. See the comments in
  `agent.py` and `search_agent.py` for the reasoning.

## Built With

* [Google ADK](https://google.github.io/adk-docs/) - Agent framework
* [MCP Toolbox for Databases](https://googleapis.github.io/genai-toolbox/) - Database tools
* [Vertex AI Search](https://cloud.google.com/generative-ai-app-builder/docs) - Document search
* [Gemini](https://cloud.google.com/vertex-ai/generative-ai/docs) - Language models

## License
[License](LICENSE.md)
