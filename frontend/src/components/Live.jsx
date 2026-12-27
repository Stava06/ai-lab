import { useEffect, useState } from "react";
import { ask, grade, prepare } from "../api.js";
import { findMethod, methods, percent, questions } from "../data.js";
import { AboutBody } from "./Approaches.jsx";
import { Flow } from "./Flow.jsx";
import { Answer, BarGroup, Grade, Mark, Reason } from "./shared.jsx";

const FIRST_QUESTION = questions.find((q) => q.id === "q002").text;
const WAITING = { status: "waiting", steps: [] };

// Counts up while a method is working
function Clock() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const start = performance.now();
    const timer = setInterval(() => setSeconds((performance.now() - start) / 1000), 100);
    return () => clearInterval(timer);
  }, []);
  return seconds.toFixed(1) + " s";
}

const NOTES = {
  waiting: "Waiting for its turn. One at a time, so the times are fair.",
  loading: "Loading the model. This is not counted in the time.",
  failed: "This method did not finish.",
};

// What the Python code reports while it works, and how long each step took
function Background({ steps, total }) {
  if (!steps.length) return null;
  const running = total === undefined;
  const took = (i) => {
    const end = steps[i + 1]?.seconds ?? total; // A step ends when the next one starts
    if (end === undefined) return "";
    const seconds = end - steps[i].seconds;
    return seconds < 0.05 ? "under 0.1 s" : seconds.toFixed(1) + " s";
  };
  return (
    <>
      <h4>{running ? "Happening now" : "What happened in the background"}</h4>
      <ol className={running ? "log running" : "log"} aria-live="polite">
        {steps.map((s, i) => <li key={i}><span>{s.step}</span><time>{took(i)}</time></li>)}
      </ol>
    </>
  );
}

function Result({ method, run, grading }) {
  const { status, result, grade, steps } = run;
  return (
    <article className="card">
      <div className="lhead">
        <h3>{method.title}</h3>
        <span className="clock">
          {status === "running" && <Clock />}
          {status === "done" && result.seconds.toFixed(1) + " s"}
        </span>
      </div>
      {NOTES[status] && <p className="soft">{NOTES[status]}</p>}
      {status !== "done" ? <Background steps={steps} /> : (
        <>
          {grade && <Grade verdict={grade.verdict} details={grade.score === null ? [] : [`score ${percent(grade.score)}`]} />}
          {grading && <div className="who soft">Claude is checking the answer</div>}
          <h4>Its answer</h4>
          <Answer text={result.answer} />
          {grade && <Reason text={grade.reason} />}
          <Background steps={steps} total={result.seconds} />
          <h4>Manual pages it read</h4>
          <p>{result.pages.join(", ") || "None"}</p>
        </>
      )}
      <details className="about"><summary>About this method</summary><Flow id={method.id} /><AboutBody method={method} /></details>
    </article>
  );
}

const CORRECT_OR_NOT = {
  correct: "Correct",
  partial: "Partly correct",
  none: "Not correct: no useful answer",
  wrong: "Not correct: contains a false claim",
};

// Who was right? Needs the quality check, but the known answer is always shown
function Results({ question, items, cost, grading, onCheck }) {
  const known = questions.find((q) => q.text === question);
  const graded = items.every((r) => r.grade);
  return (
    <div className="card results">
      <div>
        <h3>Results</h3>
        {items.map((r) => (
          <div className="resultRow" key={r.id}>
            {graded && <Mark verdict={r.grade.verdict} />}
            <span><b>{r.title}</b> {graded && CORRECT_OR_NOT[r.grade.verdict]}</span>
            {graded && r.grade.score !== null && <span className="num">{percent(r.grade.score)}</span>}
            <Answer text={r.answer} />
          </div>
        ))}
        {!graded && <p className="soft">{grading ? "Claude is checking both answers" : "The answers were not checked yet."}</p>}
        {!graded && !grading && <button className="check" onClick={onCheck}>Check with Claude (paid, a few cents or less)</button>}
      </div>
      <div>
        <h3>{known ? "The correct answer" : "How it was checked"}</h3>
        <p>{known ? known.expected : "This question has no prepared answer, so Claude checks both answers against the manual pages that were found. This is less certain than a test question."}</p>
        {graded && <p className="soft">This check cost ${cost.toFixed(3)}.</p>}
      </div>
    </div>
  );
}

function Numbers({ items }) {
  return (
    <div className="three">
      <BarGroup title="Time" note="Seconds, search included"
        items={items} get={(r) => r.seconds} show={(x) => x.toFixed(1)} />
      <BarGroup title="Text used" note="Tokens read and written"
        items={items} get={(r) => r.tokens_in + r.tokens_out} show={(x) => x.toLocaleString("en-US")} />
      <BarGroup title="Cost on a paid model"
        note="Estimate for 1,000 questions like this on Claude Opus 5.6. On this laptop it is free."
        items={items} get={(r) => r.cloud_cost_usd * 1000} show={(x) => "$" + x.toFixed(2)} />
    </div>
  );
}

function MethodSelect({ label, value, other, onChange }) {
  return (
    <label>{label}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {methods.map((m) => <option key={m.id} value={m.id} disabled={m.id === other}>{m.title}</option>)}
      </select>
    </label>
  );
}

export default function Live() {
  const [question, setQuestion] = useState(FIRST_QUESTION);
  const [own, setOwn] = useState(false); // The user writes the question
  const [picked, setPicked] = useState(["C_basic_rag", "G_cascade"]);
  const [checkQuality, setCheckQuality] = useState(true);
  const [runs, setRuns] = useState(null); // What is on screen: [{status, result, grade}, ...]
  const [ranMethods, setRanMethods] = useState([]);
  const [ranQuestion, setRanQuestion] = useState("");
  const [checkCost, setCheckCost] = useState(0);
  const [step, setStep] = useState(""); // "", "running" or "grading"
  const [message, setMessage] = useState("");

  const updateRun = (i, change) =>
    setRuns((old) => old.map((run, j) => (i === j ? { ...run, ...change } : run)));

  async function check(text, results) {
    setStep("grading");
    setMessage("");
    try {
      const graded = await grade(text, results.map((r) => r.answer), results.flatMap((r) => r.pages));
      graded.grades.forEach((g, i) => updateRun(i, { grade: g }));
      setCheckCost(graded.judge_cost_usd);
    } catch (err) {
      setMessage(`The answers are ready, but the quality check failed: ${err.message}`);
    }
    setStep("");
  }

  async function compare(e) {
    e.preventDefault();
    const text = question.trim();
    if (!text) return setMessage("Write a question first.");

    setMessage("");
    setStep("running");
    setRanMethods(picked);
    setRanQuestion(text);
    setRuns([WAITING, WAITING]);
    const results = [];

    // One after the other, so they do not slow each other down
    for (const [i, id] of picked.entries()) {
      try {
        updateRun(i, { status: "loading" });
        await prepare(id);
        updateRun(i, { status: "running" });
        const steps = [];
        const result = await ask(id, text, (step) => {
          steps.push(step);
          updateRun(i, { steps: [...steps] });
        });
        updateRun(i, { status: "done", result });
        results.push(result);
      } catch (err) {
        updateRun(i, { status: "failed" });
        setMessage(`${findMethod(id).title} stopped: ${err.message}`);
      }
    }

    if (checkQuality && results.length === 2) await check(text, results);
    setStep("");
  }

  const done = runs?.every((r) => r.status === "done");
  // One object per method, with everything the summary needs
  const items = done && runs.map((r, i) => ({ ...r.result, grade: r.grade, ...findMethod(ranMethods[i]) }));
  return (
    <>
      <h1>Try it live</h1>
      <p className="intro">Pick a question and two methods. Both answer the same question, one after the other, and you see the difference.</p>
      <form className="card" onSubmit={compare}>
        <fieldset disabled={step !== ""}>
          <label className="wide">Question
            <select value={own ? "" : question}
              onChange={(e) => { setOwn(!e.target.value); setQuestion(e.target.value); }}>
              <option value="">Write my own question</option>
              {questions.map((q) => <option key={q.id} value={q.text}>{q.text}</option>)}
            </select>
          </label>
          {own && (
            <label className="wide">Your question
              <textarea rows="2" maxLength="500" value={question} onChange={(e) => setQuestion(e.target.value)} />
            </label>
          )}
          <MethodSelect label="First method" value={picked[0]} other={picked[1]} onChange={(id) => setPicked([id, picked[1]])} />
          <MethodSelect label="Second method" value={picked[1]} other={picked[0]} onChange={(id) => setPicked([picked[0], id])} />
          <button className="run">{step ? "Running" : "Compare"}</button>
          <label className="wide tick">
            <input type="checkbox" checked={checkQuality} onChange={(e) => setCheckQuality(e.target.checked)} />
            Check the quality with Claude (paid, usually a few cents or less)
          </label>
        </fieldset>
      </form>
      <p className="status" role="status">{message}</p>
      {runs && (
        <div className="pair">
          {runs.map((run, i) => (
            <Result key={ranMethods[i]} method={findMethod(ranMethods[i])} run={run} grading={step === "grading"} />
          ))}
        </div>
      )}
      {done && (
        <>
          <Results question={ranQuestion} items={items} cost={checkCost} grading={step === "grading"}
            onCheck={() => check(ranQuestion, runs.map((r) => r.result))} />
          <Numbers items={items} />
        </>
      )}
    </>
  );
}
