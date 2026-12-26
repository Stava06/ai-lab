import { findMethod, holdout, methods, percent, questions } from "../data.js";
import { Mark } from "./shared.jsx";

const ranked = [...methods].sort((a, b) => b.score - a.score);
const slowest = Math.max(...methods.map((m) => m.latency));
const seconds = (m) => `${m.latency.toFixed(m.latency < 10 ? 1 : 0)} s`;
const newScore = (id) => percent(holdout.find((m) => m.id === id).score);

const STEPS = [
  ["One AI model", "A small model that runs on a laptop. By itself it does not know the car manual well."],
  [`${methods.length} methods`, "Each method gives the model a different way to use the manual: search it, read full pages, or check the answer."],
  [`${questions.length} questions`, "Every method answers the same questions. A stronger AI (Claude) compares each answer with the correct one."],
];

export default function Overview({ onOpen }) {
  const [none, agent, checker, cascade] = ["A_no_context", "E_agent", "F_agent_checker", "G_cascade"].map(findMethod);
  return (
    <>
      <h1>How do you make a small AI model give correct answers?</h1>
      <p className="intro">
        I tested {methods.length} methods on questions about the Tesla Model X owner's manual, and measured which one works best.
      </p>

      <h2>What this project does</h2>
      <ol className="how3">
        {STEPS.map(([title, text]) => <li className="card" key={title}><h3>{title}</h3><p>{text}</p></li>)}
      </ol>

      <div className="card example">
        <div>
          <h4>Example question</h4>
          <p>I last rotated my tires at 12,000 miles and I'm now at 20,000. By how much am I overdue?</p>
          <h4>What the manual says</h4>
          <p>Rotate every 6,250 miles. So it was due at 18,250, and you are 1,750 miles late.</p>
        </div>
        <div>
          <h4>What two methods answered</h4>
          <p className="said"><Mark verdict="wrong" /><span><b>{agent.title}:</b> overdue by 8,000 miles</span></p>
          <p className="said"><Mark verdict="correct" /><span><b>{checker.title}:</b> overdue by 1,750 miles</span></p>
          <p className="soft">Same model, same question. Only the method is different.</p>
        </div>
      </div>

      <h2>The conclusion</h2>
      <div className="conclusion">
        <p className="main">Cascade is the best choice: almost as correct as the top method, and usually much faster.</p>
        <p>
          {cascade.title} scored {percent(cascade.score)} and usually answers in {seconds(cascade)}.
          {" "}{checker.title} scored {percent(checker.score)}, but usually takes {seconds(checker)}.
          Without the manual, the same model scored only {percent(none.score)}.
        </p>
      </div>

      <h2>The numbers</h2>
      <div className="card table">
        <div className="row titles">
          <span><b>Method</b></span>
          <span><b>Score</b><small>How much of the correct answer it gave. Higher is better.</small></span>
          <span><b>False answers</b><small>Answers with something untrue. Lower is better.</small></span>
          <span><b>Usual wait</b><small>Time for a typical answer. Lower is better.</small></span>
        </div>
        {ranked.map((m) => (
          <div className={m === cascade ? "row best" : "row"} key={m.id}>
            <span><b>{m.title}</b><small>{m.note}</small></span>
            <span className="cell"><i className="label">Score</i><span className="track"><i style={{ width: percent(m.score) }} /></span><b>{percent(m.score)}</b></span>
            <span className="cell"><i className="label">False answers</i><b className={m.wrong ? "bad" : "good"}>{m.wrong} of {questions.length}</b></span>
            <span className="cell"><i className="label">Usual wait</i><span className="track gray"><i style={{ width: `${(m.latency / slowest) * 100}%` }} /></span><b>{seconds(m)}</b></span>
          </div>
        ))}
      </div>
      <button className="check" onClick={() => onOpen("methods")}>See how each method works</button>

      <p className="note">
        <b>How sure is this?</b> I improved some methods while looking at these {questions.length} questions, so I also tested {holdout[0].questions} new
        ones. {cascade.title} was first again with {newScore(cascade.id)}, but the others were close: {checker.title} got {newScore(checker.id)}.
        There it was not faster, because most of the new questions needed the slow check.
      </p>
    </>
  );
}
