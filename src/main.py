import logging
import os
import sys

from src.assistant import MusicAssistant


def setup_logging() -> None:
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        filename="logs/vibefinder.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def show(result: dict) -> None:
    print(result["answer"] if result["ok"] else f"Error: {result['error']}")
    print()


def main() -> None:
    setup_logging()
    assistant = MusicAssistant()
    if len(sys.argv) > 1:
        show(assistant.ask(" ".join(sys.argv[1:])))
        return
    print("VibeFinder 2.0 - describe what you want to hear (type 'quit' to exit)")
    while True:
        query = input("> ")
        if query.strip().lower() in {"quit", "exit"}:
            break
        show(assistant.ask(query))


if __name__ == "__main__":
    main()
