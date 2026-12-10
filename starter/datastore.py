import os

from google.api_core.client_options import ClientOptions
from google.cloud import discoveryengine_v1 as discoveryengine

# Definition of a tool that accesses a Vertex AI Search Datastore
# containing Betty's Bird Boutique documents (store hours, history, staff).

#
# This is based on code provided by Google at
# https://cloud.google.com/generative-ai-app-builder/docs/samples/genappbuilder-search
#
# Choices made relative to the Google sample:
# - The request is built with plain dicts instead of the protobuf classes
#   (discoveryengine.SearchRequest, SearchRequest.ContentSearchSpec, ...)
#   because the protobuf class definitions are not visible to all IDEs.
#   The equivalent class is noted in a comment next to each dict.
# - The sample asks for document snippets and an LLM-generated summary.
#   Our documents are short PDFs and the root agent already uses an LLM to
#   write the answer, so we ask for CHUNKS instead. Chunks return the
#   relevant passage of the source document, which gives the agent more
#   context than a snippet and avoids paying for a second summary.
# - Query expansion and spell correction are switched to AUTO so that
#   customer questions with typos or different wording still find matches.
#
# Class definitions are available at
# https://cloud.google.com/python/docs/reference/discoveryengine/latest/google.cloud.discoveryengine_v1.types
#

# Maximum number of chunks to return for a single query.
MAX_SEARCH_RESULTS = 5


def search(
    project_id: str,
    location: str,
    engine_id: str,
    search_query: str,
) -> list[str]:
  """
  Runs a search against a Vertex AI Search app and returns matching text chunks.

  Args:
    project_id: Google Cloud project ID that owns the Vertex AI Search app.
    location: Location of the app, such as "global", "us" or "eu".
    engine_id: ID of the Vertex AI Search app (engine).
    search_query: The text to search for.

  Returns:
    A list of text passages from the indexed documents, most relevant first.
  """
  #  For more information, refer to:
  # https://cloud.google.com/generative-ai-app-builder/docs/locations#specify_a_multi-region_for_your_data_store
  client_options = (
    ClientOptions(api_endpoint=f"{location}-discoveryengine.googleapis.com")
    if location != "global"
    else None
  )

  # Create a client
  client = discoveryengine.SearchServiceClient(client_options=client_options)

  # The full resource name of the search app serving config
  serving_config = f"projects/{project_id}/locations/{location}/collections/default_collection/engines/{engine_id}/servingConfigs/default_config"

  # discoveryengine.SearchRequest.ContentSearchSpec
  content_search_spec = {
    # Return chunks (relevant passages) instead of whole documents.
    "search_result_mode": discoveryengine.SearchRequest.ContentSearchSpec.SearchResultMode.CHUNKS,
    # discoveryengine.SearchRequest.ContentSearchSpec.ChunkSpec
    # Include the neighbouring chunk on each side so a passage is not cut off
    # mid-thought (for example, a staff bio split across two chunks).
    "chunk_spec": {
      "num_previous_chunks": 1,
      "num_next_chunks": 1,
    },
  }

  # discoveryengine.SearchRequest
  request = {
    "serving_config": serving_config,
    "query": search_query,
    "page_size": MAX_SEARCH_RESULTS,
    "content_search_spec": content_search_spec,
    # discoveryengine.SearchRequest.QueryExpansionSpec
    # Broaden the query when there are too few exact matches.
    "query_expansion_spec": {
      "condition": discoveryengine.SearchRequest.QueryExpansionSpec.Condition.AUTO,
    },
    # discoveryengine.SearchRequest.SpellCorrectionSpec
    # Correct typos in the customer's question automatically.
    "spell_correction_spec": {
      "mode": discoveryengine.SearchRequest.SpellCorrectionSpec.Mode.AUTO,
    },
  }

  page_result = client.search(request)

  # Convert the search results into a list of strings. Each result holds one
  # chunk; we also add the content of its neighbouring chunks, if any.
  results = []
  for result in page_result:
    chunk = result.chunk
    if not chunk or not chunk.content:
      continue
    passages = [c.content for c in chunk.chunk_metadata.previous_chunks]
    passages.append(chunk.content)
    passages.extend(c.content for c in chunk.chunk_metadata.next_chunks)
    results.append("\n".join(passages))

  return results


def datastore_search_tool(search_query: str):
  """
  Searches Betty's Bird Boutique documents for store-specific information.

  Use this for questions about the store itself: opening hours for each day
  of the week, the store's history and its founder Betty, and the current
  staff members and their birds.

  Args:
    search_query (str): What the customer wants to know about the store,
      written as a short search query, for example "Thursday opening hours"
      or "who is Betty".

  Returns:
    A list of relevant passages from the store documents, the string
    "No results found." if nothing matched, or an error message.
  """
  try:
    results = search(
      project_id=os.environ.get("DATASTORE_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT")),
      location=os.environ.get("DATASTORE_LOCATION", "global"),
      engine_id=os.environ.get("DATASTORE_ENGINE_ID"),
      search_query=search_query,
    )
    if not results:
      return "No results found."
    return results
  except Exception as e:
    return f"A problem occurred while searching the store documents: {e}"
