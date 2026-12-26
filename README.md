# How do you make a small AI model give correct answers?

I gave the same small AI model the same questions about the Tesla Model X owner's manual, using 7 different methods, and measured which one works best.

The model (`qwen3:8b`) runs on a laptop. Only the method around it changes: how it searches the manual, how much it reads, and whether something checks its answer.

![Results page: the conclusion and a table that compares the methods](docs/results.jpg)

## The result

**Cascade is the best choice:** almost as correct as the top method, and usually much faster.

| Method | How it works | Score | False answers | Usual wait |
|---|---|---|---|---|
| Agent + checker | The agent answers, a second step checks and fixes | **98%** | 0 of 20 | 40 s |
| **Cascade** | Quick method first, slow check only when risky | **96%** | 0 of 20 | 12 s |
| Agent | Decides by itself what to search and calculate | 92% | 3 of 20 | 11 s |
| Full pages | Finds passages, then reads the 4 full pages | 83% | 1 of 20 | 9.5 s |
| Basic RAG | Finds 5 short passages, then answers | 76% | 2 of 20 | 4.2 s |
| Hybrid search | The same, but also searches for exact words | 73% | 2 of 20 | 3.2 s |
| No manual | Answers from memory | 21% | 10 of 20 | 0.7 s |

- **Score:** how much of the correct answer was given.
- **False answers:** answers that contain something untrue.
- **Usual wait:** median time per question.

### How sure is this?

I improved some methods while looking at these 20 questions, so I also tested 12 new ones:

| | Cascade | Hybrid search | Agent + checker | Full pages | Basic RAG | Agent | No manual |
|---|---|---|---|---|---|---|---|
| Score on new questions | **83%** | 79% | 75% | 75% | 75% | 58% | 21% |
| False answers | 1 of 12 | 4 of 12 | 1 of 12 | 3 of 12 | 3 of 12 | 3 of 12 | 6 of 12 |

Cascade was first again, but the gap is too small to be proof. It also saved no time there, because 9 of the 12 questions needed the slow check.

## How the methods work

![Diagrams of the Agent, Agent + checker and Cascade methods](docs/methods.jpg)

The dashboard has a diagram for every method, with its pros, its cons and when to use it.

## What I learned

- **Finding the right page is not enough.** Better search found 91% of the right pages instead of 75%, but the score did not go up until the model got full pages.
- **A prompt is not a guardrail.** I told the agent to always search first, and it still skipped the search in 3 of 5 early tests. A rule in the code fixed that.
- **A checker catches confident mistakes.** The agent said a tire rotation was 8,000 miles overdue. The checker corrected it to 1,750.
- **A checker cannot fix a failed search.** It sees only the pages the agent found.
- **New questions matter.** The agent dropped from 92% to 58% on questions it was not tuned on.

All the experiments are in [FINDINGS.md](FINDINGS.md), including the ones that did not work.

## How I measured

1. Each question has a correct answer, a list of key facts and the page numbers in the manual. Some are traps, and some have no answer in the manual.
2. Every method answers every question with the same local model.
3. A stronger model (Claude Opus 5.6) grades each answer, one fact at a time. It only grades, and never helps to answer.

## Try it

You can compare two methods live, and see every step while it happens.

![Live comparison of Basic RAG and Cascade on the same question](docs/live.jpg)

You need Python 3.13, Node.js and [Ollama](https://ollama.com). I ran it on a Mac with an M4 Pro chip and 48 GB of memory.

**1. Install**

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull qwen3:8b
ollama pull nomic-embed-text
npm --prefix frontend ci
npm --prefix frontend run build
```

**2. Add the manual**

The manual belongs to Tesla, so it is not in this repository. Download the [Model X 2021+ owner's manual](https://www.tesla.com/ownersmanual/modelx/en_us/Owners_Manual.pdf) and save it as `data/raw/Tesla_Manual.pdf`. I used the North America version for software 2026.38.3. Tesla updates this file, so page numbers and some answers may change.

**3. Prepare the search**

```bash
python src/extract_pdf_to_text.py
python src/chunk.py
python src/retrieve.py
```

**4. Open the dashboard**

```bash
python src/server.py
```

Go to http://localhost:8000. The first answer is slower, because the model has to load.

### Run the experiments again

Grading uses the Claude API, which costs money: about 13 cents for one method on 20 questions. Everything else runs locally for free.

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

```bash
python src/run_eval.py G_cascade              # add --holdout for the 12 new questions
python src/judge.py results/run_<id>.jsonl --claude
python src/summarize.py results/judged_claude_<id>.jsonl
```

`run_eval.py` prints the name of the results file. Without a method name it runs all of them.

## Project structure

| Path | What is in it |
|---|---|
| `src/strategies/` | One file per method |
| `src/run_eval.py`, `src/judge.py`, `src/summarize.py` | Run the questions, grade the answers, show the scores |
| `src/server.py`, `src/live.py` | The local server for the live comparison |
| `eval/` | The 20 main questions and the 12 new ones |
| `frontend/` | The dashboard (React) |
| `FINDINGS.md` | What each experiment showed |

## Limits

- 20 and 12 questions are small sets. A gap of one or two questions is not proof.
- The questions, and the checks of the grading, were done with AI help.
- The methods were timed in separate runs, some of them on battery power, so the times are approximate.
- An eighth method, sending the whole manual, was not run. The manual is about 236,000 tokens, and this model can read about 41,000.
