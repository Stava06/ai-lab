// One small diagram per method. Each step is [kind, text], and a group is shown one above the other
const ASK = ["plain", "Question"];
const ANSWER = ["plain", "Answer"];
const BOTH_SEARCHES = [["manual", "Search by meaning"], ["manual", "Search by exact words"]];

const FLOWS = {
  A_no_context: [ASK, ["ai", "AI answers from memory"], ANSWER],
  C_basic_rag: [ASK, ["manual", "Search by meaning"], ["manual", "5 short passages"], ["ai", "AI reads them and answers"], ANSWER],
  D1_hybrid_chunks: [ASK, BOTH_SEARCHES, ["manual", "5 best passages"], ["ai", "AI reads them and answers"], ANSWER],
  D2_hybrid_pages: [ASK, BOTH_SEARCHES, ["manual", "4 full pages"], ["ai", "AI reads them and answers"], ANSWER],
  E_agent: [ASK, ["ai", "AI chooses the next step"],
    { note: "Repeats as needed", steps: [["manual", "Search the manual"], ["tool", "Calculate"]] },
    ["ai", "AI answers"], ANSWER],
  F_agent_checker: [ASK, ["ai", "Agent writes an answer"], ["verify", "Checker compares it with the manual"],
    [["plain", "No problem: keep it"], ["ai", "Problem: AI fixes it"]], ANSWER],
  G_cascade: [ASK, ["ai", "Full pages answers first"], ["verify", "Is this question risky?"],
    [["plain", "No: keep the answer"], ["ai", "Yes: Agent + checker answers again"]], ANSWER],
};

const KINDS = { ai: "AI model", manual: "The manual", verify: "A check", tool: "Calculator" };

const Box = ([kind, text]) => <span key={text} className={`box ${kind}`}>{text}</span>;

function Step({ step }) {
  if (typeof step[0] === "string") return Box(step);
  const steps = step.steps ?? step;
  return <span className="group">{steps.map(Box)}{step.note && <small>{step.note}</small>}</span>;
}

export function FlowKey() {
  return (
    <div className="key flowKey">
      {Object.entries(KINDS).map(([kind, text]) => <span key={kind}><i className={`box ${kind}`} />{text}</span>)}
    </div>
  );
}

export function Flow({ id }) {
  if (!FLOWS[id]) return null; // A new method without a diagram yet
  return (
    <ol className="flow">
      {FLOWS[id].map((step, i) => <li key={i}><Step step={step} /></li>)}
    </ol>
  );
}
