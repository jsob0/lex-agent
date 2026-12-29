import argparse
from pathlib import Path

RAW_DIR = Path("data/raw")
PARSED_DIR = Path("data/parsed")


def main() -> None:
    from lex_agent.eval.multi import SYSTEMS
    from lex_agent.rag.search import DEFAULT_MODE, MODES

    parser = argparse.ArgumentParser(prog="lex-agent")
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch", help="fetch the acts from the ELI API into data/raw/")
    fetch.add_argument("--out", type=Path, default=RAW_DIR)
    sub.add_parser("extract", help="re-extract text from the stored PDFs in data/raw/")
    sub.add_parser("parse", help="parse data/raw/ into provision trees in data/parsed/")
    sub.add_parser("load", help="apply DB migrations and load data/parsed/ into Postgres")
    sub.add_parser("smoke", help="smoke-test local Ollama models on data/raw/")
    chunk = sub.add_parser("chunk", help="report chunk sizes per strategy for data/parsed/")
    chunk.add_argument("--max-chars", type=int, default=1500)
    sub.add_parser("index", help="embed the chunks of data/parsed/ into the chunks table")
    search = sub.add_parser("search", help="show the top chunks for a question")
    search.add_argument("question")
    search.add_argument("-k", type=int, default=5)
    ask = sub.add_parser("ask", help="answer a question with cited provisions")
    ask.add_argument("question")
    ask.add_argument("-k", type=int, default=5)
    ev = sub.add_parser("eval", help="retrieval eval on eval/dataset.jsonl (dev split)")
    ev.add_argument("--name", help="report name in eval/results/ (default: the search mode)")
    ev.add_argument("--test", action="store_true", help="also evaluate the test split")
    ev.add_argument(
        "--set",
        choices=("everyday", "legal"),
        default="everyday",
        help="questions as laypeople ask them, or the same in legal terms",
    )
    ea = sub.add_parser("eval-answers", help="answer eval: citations of the chat model")
    ea.add_argument("--name", help="report name in eval/results/ (default: the search mode)")
    ea.add_argument("--test", action="store_true")
    ea.add_argument("--limit", type=int, help="only the first N questions (quick check)")
    eg = sub.add_parser("eval-guard", help="scope guard eval: refusals in and out of scope")
    eg.add_argument("--name", default="score-check", help="report name in eval/results/")
    eg.add_argument("--test", action="store_true")
    em = sub.add_parser("eval-multi", help="multi-provision questions: plain RAG vs the agent")
    em.add_argument("--name", default="agent", help="report name in eval/results/")
    em.add_argument("--test", action="store_true")
    em.add_argument("--systems", nargs="+", choices=SYSTEMS, default=list(SYSTEMS))
    agent = sub.add_parser("agent", help="answer with the agent (gathers several provisions)")
    agent.add_argument("question")
    sub.add_parser("mcp", help="serve search and article texts to MCP clients over stdio")
    for p in (search, ask, ev, ea):
        p.add_argument(
            "--search",
            choices=MODES,
            default=DEFAULT_MODE,
            help="rank by chunk text, generated questions, both in turns or fused (%(default)s)",
        )
    args = parser.parse_args()

    if args.command == "eval":
        from lex_agent.eval.cli import eval_retrieval

        name = args.name or (args.search if args.set == "everyday" else f"{args.set}-{args.search}")
        eval_retrieval(PARSED_DIR, name, args.test, args.search, args.set)

    if args.command == "eval-guard":
        from lex_agent.eval.cli import eval_guard

        eval_guard(PARSED_DIR, args.name, args.test)

    if args.command == "eval-multi":
        from lex_agent.eval.cli import eval_multi

        eval_multi(PARSED_DIR, args.name, args.test, args.systems)

    if args.command == "mcp":
        from lex_agent.mcp import serve

        serve()

    if args.command == "agent":
        from lex_agent.rag.cli import ask_agent

        ask_agent(args.question)

    if args.command == "eval-answers":
        from lex_agent.eval.cli import eval_answers

        eval_answers(PARSED_DIR, args.name or args.search, args.test, args.limit, args.search)

    if args.command == "index":
        from lex_agent.rag.cli import index

        index(PARSED_DIR)

    if args.command in ("search", "ask"):
        from lex_agent.rag.cli import ask_question, search_question

        run = search_question if args.command == "search" else ask_question
        run(args.question, args.k, args.search)

    if args.command == "chunk":
        from lex_agent.acts import ACTS
        from lex_agent.chunk import STRATEGIES, chunk_act
        from lex_agent.chunk.report import summarize
        from lex_agent.parse import read_jsonl

        results = {}
        for act in ACTS:
            provisions = read_jsonl(PARSED_DIR / f"{act.slug}.jsonl")
            for strategy in STRATEGIES:
                results[act.slug, strategy] = chunk_act(provisions, strategy, args.max_chars)
        print(summarize(results, args.max_chars))

    if args.command == "smoke":
        from lex_agent.smoke import main as smoke_main

        smoke_main(RAW_DIR)

    if args.command == "extract":
        from lex_agent.acts import ACTS
        from lex_agent.ingest.fetch import extract_act

        for act in ACTS:
            meta = extract_act(act, RAW_DIR)
            print(f"{act.slug:4} {meta['lines']:6} lines")

    if args.command == "parse":
        from lex_agent.parse import parse_corpus, write_jsonl
        from lex_agent.parse.report import summarize

        corpus = parse_corpus(RAW_DIR)
        for slug, provisions in corpus.provisions.items():
            write_jsonl(provisions, PARSED_DIR / f"{slug}.jsonl")
        print(summarize(corpus))

    if args.command == "load":
        from lex_agent.acts import ACTS
        from lex_agent.db import connect, migrate
        from lex_agent.db.provisions import load_provisions
        from lex_agent.parse import read_jsonl

        with connect() as conn:
            for name in migrate(conn):
                print(f"applied {name}")
            for act in ACTS:
                count = load_provisions(
                    conn, act.slug, read_jsonl(PARSED_DIR / f"{act.slug}.jsonl")
                )
                print(f"{act.slug:4} {count:6} provisions")

    if args.command == "fetch":
        from lex_agent.ingest.fetch import fetch_all

        for meta in fetch_all(args.out):
            print(
                f"{meta['slug']:4} {meta['eli']:12} {meta['pages']:4} pages "
                f"{meta['lines']:6} lines  {meta['title']}"
            )
