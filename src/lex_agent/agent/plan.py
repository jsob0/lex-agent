"""Split a question into self-contained search questions, one per thing the user asks about.

One embedding of "ile odszkodowania i do kiedy do sądu" lands between two provisions; a search
per part finds each of them. Splitting is also something a small model does reliably, unlike
judging whether the provisions found so far are complete.
"""

import json

from lex_agent.rag.answer import ChatModel

MAX_PARTS = 4
PLAN_TOKENS = 250

SYSTEM_PROMPT = """\
Rozbijasz pytanie użytkownika o polskie prawo na osobne pytania do wyszukiwarki przepisów.
- Każda rzecz, o którą pyta użytkownik, to jedno pytanie (od 1 do 4). Jeśli pyta tylko o jedno, \
zwróć jedno pytanie.
- Każde pytanie musi być zrozumiałe samo, więc powtórz w nim, czego dotyczy sprawa.
- Pisz prostym, codziennym językiem, krótko. Nie odpowiadaj i nie dodawaj rzeczy, o które \
użytkownik nie pyta."""

# Topics that no eval question covers.
_EXAMPLES = [
    (
        "kupiłem działkę z garażem, czy garaż jest mój i kto płaci za notariusza",
        [
            "czy garaż stojący na kupionej działce należy do nowego właściciela działki",
            "kto płaci za notariusza przy kupnie działki",
        ],
    ),
    ("co to jest służebność", ["co to jest służebność"]),
]

SCHEMA = {
    "type": "object",
    "properties": {
        "pytania": {
            "type": "array",
            "minItems": 1,
            "maxItems": MAX_PARTS,
            "items": {"type": "string", "maxLength": 140},
        }
    },
    "required": ["pytania"],
}


def plan(question: str, llm: ChatModel, model: str, num_ctx: int) -> tuple[list[str], float]:
    """(search questions, seconds); the question itself when the reply is unusable."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for user, parts in _EXAMPLES:
        reply = json.dumps({"pytania": parts}, ensure_ascii=False)
        messages += [{"role": "user", "content": user}, {"role": "assistant", "content": reply}]
    messages.append({"role": "user", "content": question})
    result = llm.chat(model, messages, max_tokens=PLAN_TOKENS, schema=SCHEMA, num_ctx=num_ctx)
    try:
        parts = [p.strip() for p in json.loads(result.content)["pytania"] if p.strip()]
    except (json.JSONDecodeError, KeyError, TypeError):
        parts = []
    return parts or [question], result.seconds
