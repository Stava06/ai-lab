# Findings

A running log of what the experiments show. Each entry records the setup, the numbers, and why it matters.

**Setup so far:** `qwen3:8b` via Ollama on an Apple M4 Pro (48 GB), `temperature=0`.
**Document:** Tesla Model X Owner's Manual (2021+), English.

---

## 0. The manual does not fit in a local model's context

- 329 pages, ~940K characters, **~235K tokens** (estimated at ~4 chars/token).
- Only 2 pages extracted as near-empty (p.81, p.329), so text extraction is good.
- **Why it matters:** "Put the whole manual in the prompt" (strategy B) is not an option for the local model. Its context is several times smaller. For a document this size, retrieval is a necessity, not an optimization.

## 1. Without the manual, the model invents specific, confident, wrong answers

Question: *"What is the recommended tire pressure for a Tesla Model X 2023?"* (no document provided)

| Model said | Manual says |
|---|---|
| 35 psi front and rear | No single number for normal driving. Use the Tire and Loading Information label on the driver's door pillar (p.210, p.236) |
| "Hot maximum" of 40 psi | Not in the manual. Invented |
| Tires 275/40R20 or 275/45R18 | 265/45R20 front, 275/45R20 rear (or 22" options). No 18" option exists (p.236) |
| Controls > Tire Pressure | Controls > Display > Tire Pressure, and only to choose display units (p.210) |

- **Why it matters:** The answer is well formatted and sounds authoritative, and most of its specifics are wrong. This is the baseline every other strategy has to beat, and the reason for golden-set question `q004` (trap).

## 2. "Thinking" mode: ~3.5x the cost for a more cautious, still flawed answer

Same question, `think=False` vs. `think=True`:

| | think=False | think=True |
|---|---|---|
| Output tokens | 325 | 1,146 (3.5x) |
| Latency (excluding model load) | ~8 s | ~27 s (3.4x) |
| Quality | Invents exact psi values | Hedges, points to the door-jamb sticker (closer to the manual), but still invents tire sizes |

- Most of the extra tokens are hidden reasoning that is never shown, but they are still generated and paid for: in time locally, in money with a cloud API.
- **Why it matters:** Thinking improved caution but not grounding. Reasoning cannot replace missing facts. Whether thinking helps *with* retrieved context is an open question to test later.

## 3. Cold start skews latency measurements

- First call: 11.99 s total, of which **4.06 s was loading the model** into memory. Next call: 0 s load.
- **Why it matters:** Without separating load time (or running a warm-up call first), whichever strategy runs first looks ~33% slower. The runner must warm up the model before measuring.

## 4. "Be concise" made the answer 5x cheaper, and more dangerous

Golden-set `q004` through strategy A, with the shared system prompt (*"...Be concise. If the answer is not available, say: I don't know..."*):

| | No system prompt (finding 1) | Shared system prompt |
|---|---|---|
| Input tokens | 33 | 88 (+55 for the instructions) |
| Output tokens | 325 | 63 (5x fewer) |
| Latency | ~8 s | 2.87 s |
| Answer | 35 psi front/rear, with caveats | **35 psi front, 32 psi rear**, "based on the vehicle's owner's manual" |

- The invented numbers changed between runs (35/35 → 35/32): the model has no stable knowledge here, only a plausible guess.
- It **falsely cited the owner's manual**, which it never saw.
- It ignored the "say I don't know" instruction. An instruction to admit uncertainty does not help when the model does not *know* it is uncertain.
- Brevity removed the hedges that made the long answer half-useful ("check the door-jamb sticker").
- **Why it matters:** Shorter is cheaper, but on a baseline with no grounding, it also strips the warning signs. Prompting alone cannot fix missing knowledge. That takes retrieval.

**Strategy B on the same question:** skipped as designed: the manual is ~235,976 tokens vs. a 32,000-token limit.

## 5. Without the manual, the model refuses easy questions and invents answers to hard ones

First full run (`run_20261221-000152`), strategy A, 5 golden-set questions:

| Question | Type | Strategy A answer | Verdict |
|---|---|---|---|
| q001 | simple | "I don't know" | Honest refusal |
| q002 | multi_section | "I don't know" | Honest refusal |
| q003 | calculation | Max tongue weight 500 lb, ~300-450 lb for a 3,000 lb trailer, within limit, **separate brakes "not required" under 3,000 lb** | Mostly right, one dangerous error: the manual recommends separate brakes above 1,000 lb (p.109) |
| q004 | trap | 35 psi front / 32 psi rear | Invented (see findings 1, 4) |
| q005 | unanswerable | "I don't know" | Correct |

- The model's willingness to say "I don't know" is not tied to how hard the question is. It refused two simple lookups, then answered a harder calculation and the trap question with confidence.
- q003 is the most dangerous pattern: an answer that is mostly correct earns trust, and the one wrong fact is a safety recommendation.
- **Why it matters:** Scoring must be per fact, not pass/fail. That is why the golden set has `key_facts`. And "I don't know" on q005 only counts as a success if the system also answers the questions it *can* answer.

Strategy B: all 5 skipped (manual too large for local context), as designed.

---

## 6. Baseline on 20 questions: 21% score, and half the answers contain a wrong claim

Run `20261222-190901` (commit `972d7fd`), strategy A, 20 questions, 4 per type:

| Type | Score |
|---|---|
| simple | 0% |
| multi_section | 12% |
| calculation | 42% |
| trap | 25% |
| unanswerable | 25% |
| **All** | **21%** |

- Refused 7 of the 16 answerable questions. The judge flagged 9 of 20 answers as hallucinations.
- Typical failure: a plausible generic value. Key fob battery "CR2032" (manual: CR2354, p.30), front trunk limit "220 lb" (manual: 110 lb, p.42).
- Most dangerous: q016 says to top up brake fluid with DOT 4. The manual says not to top it up and to contact Tesla (p.91, p.209).
- q020 cites "the owner's manual" for a 360-mile range. The manual gives no such number, and the model never saw it.
- **Judge audit:** all 12 LLM-judged answers were reviewed (by an AI assistant, not yet by a human). One error: in q011 the wrong location of the door release was marked `missing` instead of `contradicted`, so the real hallucination count is 10 of 20. The score is unaffected.
- **Dataset limit:** q013 can be solved with arithmetic alone, so it does not show whether a strategy found the right page.
- **Why it matters:** This is the number retrieval has to beat, both on score and on hallucinations.

---

## 7. Basic RAG lifts the score from 21% to 73%, and the remaining failures have two different causes

Run `20261222-201520` (commit `2db1a6a`), 20 questions. Strategy C sends the 5 chunks closest to the question.

| | A: no context | C: basic RAG |
|---|---|---|
| Score | 21% | **73%** |
| Hallucinated (per judge) | 9/20 | **1/20** |
| Refused an answerable question | 7/20 | 2/20 |
| Median latency | 0.68 s | 4.21 s (6x) |
| Avg input tokens | 97 | 1,166 (12x, still ~0.5% of the manual) |

Retrieval on its own (16 answerable questions): Recall@1 47%, @3 72%, @5 75%, @10 91%.

Where C still fails, checked by looking for the needed fact in the 5 chunks sent:

| Question | What happened | Cause |
|---|---|---|
| q001, q002 | The towing table ranked 8th and 9th, so it was not sent | Retrieval |
| q016 | "Do not top up your brake fluid" ranked 18th | Retrieval |
| q007 | "CR2354" was in the 5th chunk, but the model answered "coin cell battery" | Model |
| q014 | "6,250 miles" was in the chunks, but the arithmetic was wrong | Model |

- **Why it matters:** Better search can only fix the first three. The last two need a calculator tool or a stronger model.
- When retrieval missed on q016, C said "I don't know", while A had recommended adding DOT 4. RAG failed more safely.
- With context, the model followed the "I don't know" instruction: 4 of 4 unanswerable questions were handled correctly, up from 1 of 4 in A.
- **Judge audit (AI-assisted):** two errors. q011 is fully correct but scored 0.5. q002 wrongly says the GVWR includes the trailer, and this was not flagged. Corrected, C is at about 76% with 2 hallucinations.

---

## 8. A stronger judge found the hallucinations the local judge missed

The same 60 saved results from run `20261222-201520`, graded again by `claude-opus-5-6`. No answer was regenerated, so only the judge changed.

| | Local judge (qwen3:8b) | Claude judge |
|---|---|---|
| A: score | 21% | 21% |
| A: hallucinated | 9/20 | **10/20** |
| C: score | 73% | **76%** |
| C: hallucinated | 1/20 | **2/20** |
| Cost | $0 | $0.21 (27 calls) |

The judges gave a different score or hallucination flag on 3 of the 27 answers sent to them:

| Answer | Local judge | Claude judge |
|---|---|---|
| A, q011 | Wrong door-release location marked `missing` | `contradicted`: a hallucination |
| C, q002 | Did not flag the claim that the GVWR includes the trailer | Flagged it |
| C, q011 | Scored a fully correct answer 0.5 | Scored it 1.0 |

- **Why it matters:** The ranking did not change, but the local judge missed 2 of the 12 hallucinations Claude flagged. That is the metric that matters most in a safety-related domain.
- The three differences are exactly the three errors found earlier by manually auditing the local judge's verdicts. That audit was done by an AI assistant which is also a Claude model, so the two are not independent. A human check of these three answers is still needed.
- **Decision:** Claude is the judge from here on. The numbers to beat are 76% and 2/20.

---

## 9. Better search did not give better answers until the model got full pages

Run `20261222-210653`, Claude as judge. The run is marked `85ee174-dirty`: two strategy files had been moved to `src/strategies/` and not yet committed. Their content was not changed.

- **D1** replaces C's search with hybrid search (meaning + exact words, merged by rank). Everything else is the same as C.
- **D2** uses the same hybrid search, but sends the 4 best full pages instead of 5 chunks.

| | C: basic RAG | D1: hybrid, chunks | D2: hybrid, pages |
|---|---|---|---|
| Page Recall@5 of the search | 75% | **91%** | **91%** (same search) |
| Score | 76% | 73% | **83%** |
| Hallucinated | 2/20 | 2/20 | 1/20 |
| Refused an answerable question | 2/20 | 3/20 | 2/20 |
| Median latency | 4.21 s | 3.18 s | 9.60 s |
| Avg input tokens | 1,166 | 1,176 | 2,893 |

- **Finding the page is not finding the fact.** In q002, D1 found page 109 but sent a chunk without the towing table. Recall by page hid this. Sending full pages fixed it.
- **The model is now a main limit.** In q016 the sentence "Do not top up your brake fluid" was in the text sent by both D1 and D2, and the model still answered "I don't know". In q014 it had the 6,250-mile rule and got the subtraction wrong.
- **More text has a cost too.** D2 refused q017, which C and D1 answered correctly from chunks of the same page.
- **Judge consistency:** in q011, D1 and D2 both wrongly say to pull the door handle. The judge called it a hallucination for D1 and only `missing` for D2, so D2's count could fairly be 2/20.
- **Limits:** D2 was added after seeing where D1 failed on these same 20 questions, so its gain may be optimistic. C to D2 is a net gain of 1.5 questions out of 20. New questions are needed to confirm it.

---

## 10. The agent has the best score so far, and makes different mistakes

Run `20261222-213925` (commit `cae2aa2`), Claude as judge. E uses the same local model and the same page search as D2. The difference is that the model decides what to search, whether to search again, and when to calculate.

| | A: no context | C: basic RAG | D1: hybrid, chunks | D2: hybrid, pages | E: agent |
|---|---|---|---|---|---|
| Score | 21% | 76% | 73% | 83% | **92%** |
| Hallucinated (per judge) | 10/20 | 2/20 | 2/20 | **1/20** | 3/20 |
| Refused an answerable question | 7/20 | 2/20 | 3/20 | 2/20 | **0/20** |
| Median latency | 0.68 s | 4.20 s | 3.17 s | 9.57 s | 11.32 s |
| Avg input tokens | 97 | 1,166 | 1,176 | 2,893 | 4,086 |

- **Where the agent wins:** it split 3 two-part questions (q002, q010, q011) into two searches and got all three fully right. It reached 100% on multi_section questions.
- **Where it loses:** it answered every answerable question, but sometimes wrongly. In q003 it said a 3,000 lb trailer weighs less than 1,000 lb. In q016 it left open topping up the brake fluid, which the manual forbids.
- **A tool does not help if it is used at the wrong time:** in q014 it calculated 20,000 - 12,000 before finding the 6,250-mile rule, and never corrected the result.
- **A prompt instruction was not enough:** in an early test of 5 questions the agent skipped the search in 3 of them, and invented a page number in one. A rule in the code now rejects any answer given before a search.
- **Judge audit (AI-assisted):** in q018 the agent said the 0-60 time is not in the manual, then added "2.9 seconds" from general knowledge. The judge gave it full marks. Under a strict "only from the manual" rule the agent would have 87% and 4 hallucinations.
- **Limits:** the agent was tuned on these same 20 questions, so its score may be optimistic.

---

## 11. A checker removes false claims, and new questions show the scores were optimistic

Runs `20261224-152555` (20 main questions) and `20261224-154255_holdout` (12 new questions), commit `04b4299`, Claude as judge.

F runs the agent, then checks its answer with the same local model in a new conversation:
1. **Claim check (always, unless the agent says it doesn't know):** list every claim, quote the manual for it, then give a verdict.
2. **Math check (only if the question has two or more numbers):** solve the question again with thinking on, then compare.
3. **Fix:** rewrite the answer only if a problem was found.

| | E: agent | F: agent + checker |
|---|---|---|
| **Main questions (20):** score | 92% | **98%** |
| Hallucinated | 3/20 | **0/20** |
| Median latency | 11.32 s | 40.05 s |
| Avg input tokens | 4,086 | 8,506 |
| **New questions (12):** score | 58% | **75%** |
| Hallucinated | 3/12 | **1/12** |
| Median latency | 14.66 s | 44.87 s |

- **Each check catches different mistakes.** While designing it, the claim check caught an invented 0-60 time and the brake fluid advice, but missed the trailer comparison (q003). The math check caught q003 and q014, but missed the other two.
- **It did not break correct answers.** No score went down on any of the 32 questions.
- **The main scores were optimistic.** The agent fell from 92% to 58% on new questions. The two sets are not equally hard: 7 of the 12 new questions need a calculation, against 4 of 20.
- **A checker cannot fix a failed search.** In h003 the agent used the 500 lb tongue weight limit and never opened the page with the 120 lb limit for bike carriers. The checker saw the same pages, so the mistake stayed. In h008 the agent did not find the turning circle at all.
- **The cost is time:** about three times the agent alone, and more than twice the input tokens.
- **Limits:** 12 new questions is a small set, written with AI help. The latency was measured on battery power, possibly while the live page was also in use, so it may be too high. An earlier estimate for the main questions was about 30 s.

---

## 12. On new questions the agent loses its lead

Runs `20261224-154255_holdout` (E, F) and `20261224-162136_holdout` (A to D2), 12 new questions, Claude as judge.

| | A: no context | C: basic RAG | D1: hybrid, chunks | D2: hybrid, pages | E: agent | F: agent + checker |
|---|---|---|---|---|---|---|
| Score, main questions (20) | 21% | 76% | 73% | 83% | 92% | **98%** |
| Score, new questions (12) | 21% | 75% | **79%** | 75% | 58% | 75% |
| Hallucinated, new questions | 6/12 | 3/12 | 4/12 | 3/12 | 3/12 | **1/12** |
| Median latency, new questions | 1.8 s | 5.4 s | 6.1 s | 12.4 s | 14.7 s | 44.9 s |

- **The agent dropped the most,** from 92% to 58%. The simple methods moved by 8 points or less. A likely reason is that the agent was tuned on the main questions, but the new set also has more calculations.
- **F no longer has the best score, but still has the fewest false claims** of the methods that use the manual.
- **Methods fail in different places.** In h003 and h008 one search with the full question found the right page, and the agent's own searches did not. In h010 it was the other way around.
- **Limits:** one question is worth 8 points here, so 75% against 79% means nothing.

---

## 13. A cascade gets close to the best score with less waiting

Runs `20261224-164022` (main) and `20261224-170833_holdout` (new), commit `18e9673`, Claude as judge.

G answers with D2 first. It sends the question to F only if D2 said "I don't know", or if the question has two or more numbers. A real system does not know the right answer, so the signs must be visible without it.

| | D2: full pages | F: agent + checker | G: cascade |
|---|---|---|---|
| **Main questions (20):** score | 83% | **98%** | 96% |
| Hallucinated | 1/20 | **0/20** | **0/20** |
| Median / average latency | 9.5 / 9.4 s | 40.1 / 42.7 s | 12.4 / 33.4 s |
| Avg input tokens | 2,893 | 8,506 | 7,375 |
| Sent to F | - | - | 10/20 |
| **New questions (12):** score | 75% | 75% | **83%** |
| Hallucinated | 3/12 | **1/12** | **1/12** |
| Sent to F | - | - | 9/12 |

- **It works when most questions are easy.** Half of the main questions stayed in the cheap step, so the median wait is close to D2.
- **It saves nothing when most questions look risky.** On the new questions 9 of 12 went to F and waited for both methods.
- **A confident mistake gets through.** In q011 D2 answered only half of the question. There was no sign of risk, so it stayed.
- **It can make things worse.** In h003 D2 was right, but the numbers rule sent the question to F, which was wrong.
- **The numbers rule is too broad:** it sent on 4 main and 6 new questions, and D2 already had a full score on 6 of those 10. It was fixed before D2's results on the new questions were known, and not changed after.
- **Limits:** the new-question latency of this run (median 53 s, average 81 s) is not reliable. The same calls took up to about 3 times longer than in F's own run, for a reason that was not checked. Adding the separate D2 and F times gives an average of about 56 s, against 50 s for F alone. The cascade was designed after seeing the main results, so its main score is optimistic.

---

## Open questions

- Does thinking help more when the model has retrieved manual text to reason over?
- With D2's search unchanged, how much does a stronger answering model add?
- Would a checker that can search again fix the cases where the agent opened the wrong pages?
- Is there a better sign of risk than "the question has numbers"? It sends on many questions the cheap method gets right.
- Would checking the cheap answer directly, instead of starting over with the agent, save time?
