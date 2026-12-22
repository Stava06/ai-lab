import { Fragment, useRef, useState } from "react";
import { TYPES, VERDICTS, findMethod, methods, percent, questions } from "../data.js";
import { Answer, Grade, Mark, Reason, Steps } from "./shared.jsx";

function Details({ question, methodId, onPick }) {
  const answer = question.answers[methodId];
  return (
    <>
      <h3>{question.text}</h3>
      <h4>What the manual says{question.pages.length > 0 && ` (PDF page ${question.pages.join(", ")})`}</h4>
      <p>{question.expected}</p>
      <div className="tabs">
        {methods.filter((m) => question.answers[m.id]).map((m) => (
          <button key={m.id} aria-pressed={m.id === methodId} onClick={() => onPick(m.id)}>{m.title}</button>
        ))}
      </div>
      <Grade verdict={answer.verdict} details={[`score ${percent(answer.score)}`, `${answer.latency.toFixed(1)} s`]} />
      <Steps steps={answer.steps} />
      <h4>Answer</h4>
      <Answer text={answer.text} />
      <Reason text={answer.reason} />
    </>
  );
}

export default function Board() {
  const [picked, setPicked] = useState({ question: "q011", method: "E_agent" });
  const details = useRef(null);

  function pick(question, method) {
    setPicked({ question, method });
    // On a small screen the details are below the table
    if (window.innerWidth <= 900) details.current.scrollIntoView();
  }

  return (
    <section className="band white joined"><div className="in">
      <h2>Every question, every method</h2>
      <p className="soft">Select a square to read the answer, what the manual says, and why it got that grade.</p>
      <div className="key">
        {Object.entries(VERDICTS).map(([v, [, label]]) => <span key={v}><Mark verdict={v} />{label}</span>)}
      </div>
      <div className="board">
        <table className="grid">
          <thead><tr>
            <th scope="col">Question</th>
            {methods.map((m) => <th scope="col" key={m.id}>{m.title}</th>)}
          </tr></thead>
          <tbody>
            {Object.entries(TYPES).map(([type, title]) => (
              <Fragment key={type}>
                <tr><th scope="rowgroup" colSpan={methods.length + 1}>{title}</th></tr>
                {questions.filter((q) => q.type === type).map((q) => (
                  <tr key={q.id} className={q.id === picked.question ? "on" : ""}>
                    <td><button onClick={() => pick(q.id, picked.method)}>{q.text}</button></td>
                    {methods.map((m) => {
                      const answer = q.answers[m.id];
                      if (!answer) return <td key={m.id} />;
                      const label = `${findMethod(m.id).title}: ${VERDICTS[answer.verdict][1]}`;
                      return (
                        <td key={m.id}>
                          <button aria-label={label} title={label} onClick={() => pick(q.id, m.id)}
                            aria-pressed={q.id === picked.question && m.id === picked.method}>
                            <Mark verdict={answer.verdict} />
                          </button>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </Fragment>
            ))}
          </tbody>
        </table>
        <aside className="view" ref={details} aria-live="polite">
          <Details question={questions.find((q) => q.id === picked.question)} methodId={picked.method}
            onPick={(method) => setPicked({ ...picked, method })} />
        </aside>
      </div>
    </div></section>
  );
}
