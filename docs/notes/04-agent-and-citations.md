# Questions that need several provisions, and which source gets cited

Date: 2026-12-29

"I was dismissed unlawfully: how much compensation, and by when do I sue?" needs three provisions. One search for the whole question rarely finds them all, and a 4.5B model given many provisions stops using them well. Splitting the question and answering each part separately helps with both.

Measured on `eval/multi.jsonl`: 19 questions (13 dev, 6 test) where **every** expected provision is required. "Wrong figures" are numbers in an answer whose cited source does not contain them, although another source does.

## More context is not better

Same guard and answer prompt (v3), dev:

| System | All provisions found | All provisions cited | Wrong figures |
| --- | --- | --- | --- |
| RAG, top 5 | 6 / 13 | 2 / 13 | 6 / 21 |
| RAG, top 10 | 9 / 13 | 2 / 13 | 12 / 24 |
| Split + tool loop, one answer from ~9 sources | 11 / 13 | 3 / 13 | 8 / 26 |
| Split, one answer per part from 4 sources | 9 / 13 | **7 / 13** | 10 / 28 |

- The tool loop (search again, fetch an article, follow a reference) found the most and still answered badly: Bielik cannot use nine sources at once.
- Asking a small model whether anything is missing does not work. Bielik always wanted more; qwen3.5:4b said "nothing" with none of three provisions found.
- So the agent (`src/lex_agent/agent/`) has no loop: split, search and answer each part, merge the answers with renumbered sources.

## Source first, then the sentence

The reply is JSON: sentences with source numbers. With the numbers after the sentence, the model often just counted: 1, 2, 3, 4. Prompt v4 puts them before the sentence, so the model picks a provision and then says what is in it.

- Per-part answers: wrong figures 10/28 → 3/22 and 2/21 (two runs) on dev, 4/15 → 1/14 on test. The number of provisions cited did not change.
- **The worked example leaks into the answers.** Its reply first cited [2] and [2]; the share of [2] among all citations jumped, and six ordinary questions lost their right source [1]. An example that cites [3] and [1] repaired part of it. [2] is still overused.
- On ordinary questions v4 changes nothing measurable: 59 and 61 of 69 in two runs, 60 with v3.

## Final numbers (prompt v4)

| Split | System | All provisions cited | Share cited | Wrong figures | Seconds |
| --- | --- | --- | --- | --- | --- |
| dev (13) | RAG, top 5 | 4 | 0.56 | 4 / 18 | 21 |
| dev (13) | agent | **7** | **0.81** | 2 / 21 | 36 |
| test (6) | RAG, top 5 | 1 | 0.42 | 0 / 7 | 23 |
| test (6) | agent | 2 | 0.67 | 1 / 14 | 39 |

Ordinary questions, plain RAG with v4: the right provision is cited in 0.88 of dev (69) and 0.73 of test (33) answers; 0.92 and 0.86 where it was retrieved. All 36 out-of-scope questions are refused.

## Limits

- Even the agent cites every needed provision in about half of the questions.
- Small sets and single runs: the same prompt differs by 2 of 69 questions between runs, so gaps of that size mean nothing. The six test questions only show the same direction.
- Per-part answers cite more sources in total, which flatters the cited share.
- "Wrong figures" sees numbers only, and passes a wrong source that happens to contain the number.
- A part can lose its context: "when will I get my money back" (about returned shoes) was answered from insurance law. The scope guard checks the whole question, not the parts.
- Citation checks validate `[n]` markers, not article numbers written in the text: 2 of 102 ordinary answers name an article that is in none of their sources.
