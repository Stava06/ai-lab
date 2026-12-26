import { methods, percent } from "../data.js";
import { AboutBody } from "./Approaches.jsx";
import { Flow, FlowKey } from "./Flow.jsx";

export default function Methods() {
  return (
    <>
      <h1>How each method works</h1>
      <p className="intro">From the simplest to the most advanced. Read each diagram from the question to the answer.</p>
      <FlowKey />
      <div className="methods">
        {methods.map((m) => (
          <article className="card" key={m.id}>
            <div className="lhead">
              <h2>{m.title}</h2>
              <span className="soft">Score {percent(m.score)}</span>
            </div>
            <Flow id={m.id} />
            <details className="about">
              <summary>Explanation, pros and cons, when to use it</summary>
              <AboutBody method={m} />
            </details>
          </article>
        ))}
      </div>
    </>
  );
}
