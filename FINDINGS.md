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

---

## Open questions

- Does a "Be concise" instruction in the system prompt cut output tokens meaningfully?
- Does thinking help more when the model has retrieved manual text to reason over?
