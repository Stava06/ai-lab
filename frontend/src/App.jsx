import { useState } from "react";
import Board from "./components/Board.jsx";
import { Findings, Limits } from "./components/Findings.jsx";
import Live from "./components/Live.jsx";
import Methods from "./components/Methods.jsx";
import Overview from "./components/Overview.jsx";

const TABS = { results: "Results", methods: "How it works", live: "Try it live", questions: "All questions", findings: "What I learned" };

export default function App() {
  const [tab, setTab] = useState("results");
  const open = (id) => { setTab(id); window.scrollTo(0, 0); };
  return (
    <>
      <header className="head">
        <div className="in">
          <strong>AI methods compared</strong>
          <nav aria-label="Pages">
            {Object.entries(TABS).map(([id, title]) => (
              <button key={id} aria-current={tab === id ? "page" : undefined}
                onClick={() => open(id)}>{title}</button>
            ))}
          </nav>
        </div>
      </header>
      <main className="in">
        {tab === "results" && <Overview onOpen={open} />}
        {tab === "methods" && <Methods />}
        {/* Only hidden, so a live run continues when another tab is open */}
        <div hidden={tab !== "live"}><Live /></div>
        {tab === "questions" && <Board />}
        {tab === "findings" && <><Findings /><Limits /></>}
      </main>
    </>
  );
}
