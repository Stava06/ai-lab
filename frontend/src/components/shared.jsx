import { VERDICTS } from "../data.js";

export function Mark({ verdict }) {
  return <span className={`c ${verdict}`}>{VERDICTS[verdict][0]}</span>;
}

export function Bar({ label, share, value, red }) {
  return (
    <div className={red ? "mini red" : "mini"}>
      <span>{label}</span>
      <div className="bar"><i style={{ width: `${share * 100}%` }} /></div>
      <span className="num">{value}</span>
    </div>
  );
}

// One bar per item, all on the same scale
export function BarGroup({ title, note, items, get, show, red }) {
  const max = Math.max(...items.map(get)) || 1;
  return (
    <div>
      <h3>{title}</h3>
      <p className="soft">{note}</p>
      {items.map((item) => (
        <Bar key={item.id} label={item.title} share={get(item) / max} value={show(get(item))} red={red} />
      ))}
    </div>
  );
}

// The answer details, used by the board and by the live comparison
export function Grade({ verdict, details }) {
  return (
    <div className="who">
      <Mark verdict={verdict} />
      <span>{[VERDICTS[verdict][1], ...details].join(", ")}</span>
    </div>
  );
}

function describe({ tool, args }) {
  if (tool === "check") return `Checked the answer, problems found: ${args.problems}`;
  if (tool === "escalate") return `Sent to agent + checker, because ${args.reason}`;
  return `${tool === "calculate" ? "Calculated" : "Searched"}: ${Object.values(args).join(", ")}`;
}

export function Steps({ steps }) {
  if (!steps.length) return null;
  return (
    <>
      <h4>What the agent did</h4>
      <ol>
        {steps.map((s, i) => <li key={i}>{describe(s)}</li>)}
      </ol>
    </>
  );
}

export function Reason({ text }) {
  return (
    <>
      <h4>Why this grade</h4>
      <p>{text || "The model said it does not know. That is graded by a fixed rule, without the judge."}</p>
    </>
  );
}

// The model marks bold text with **, so show it as bold
export function Answer({ text }) {
  return (
    <p className="answer">
      {text.split("**").map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : part))}
    </p>
  );
}
