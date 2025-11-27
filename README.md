# my-llm-search

An agentic LLM-based search system with web search capabilities. Uses LangGraph to orchestrate multiple specialized agents that work together to answer user queries intelligently.

## Features

- **Intelligent Routing**: Automatically determines whether to search the web or answer directly
- **Multi-Query Generation**: Converts questions into effective search queries
- **Parallel Fetch+Score Pipeline**: Concurrent URL fetching and relevance scoring (configurable parallelism, default: 5 workers)
- **AI-Powered Content Evaluation**: LLM scores each result's relevance (0.0 to 1.0)
- **Quality Filtering**: Automatically excludes low-relevance results below threshold (default: 0.3)
- **Smart Result Ranking**: Fetches all results, scores them, and keeps top N by relevance score
- **Token-Optimized Selection**: Allocates token budget to highest-ranked content
- **Answer Synthesis**: Compiles information from multiple sources into coherent answers
- **Inline Citations**: Automatic citation tracking with inline source references [N]
- **Source Attribution**: Complete source list with relevance scores appended to answers
- **Answer Verification**: Validates answer alignment with sources (GOOD/ACCEPTABLE/MISALIGNED)
- **Streaming Responses**: Real-time streaming output powered by Ollama
- **Rich UI**: Beautiful terminal interface with live-updating progress displays
- **LangGraph Workflow**: Sophisticated agent orchestration with conditional branching

## Architecture

The system uses 6 specialized agents connected via LangGraph:

1. **Router Agent**: Decides whether to use web search or answer directly
2. **Query Generator Agent**: Converts user questions into 1-3 optimized search queries
3. **Search Executor Agent**: Executes searches via SearXNG and fetches page content in parallel
4. **Content Evaluator Agent**: Scores each result's relevance to the user's query (0.0-1.0)
5. **Answer Compiler Agent**: Synthesizes search results into a comprehensive answer
6. **Verifier Agent**: Validates answer alignment with cited sources (web search only)

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai/) running locally with an LLM model
- [SearXNG](https://github.com/searxng/searxng) instance for web search

## Setup

This project uses [Poetry](https://python-poetry.org/) for dependency management.

### Install Poetry

```bash
curl -sSL https://install.python-poetry.org | python3 -
```

### Install Dependencies

```bash
poetry install
```

### Install Development Dependencies

```bash
poetry install --with dev
```

### Activate Virtual Environment

```bash
poetry shell
```

## Configuration

Edit `src/config.py` to configure:

- **Ollama**: Base URL and model (default: `francesco-desktop.local:11434`)
- **SearXNG**: Base URL (default: `francesco-desktop.local:8888`)
- **Token limits**: Maximum context size for search results (default: 8000 tokens)
- **Fetch parallelism**: Number of parallel fetch+score operations (default: 5)
  - Controls how many URLs are fetched and scored concurrently
  - Higher values = faster but more resource-intensive
- **Max results to use**: Number of top-scored results to keep (default: 10)
  - After scoring all fetched results, only the top N by relevance are used
- **Relevance threshold**: Minimum score to include a result (default: 0.3)
  - Results scoring below this threshold are excluded from the context
  - Range: 0.0 (include everything) to 1.0 (only perfect matches)
  - Recommended: 0.2-0.4 for balanced quality filtering
- **Agent prompts**: Customize agent behavior

## Usage

### Interactive Mode

```bash
poetry run python main.py -i
```

### Single Query

```bash
poetry run python main.py "What are the latest developments in AI?"
```

### Specify Model

```bash
poetry run python main.py -m llama3.2:latest "Your question here"
```

### Run Examples

```bash
poetry run python example.py
```

## How It Works

```
User Query
    ↓
[Router Agent] → Decides: SEARCH or DIRECT
    ↓                              ↓
    ↓ (SEARCH)                     ↓ (DIRECT)
    ↓                              ↓
[Query Generator]          [Answer Compiler]
    ↓                              ↓
[Search Executor]                  ↓
    ├─ Parallel URL fetching       ↓
    ├─ Content extraction          ↓
    └─ [Content Evaluator]         ↓
         ├─ Score relevance        ↓
         └─ Rank results           ↓
              ↓                    ↓
[Answer Compiler] ←────────────────┘
    ↓
[Verifier Agent] (SEARCH path only)
    ├─ Check answer alignment
    ├─ Validate citations
    └─ Categorize: GOOD/ACCEPTABLE/MISALIGNED
    ↓
Final Answer (with citations, scores & verification)
```

### Search Pipeline Details

When web search is triggered:

1. **Query Generation**: Creates 1-3 optimized search queries
2. **Parallel Search**: Executes all queries against SearXNG simultaneously
3. **Parallel Fetch+Score Pipeline**:
   - All search results are fetched and scored concurrently (configurable parallelism, default: 5 workers)
   - Each URL is fetched and immediately scored for relevance in a single pipeline
   - Content evaluation scores each result (0.0 = irrelevant, 0.5 = somewhat relevant, 1.0 = directly answers)
4. **Quality Filtering**: Results below threshold (default 0.3) are automatically excluded
5. **Intelligent Ranking**: All scored results are sorted by relevance score (highest first)
6. **Top-N Selection**: Only the top N results by score are kept (default: 10)
7. **Token Optimization**: Token budget allocated to highest-ranked sources
8. **Answer Compilation**: Synthesizes final answer with inline citations
9. **Answer Verification**: Validates alignment between answer and sources (GOOD/ACCEPTABLE/MISALIGNED)

**Key Optimization**: The fetch+score pipeline processes all search results in parallel, then selects the most relevant ones by score rather than simply using the first N results. This ensures the highest quality content is used for answer generation.

## Citations & Relevance Scores

When the system uses web search, answers include:

1. **Inline citations**: Facts and claims are cited using `[N]` format
   - Example: "Python 3.12 was released in October 2023 [1]."
   - Multiple sources: "The stock price increased [2, 3]."

2. **Source list with relevance scores**: Complete list of sources appended at the end

   ```
   ---
   Sources:
   [1] Python 3.12 Release Notes (relevance: 0.95)
       https://docs.python.org/3.12/whatsnew/3.12.html
   [2] Stock Market Analysis (relevance: 0.72)
       https://example.com/article
   ```

The LLM is instructed to cite sources inline as it generates the answer, ensuring transparency and traceability. Relevance scores show how well each source addresses the user's query, with higher scores indicating more directly relevant content.

**Quality Control**: Only sources scoring above the relevance threshold (default: 0.3) are included in the context. Low-quality or irrelevant results are automatically filtered out to improve answer quality and reduce noise.

## Answer Verification

For answers generated from web search results, the Verifier Agent automatically validates the alignment between the answer and the cited sources. The verification result is displayed after the answer with color-coded categories:

- **🟢 GOOD** (Green): Answer is completely aligned with sources. All facts are grounded, citations are correct, and no hallucinated information is present.
- **🟡 ACCEPTABLE** (Yellow): Answer is partially grounded but contains minor discrepancies such as:
  - Different numbers, dates, or names that don't match sources exactly
  - Slight rephrasing that changes meaning
  - Generalizations not fully supported by sources
  - Missing citations for some claims
- **🔴 MISALIGNED** (Red): Answer is not properly grounded in sources. Major issues include:
  - Fabricated facts, statistics, or quotes
  - Completely incorrect citations
  - Information contradicting the sources
  - Significant hallucinations

The verifier provides reasoning for its assessment, helping you understand the reliability of the generated answer.

**Note**: Verification is only performed for web search-based answers. Direct answers (without web search) are not verified.

## Example Queries

**Queries that trigger web search:**

- "What is the current price of Bitcoin?"
- "Latest news about SpaceX launches"
- "Python 3.12 new features"

**Queries answered directly:**

- "Explain how quicksort works"
- "What is the difference between TCP and UDP?"
- "Write a Python function to reverse a string"
