import argparse
from pathlib import Path

RAW_DIR = Path("data/raw")


def main() -> None:
    parser = argparse.ArgumentParser(prog="lex-agent")
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch", help="fetch the acts from the ELI API into data/raw/")
    fetch.add_argument("--out", type=Path, default=RAW_DIR)
    sub.add_parser("smoke", help="smoke-test local Ollama models on data/raw/")
    args = parser.parse_args()

    if args.command == "smoke":
        from lex_agent.smoke import main as smoke_main

        smoke_main(RAW_DIR)

    if args.command == "fetch":
        from lex_agent.ingest.fetch import fetch_all

        for meta in fetch_all(args.out):
            print(
                f"{meta['slug']:4} {meta['eli']:12} {meta['pages']:4} pages "
                f"{meta['lines']:6} lines  {meta['title']}"
            )
