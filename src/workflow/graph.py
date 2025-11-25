"""LangGraph workflow for the agentic search system."""

from typing import Iterator, Literal, TypedDict

from langgraph.graph import END, StateGraph

from src.agents.answer_compiler import AnswerCompilerAgent
from src.agents.content_evaluator import ContentEvaluatorAgent
from src.agents.query_generator import QueryGeneratorAgent
from src.agents.router import RouterAgent
from src.agents.search_executor import SearchExecutorAgent
from src.agents.verifier import VerifierAgent
from src.ui import LiveSearchDisplay, ui


class SearchState(TypedDict):
    """State for the search workflow."""

    user_query: str  # Original user query
    routing_decision: str  # "SEARCH" or "DIRECT"
    search_queries: list[str]  # Generated search queries
    search_results: list  # List of SearchResult objects
    final_answer: str  # Final compiled answer
    verification_result: dict  # Verification result: {"category": str, "reasoning": str}


class SearchWorkflow:
    """LangGraph workflow orchestrating the search agents."""

    def __init__(self, model_name: str = None):
        """Initialize the search workflow."""
        self.router = RouterAgent(model_name=model_name)
        self.query_generator = QueryGeneratorAgent(model_name=model_name)
        self.evaluator = ContentEvaluatorAgent(model_name=model_name)
        self.search_executor = SearchExecutorAgent(evaluator_agent=self.evaluator)
        self.answer_compiler = AnswerCompilerAgent(model_name=model_name)
        self.verifier = VerifierAgent(model_name=model_name)

        self.graph = self._build_graph()

    def _route_query(self, state: SearchState) -> SearchState:
        """Node: Route the query to search or direct answer."""
        print(f"\n[Router] Processing query: {state['user_query']}")
        decision = self.router.route(state["user_query"])
        print(f"[Router] Decision: {decision}")

        state["routing_decision"] = decision
        return state

    def _generate_queries(self, state: SearchState) -> SearchState:
        """Node: Generate search queries from user query."""
        print("\n[Query Generator] Generating search queries...")
        queries = self.query_generator.generate_queries(state["user_query"])
        print(f"[Query Generator] Generated {len(queries)} queries: {queries}")

        state["search_queries"] = queries
        return state

    def _execute_searches(self, state: SearchState) -> SearchState:
        """Node: Execute searches and fetch results."""
        print("\n[Search Executor] Executing searches...")
        results, excluded_count = self.search_executor.execute_searches(
            state["search_queries"], user_query=state["user_query"]
        )
        if excluded_count > 0:
            print(f"[Search Executor] Fetched {len(results)} results ({excluded_count} excluded)")
        else:
            print(f"[Search Executor] Fetched {len(results)} results with content")

        state["search_results"] = results
        return state

    def _compile_answer_with_search(self, state: SearchState) -> SearchState:
        """Node: Compile answer using search results."""
        print("\n[Answer Compiler] Compiling answer from search results...")
        answer = "".join(
            self.answer_compiler.compile_answer_stream(
                state["user_query"], state["search_results"]
            )
        )

        state["final_answer"] = answer
        return state

    def _answer_directly(self, state: SearchState) -> SearchState:
        """Node: Answer directly without search."""
        print("\n[Answer Compiler] Answering directly without search...")
        answer = "".join(self.answer_compiler.answer_directly_stream(state["user_query"]))

        state["final_answer"] = answer
        return state

    def _verify_answer(self, state: SearchState) -> SearchState:
        """Node: Verify answer alignment with sources."""
        print("\n[Verifier] Verifying answer alignment with sources...")
        category, reasoning = self.verifier.verify_answer(
            state["user_query"], state["final_answer"], state["search_results"]
        )
        print(f"[Verifier] Assessment: {category}")

        state["verification_result"] = {"category": category, "reasoning": reasoning}
        return state

    def _should_search(self, state: SearchState) -> Literal["search", "direct"]:
        """Conditional edge: Determine whether to search or answer directly."""
        if state["routing_decision"] == "SEARCH":
            return "search"
        else:
            return "direct"

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(SearchState)

        # Add nodes
        workflow.add_node("route", self._route_query)
        workflow.add_node("generate_queries", self._generate_queries)
        workflow.add_node("execute_searches", self._execute_searches)
        workflow.add_node("compile_answer", self._compile_answer_with_search)
        workflow.add_node("verify_answer", self._verify_answer)
        workflow.add_node("direct_answer", self._answer_directly)

        # Define the flow
        workflow.set_entry_point("route")

        # Conditional routing after the router
        workflow.add_conditional_edges(
            "route",
            self._should_search,
            {
                "search": "generate_queries",
                "direct": "direct_answer",
            },
        )

        # Search path: route -> generate -> execute -> compile -> verify -> END
        workflow.add_edge("generate_queries", "execute_searches")
        workflow.add_edge("execute_searches", "compile_answer")
        workflow.add_edge("compile_answer", "verify_answer")
        workflow.add_edge("verify_answer", END)

        # Direct path: route -> direct -> END
        workflow.add_edge("direct_answer", END)

        return workflow.compile()

    def run(self, user_query: str) -> Iterator[str]:
        """
        Run the workflow and stream the final answer generation.

        This method executes all workflow steps (routing, query generation,
        search execution) and then streams the final answer as it's being generated.

        Args:
            user_query: The user's question

        Yields:
            Chunks of the final answer as they are generated
        """
        # Execute routing
        with ui.status("🤔 Analyzing query..."):
            decision = self.router.route(user_query)
        ui.print_router_decision(decision)
        ui.console.print()

        if decision == "SEARCH":
            # Generate queries
            with ui.status("🔍 Generating search queries..."):
                queries = self.query_generator.generate_queries(user_query)
            ui.print_search_queries(queries)
            ui.console.print()

            # Execute searches with live display
            live_display = LiveSearchDisplay()
            with live_display.live_display():
                results, excluded_count = self.search_executor.execute_searches(
                    queries, user_query=user_query, live_display=live_display
                )

            # Print summary after live display ends
            ui.console.print()
            ui.print_search_results_summary(len(results), excluded=excluded_count)
            ui.console.print()

            # Stream the answer compilation
            ui.print_info("✨ Compiling answer from search results...")
            answer = ""
            for chunk in self.answer_compiler.compile_answer_stream(user_query, results):
                answer += chunk
                yield chunk

            # Verify the answer
            ui.console.print()
            with ui.status("🔍 Verifying answer alignment..."):
                category, reasoning = self.verifier.verify_answer(user_query, answer, results)

            # Display verification result
            ui.print_verification_result(category, reasoning)
        else:
            # Stream direct answer
            ui.print_info("💡 Answering directly without search...")
            for chunk in self.answer_compiler.answer_directly_stream(user_query):
                yield chunk
