import { findMethod, holdout, methods, percent } from "../data.js";
import { Bar } from "./shared.jsx";

const newScore = (id) => percent(holdout.find((m) => m.id === id).score);
const mainScore = (id) => percent(findMethod(id).score);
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
    <>
      <h1>What I learned</h1>
      <p className="intro">The main lessons from the experiments, and how far the numbers can be trusted.</p>
      <div className="learn">
        <div className="card">
          <h3>A checker catches what the agent gets wrong</h3>
          <p>The agent said a tire rotation was 8,000 miles overdue. The checker solved it again and corrected it to 1,750. It fixed all 3 false claims in the main test and left the correct answers unchanged. It cannot fix a failed search, because it sees only the pages the agent opened.</p>
        </div>
        <div className="card">
          <h3>Most questions do not need the slowest method</h3>
          <p>The cascade kept half of the main questions in the cheap step. It scored {mainScore("G_cascade")} against {mainScore("F_agent_checker")} for checking everything, and the average wait fell from {findMethod("F_agent_checker").average.toFixed(0)} to {findMethod("G_cascade").average.toFixed(0)} seconds. On the new questions 9 of 12 were sent on, so it saved no time there.</p>
        </div>
        {holdout.length > 0 && (
          <div className="card full">
            <div>
            <h3>New questions are a harder test</h3>
            <p>The methods were improved while looking at the 20 main questions. On {holdout[0].questions} new ones the agent fell from {mainScore("E_agent")} to {newScore("E_agent")}, while basic RAG stayed about the same. The cascade scored highest, but only half a question above hybrid search, which is too close to call.</p>
            </div>
            <div className="fig">
              <Bars title={`Score on ${holdout[0].questions} new questions`} items={holdout} get={(m) => m.score} />
              <p className="soft">False claims: {holdout.map((m) => `${m.title} ${m.wrong}`).join(", ")}.</p>
            </div>
          </div>
        )}
        <div className="card">
          <h3>Finding the right page is not enough</h3>
          <p>Hybrid search brought far more of the right pages to the model, yet the score did not rise. It often sent the wrong part of the right page. Sending whole pages fixed that.</p>
          <div className="fig">
            <Bars title="Right pages that reached the model" items={[basic, hybrid]} get={(m) => m.recall} />
            <Bars title="Score" items={[basic, hybrid, fullPages]} get={(m) => m.score} />
          </div>
        </div>
        <div className="card">
          <h3>An agent handles two-part questions</h3>
          <p>The agent split three questions into two searches each and got all three right. On questions that need more than one place in the manual, only the two agent methods got a full score.</p>
          <div className="fig">
            <Bars title="Score on questions with two facts" items={methods} get={(m) => m.byType.multi_section} />
          </div>
        </div>
        <div className="card">
          <h3>A prompt is not a guardrail</h3>
          <p>The prompt said "always search the manual". In an early test the agent skipped the search in 3 of 5 questions, and once invented a page number. A rule in the code now rejects any answer given before a search.</p>
        </div>
        <div className="card">
          <h3>The judge needs checking too</h3>
          <p>The first judge was the same local model that wrote the answers. It missed 2 of the 12 false claims that a stronger judge, Claude, flagged in the same answers. Claude now grades every run, one fact at a time.</p>
        </div>
      </div>
    </>
  );
}

export function Limits() {
  return (
    <section className="card lim">
      <h2>How far to trust this</h2>
      <ul>
        <li>20 questions is a small set. A gap of one or two questions between methods is not proof.</li>
        <li>Full pages, the agent, the checker and the cascade were designed or improved after seeing results on these same questions, so their scores are optimistic. The new questions are the fairer test, but there are only 12, and more of them need a calculation.</li>
        <li>The questions and the spot checks of the judge were done with AI help.</li>
        <li>The methods were timed in separate runs, so times are not fully comparable. Agent + checker ran on battery power, and an earlier estimate for it was about 30 seconds.</li>
        <li>Asked for the 0-60 time, the agent said it is not in the manual, then added a figure from memory. The judge accepted that. Graded strictly, the agent has 87% and 4 answers with a false claim.</li>
        <li>Another method, putting the whole manual in the prompt, was not run. The manual is about 236,000 tokens and the local limit was set to 32,000.</li>
      </ul>
    </section>
  );
}
