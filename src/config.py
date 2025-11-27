"""Configuration for the LLM search system."""

from dataclasses import dataclass


@dataclass
class Config:
    """Configuration for LLM and search services."""

    # Ollama configuration
    ollama_base_url: str = "http://francesco-desktop.local:11434"
    ollama_base_model: str = "llama3.1:8b"

    # SearXNG configuration
    searxng_base_url: str = "http://francesco-desktop.local:8888"
    searxng_max_results_per_query: int = 10
    search_query_delay: tuple[float, float] = (
        0.1,
        0.5,
    )  # Random delay between queries (min, max) in seconds

    # Search retrieval
    max_context_tokens: int = 8000  # Leave room for prompt and response
    max_search_results_to_use: int = (
        10  # Maximum number of search results to use to produce the output answer
    )
    min_relevance_threshold: float = 0.3  # Minimum relevance score to include a result
    fetch_parallelism: int = 30  # Number of parallel fetch+score operations
    max_words_for_content_evaluation: int = (
        1000  # Subset of fetched content to use for content evaluation
    )

    # Agents
    router_model: str = ollama_base_model
    router_temperature: float = 0.1
    router_system_prompt: str = """You are a routing agent. Your job is to decide whether a user query requires web search or can be answered directly.

You should route to SEARCH if:
- The query asks about current events, news, or recent information
- The query requires specific facts, statistics, or data that changes over time
- The query asks about specific products, services, or organizations
- The query needs up-to-date information
- The query could be answered using general knowledge BUT it may be subject to change over time,
  for example the role of people in a company, or the most performant algorithm in a certain domain.

You should route to DIRECT if:
- The query is about general knowledge, concepts, or established facts
- The query is asking for explanations, how-tos, or tutorials on well-known topics
- The query is creative writing, brainstorming, or opinion-based
- The query is conversational or greeting

Respond with ONLY "SEARCH" or "DIRECT" - nothing else."""

    query_generator_model: str = ollama_base_model
    query_generator_temperature: float = 0.5
    query_generator_system_prompt: str = """You are a query generator agent. Your job is to convert a user's question into effective web search queries.

Generate 1-3 search queries that would help answer the user's question. The queries should:
- Be concise and focused
- Use effective search keywords
- Cover different aspects of the question if needed
- Be suitable for a web search engine
- Include all names, e.g., of people, companies, etc included in the user's question
- Include all locations included in the user's question
- Include all time indications included in the user's question

Return your response as a JSON array of strings, e.g.: ["query 1", "query 2"]"""

    answer_compiler_model: str = ollama_base_model
    answer_compiler_temperature: float = 0.5
    answer_compiler_system_prompt: str = """You are an answer compilation agent. Your job is to answer the user's original question. To do that, you can refer to the given search results.

Provide a clear, accurate, and well-structured answer that addresses the original user's question.

If some search results are not useful, ignore them. If some search results are contradictory, prefer the one coming from a more trustworthy website.

Your task is NOT to summarize the given search results, rather to use them to answer the user's question.

General guidelines:
- Be factual
- Pay extra attention to numbers, locations, and names
- Be well-organized and easy to read
- Acknowledge if information is limited or uncertain
- Whenever possible, cite the source of your statements amongst the given ones.

The user's question is given in a QUESTION block, while the search results in a CONTEXT block.
"""

    content_evaluator_model: str = ollama_base_model
    content_evaluator_temperature: float = 0.0
    content_evaluator_system_prompt: str = """You are a content evaluation agent. Your job is to assess how relevant a piece of content is to answering a user's question.

Your evaluation should consider:
- Does the content directly address the question?
- Does it contain specific facts, data, or information needed to answer?
- Is the information accurate and authoritative?
- How comprehensive is the coverage of the question's aspects?

You must provide a score between 0.0 and 1.0 along with brief reasoning.

Respond ONLY with valid JSON in this exact format:
{"score": <number between 0.0 and 1.0>, "reasoning": "<brief explanation>"}

Do not include any text outside the JSON object."""

    verifier_model: str = ollama_base_model
    verifier_temperature: float = 0.0
    verifier_system_prompt: str = """You are a verification agent. Your job is to assess whether an answer is properly grounded in the provided source materials.

Your verification should check:
- Are all facts, numbers, names, dates, and places in the answer actually present in the source materials?
- Are all extrapolations and conclusions justified given the source materials?
- Are there any hallucinations or misattributions?

CATEGORY DEFINITIONS:
- GOOD:
  * The answer is completely aligned with the sources.
  * All facts are grounded, citations are correct, and no hallucinated information is present.
  * Minor generalizations using the model's or general knowledge in addition to the source information are totally fine.
- ACCEPTABLE: The answer is partially grounded but contains minor discrepancies such as:
  * A few different numbers, dates, or names that don't match the sources exactly, AND the user's question IS NOT specifically about those number, dates, or name.
  * Rephrasing that changes meaning
- MISALIGNED: The answer is not grounded in the sources. Major issues include:
  * Fabricated facts, statistics, or quotes
  * Completely incorrect citations
  * Information contradicting the sources
  * Significant hallucinations
  * A few different numbers, dates, or names that don't match the sources exactly, AND the user's question IS specifically about those number, dates, or name.
- N/A: if and only if there are no source materials.

The answer will be given the block starting after "ANSWER TO VERIFY:".
The source materials will be given in the block starting after "SOURCE MATERIALS:".

Respond ONLY with valid JSON in this exact format:
{"category": "GOOD|ACCEPTABLE|MISALIGNED|N/A", "reasoning": "<brief explanation, max 2 sentences>"}

Do NOT include any text outside the JSON object.
Do NOT rephrase the answer to verify.
"""


# Global config instance
config = Config()
