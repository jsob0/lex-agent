"""Size summary of chunking strategies, printed by `lex-agent chunk`."""

from statistics import median

from lex_agent.chunk import Chunk


def summarize(results: dict[tuple[str, str], list[Chunk]], max_chars: int) -> str:
    """Table per (act, strategy): chunk count, median/max length, chunks over `max_chars`.

    Lengths are of the embedded text (header + body); the split threshold applies to the
    body, so the header adds to it.
    """
    rows = [
        f"{'act':4} {'strategy':8} {'chunks':>6} {'median':>6} {'max':>6} "
        f"{'>' + str(max_chars):>6}  longest"
    ]
    for (act, strategy), chunks in results.items():
        lengths = [len(c.text) for c in chunks]
        longest = max(chunks, key=lambda c: len(c.text))
        over = sum(len(c.body) > max_chars for c in chunks)
        rows.append(
            f"{act:4} {strategy:8} {len(chunks):6} {median(lengths):6.0f} {max(lengths):6} "
            f"{over:6}  {longest.label}"
        )
    return "\n".join(rows)
