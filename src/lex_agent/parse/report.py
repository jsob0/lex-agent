"""Summary statistics of a parsed corpus, printed by `lex-agent parse`."""

from collections import Counter

from lex_agent.parse import CorpusParse


def summarize(corpus: CorpusParse) -> str:
    lines = ["| Act | Provisions | Articles | §/ust. | Points | Letters | Repealed/omitted |"]
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for slug, items in corpus.provisions.items():
        kinds = Counter(p.kind for p in items)
        inactive = sum(p.status != "in_force" for p in items)
        lines.append(
            f"| {slug} | {len(items)} | {kinds['article']} | "
            f"{kinds['paragraph'] + kinds['section']} | {kinds['point']} | {kinds['letter']} | "
            f"{inactive} |"
        )
    lines += [
        "",
        "| Act | References | External | In corpus | Resolved |",
        "| --- | --- | --- | --- | --- |",
    ]
    unresolved = []
    for slug, items in corpus.provisions.items():
        refs = [(p, r) for p in items for r in p.refs]
        internal = [(p, r) for p, r in refs if r.scope != "external"]
        resolved = sum(r.resolved for _, r in internal)
        share = f"{resolved / len(internal):.1%}" if internal else "–"
        lines.append(
            f"| {slug} | {len(refs)} | {len(refs) - len(internal)} | {len(internal)} | "
            f"{resolved} ({share}) |"
        )
        unresolved += [
            f"- {p.citation}: `{r.raw}` -> `{r.target}`" for p, r in internal if not r.resolved
        ]
    if unresolved:
        lines += ["", "Unresolved references:", *unresolved]
    for slug, warnings in corpus.warnings.items():
        lines += [f"- {slug}: {w}" for w in warnings]
    return "\n".join(lines)
