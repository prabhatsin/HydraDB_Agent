"""
Interactive chat with the HydraDB AI Engineering Assistant.

    python cli.py

Try:
  - Who worked on the payment service last month?
  - Why was issue #421 created?
  - Which customers were affected by the last deployment?
  - Find previous discussions about database scaling.
  - Summarize everything we know about payment-service.
"""
from agent.gemini_agent import HydraAgent

SAMPLE_QUESTIONS = [
    "Who worked on the payment service last month?",
    "Why was issue #421 created?",
    "Which customers were affected by the last deployment?",
    "Find previous discussions about database scaling.",
    "Summarize everything we know about payment-service.",
]


def main():
    print("=" * 60)
    print("HydraDB AI Engineering Assistant")
    print("Persistent memory + retrieval + reasoning, agent-driven.")
    print("=" * 60)
    print("Sample questions:")
    for q in SAMPLE_QUESTIONS:
        print(f"  - {q}")
    print("\nType 'exit' to quit.\n")


    # HydraAgent instance (from agent/gemini_agent.py), created once when cli.py starts.
    agent = HydraAgent(verbose=True)

    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nbye.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit"):
            print("bye.")
            break
        # This is the one line that actually does the real work
        # calling 'ask' method  here , 
        answer = agent.ask(user_input)
        print(f"\nagent> {answer}\n")


if __name__ == "__main__":
    main()
