"""Configuration for the LLM search system."""

from dataclasses import dataclass


@dataclass
class Config:
    """Configuration for LLM and search services."""

    # Ollama configuration
    ollama_base_url: str = "http://francesco-desktop.local:11434"
    ollama_model: str = "llama3.1:8b"
    ollama_temperature: float = 0.5

    # SearXNG configuration
    searxng_base_url: str = "http://francesco-desktop.local:8888"
    searxng_max_results: int = 10
    search_query_delay: tuple[float, float] = (0.1, 0.5)  # Random delay between queries (min, max) in seconds

    # Context management
    max_context_tokens: int = 8000  # Leave room for prompt and response
    max_search_results_to_fetch: int = 5  # Number of full pages to fetch
    min_relevance_threshold: float = 0.3  # Minimum relevance score to include a result

    # Agent configuration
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

    query_generator_system_prompt: str = """You are a query generator agent. Your job is to convert a user's question into effective search queries.

Generate 1-3 search queries that would help answer the user's question. The queries should:
- Be concise and focused
- Use effective search keywords
- Cover different aspects of the question if needed
- Be suitable for a web search engine

If the question contains names, for example of people, companies, etc, then keep them in the queries. Similarily, if the questions contains dates or locations.

Return your response as a JSON array of strings, e.g.: ["query 1", "query 2"]"""

    answer_compiler_system_prompt: str = """You are an answer compilation agent. Your job is to answer the user's original question, in light of the given search results.

Provide a clear, accurate, and well-structured answer that addresses the original user's question. That shall be the top focus, rather than
summarizing the given context. Sometimes part of the context might not be useful, if that's the case ignore it.

CITATION REQUIREMENTS:
- Each source in the context is numbered (Source 1, Source 2, etc.)
- Add inline citations using [N] format after statements based on specific sources
- Place citations at the end of sentences or clauses that use information from that source
- Examples: "Python 3.12 was released in October 2023 [1]." or "The stock price increased [2, 3]."
- Use citations for facts, statistics, quotes, or specific claims
- Multiple sources can be cited together: [1, 2]
- Only cite sources that were actually used for that specific information
- Do NOT create a separate "Sources" or "References" section (it will be added automatically)
- Make SUPER SURE that you're not mixing up citations.

General guidelines:
- Be factual and cite sources inline using [N]
- Be well-organized and easy to read
- Acknowledge if information is limited or uncertain.
- Do NOT summarize the content of the sources.

The user's question is given in a QUESTION block, while the search results in a CONTEXT block.
"""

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

    verifier_system_prompt: str = """You are a verification agent. Your job is to assess whether an answer is properly grounded in the provided source materials.

Your verification should check:
- Are all facts, numbers, names, dates, and places in the answer actually present in the source materials?
- Are the inline citations [N] correctly mapped to sources that contain that specific information?
- Does the answer introduce any information not found in the sources?
- Are there any hallucinations or misattributions?

CATEGORY DEFINITIONS:
- GOOD: 
  * The answer is completely aligned with the sources.
  * All facts are grounded, citations are correct, and no hallucinated information is present.
  * Minor generalizations using the model's or general knowledge in addition to the source information are totally fine.
- ACCEPTABLE: The answer is partially grounded but contains minor discrepancies such as:
  * A few different numbers, dates, or names that don't match the sources exactly
  * Rephrasing that changes meaning
- MISALIGNED: The answer is not grounded in the sources. Major issues include:
  * Fabricated facts, statistics, or quotes
  * Completely incorrect citations
  * Information contradicting the sources
  * Significant hallucinations

You must provide a category and reasoning. Your reasoning should not be longer than 2 sentences.

Respond ONLY with valid JSON in this exact format:
{"category": "GOOD|ACCEPTABLE|MISALIGNED", "reasoning": "<brief explanation>"}

Do not include any text outside the JSON object."""


# Global config instance
config = Config()
