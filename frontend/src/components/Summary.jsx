import { methods, percent, questions } from "../data.js";
import { BarGroup } from "./shared.jsx";

const best = methods.reduce((a, b) => (b.score > a.score ? b : a));

export function Header() {
  return (
    <header className="band"><div className="in">
      <h1>Same model, same questions, five ways to use AI</h1>
      <p className="intro">
        {questions.length} questions about the Tesla Model X owner's manual, answered by a small model
        running on a laptop (qwen3, 8B). Only the method around the model changes.
      </p>
      <div className="top">
        <div className="read">
          <div className="big">{percent(best.score)}</div>
          <p>Best score: {best.title}. The same model scored {percent(methods[0].score)} without the manual.</p>
        </div>
        <div>
          {methods.map((m) => (
            <div className="strip" key={m.id}>
              <div><b>{m.title}</b><small>{m.note}</small></div>
              <div className="bar"><i style={{ width: `${m.score * 100}%` }} /></div>
              <div className="num">{percent(m.score)}</div>
            </div>
          ))}
        </div>
      </div>
    </div></header>
  );
}

export function Costs() {
  return (
    <section className="band white"><div className="in">
      <h2>The best score is not the safest answer</h2>
      <p className="soft">
        The agent never gave up on a question the manual can answer. Sending full pages scores lower,
        but made fewer false claims.
      </p>
      <div className="three">
        <BarGroup title="False claims" note={`Answers out of ${questions.length} that contain one`}
          items={methods} get={(m) => m.wrong} show={(x) => x} red />
        <BarGroup title="Time to answer" note="Median seconds per question"
          items={methods} get={(m) => m.latency} show={(x) => x.toFixed(1)} />
        <BarGroup title="Text read" note="Average input tokens per question"
          items={methods} get={(m) => m.tokens} show={(x) => Math.round(x).toLocaleString("en-US")} />
      </div>
    </div></section>
  );
}
