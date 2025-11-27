#!/usr/bin/env python3
"""Test script for the new UI components."""

import time

from src.ui import LiveSearchDisplay, QueryTimer, ui


def test_live_search_display():
    """Test the LiveSearchDisplay with mock data."""
    print("\n=== Testing LiveSearchDisplay ===\n")

    # Create test queries
    queries = [
        "quantum computing breakthroughs 2024",
        "latest AI developments",
        "climate change solutions",
    ]

    # Create display
    display = LiveSearchDisplay(queries)

    with display.live_display():
        # Simulate adding results for each query
        urls = [
            ("quantum computing breakthroughs 2024", "https://example.com/quantum1"),
            ("quantum computing breakthroughs 2024", "https://example.com/quantum2"),
            ("latest AI developments", "https://example.com/ai1"),
            ("climate change solutions", "https://example.com/climate1"),
            ("latest AI developments", "https://example.com/ai2"),
        ]

        for query, url in urls:
            display.add_result(query, url)
            time.sleep(0.3)  # Brief pause to see the update

        # Simulate fetching content
        time.sleep(0.5)

        for query, url in urls:
            # Simulate successful fetch
            display.update_fetch_complete(url, success=True, tokens=1500)
            time.sleep(0.3)

        # Simulate evaluation
        time.sleep(0.5)

        scores = [0.85, 0.72, 0.91, 0.45, 0.32]
        for (query, url), score in zip(urls, scores):
            excluded = score < 0.4
            display.update_evaluation_complete(
                url, score, reasoning="Test evaluation", excluded=excluded
            )
            time.sleep(0.3)

        # Let the final state display for a moment
        time.sleep(1)

    print("\n✓ LiveSearchDisplay test completed!")


def test_input_prompt():
    """Test the new input prompt with history."""
    print("\n=== Testing Input Prompt ===\n")
    print("Type a few test queries (or 'skip' to skip this test):")

    from prompt_toolkit.history import InMemoryHistory

    history = InMemoryHistory()

    for i in range(3):
        try:
            user_input = ui.get_input(f"Test Query {i+1}: ", history=history).strip()
            if user_input.lower() == "skip":
                print("Skipping input test...")
                break
            print(f"  Got: {user_input}")
        except (KeyboardInterrupt, EOFError):
            print("\nInput test interrupted")
            break

    print("\n✓ Input prompt test completed!")
    print("  Try using arrow keys (←→) to move cursor")
    print("  Try using up/down arrows to navigate history")


def test_query_timer():
    """Test the QueryTimer component."""
    print("\n=== Testing QueryTimer ===\n")

    timer = QueryTimer()
    timer.start()

    print("Starting a 5-second simulated query...\n")

    # Simulate a query that takes 5 seconds
    for i in range(5):
        time.sleep(1)

    # Manually stop the timer (this will print the final time)
    timer.stop()

    print("\n✓ QueryTimer test completed!")


def test_message_box():
    """Test the MessageBox component."""
    print("\n=== Testing Inline Messages ===\n")

    print("Testing different message types (should appear inline and subtle):\n")

    # Add different types of messages
    ui.add_info("This is an informational message")
    ui.add_warning("This is a warning message")
    ui.add_error("This is an error message")
    ui.add_info("Another info message")
    ui.add_warning("Unclear routing decision, defaulting to SEARCH")

    print("\n✓ Inline messages test completed!")
    print("  Messages should appear above in dim colors with icons, slightly indented")


if __name__ == "__main__":
    # Test the message box
    test_message_box()

    print("\n" + "=" * 50)

    # Test the query timer
    test_query_timer()

    print("\n" + "=" * 50)

    # Test the live search display
    test_live_search_display()

    # Test the input prompt (optional, interactive)
    print("\n" + "=" * 50)
    try:
        response = input("\nTest interactive input prompt? (y/n): ").strip().lower()
        if response == "y":
            test_input_prompt()
    except EOFError:
        print("\nSkipping interactive input test (non-interactive environment)")

    print("\n=== All UI tests completed! ===\n")
