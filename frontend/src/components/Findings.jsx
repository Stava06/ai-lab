import { findMethod, methods, percent } from "../data.js";
import { Bar } from "./shared.jsx";

const [basic, hybrid, fullPages] = ["C_basic_rag", "D1_hybrid_chunks", "D2_hybrid_pages"].map(findMethod);

function Bars({ title, items, get }) {
  return (
    <>
      <p className="soft">{title}</p>
      {items.map((m) => <Bar key={m.id} label={m.title} share={get(m)} value={percent(get(m))} />)}
    </>
  );
}

export function Findings() {
  return (
    <section className="band"><div className="in">
      <h2>What the experiments showed</h2>
      <div className="learn">
        <div>
          <h3>Finding the right page is not enough</h3>
          <p>Hybrid search brought far more of the right pages to the model, yet the score did not rise. It often sent the wrong part of the right page. Sending whole pages fixed that.</p>
          <div className="fig">
            <Bars title="Right pages that reached the model" items={[basic, hybrid]} get={(m) => m.recall} />
            <Bars title="Score" items={[basic, hybrid, fullPages]} get={(m) => m.score} />
          </div>
        </div>
        <div>
          <h3>An agent handles two-part questions</h3>
          <p>It split three questions into two searches each and got all three right. On questions that need more than one place in the manual, it was the only method with a full score.</p>
          <div className="fig">
            <Bars title="Score on questions with two facts" items={methods} get={(m) => m.byType.multi_section} />
          </div>
        </div>
        <div>
          <h3>A prompt is not a guardrail</h3>
          <p>The prompt said "always search the manual". In an early test the agent skipped the search in 3 of 5 questions, and once invented a page number. A rule in the code now rejects any answer given before a search.</p>
        </div>
        <div>
          <h3>The judge needs checking too</h3>
          <p>The first judge was the same local model that wrote the answers. It missed 2 of the 12 false claims that a stronger judge, Claude, flagged in the same answers. Claude now grades every run, one fact at a time.</p>
        </div>
      </div>
    </div></section>
  );
}

export function Limits() {
  return (
    <footer className="band white"><div className="in lim">
      <h2>How far to trust this</h2>
      <ul>
        <li>20 questions is a small set. A gap of one or two questions between methods is not proof.</li>
        <li>The full-pages method and the agent were improved after seeing results on these same questions, so their scores may be optimistic.</li>
        <li>The questions and the spot checks of the judge were done with AI help.</li>
        <li>Asked for the 0-60 time, the agent said it is not in the manual, then added a figure from memory. The judge accepted that. Graded strictly, the agent has 87% and 4 answers with a false claim.</li>
        <li>A sixth method, putting the whole manual in the prompt, was not run. The manual is about 236,000 tokens and the local limit was set to 32,000.</li>
      </ul>
    </div></footer>
  );
}
