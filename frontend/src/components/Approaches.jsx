import { methods, percent, questions } from "../data.js";

// Written by hand. The measured numbers come from data.json
const ABOUT = {
  A_no_context: {
    how: "The question goes straight to the model. It answers only from what it learned in training, without seeing the manual.",
    pros: ["Fastest and cheapest", "Nothing to build or maintain"],
    cons: ["Invents details that sound right", "Cannot show where an answer came from"],
    when: "General questions, rewriting or brainstorming, where no exact facts from your own documents are needed.",
  },
  C_basic_rag: {
    how: "The manual is cut into small chunks ahead of time, and each chunk is turned into numbers that describe its meaning. The 5 chunks closest to the question are sent to the model with it.",
    pros: ["Short prompt, so it is quick and cheap", "Finds text with the same meaning even when the words differ", "Simple to build"],
    cons: ["If the search misses, the model has no way to recover", "A chunk can cut off the detail that matters"],
    when: "A first version, or simple questions over many documents when speed and cost matter most.",
  },
  D1_hybrid_chunks: {
    how: "Runs two searches, one by meaning and one by exact words, and merges the two rankings. The best 5 chunks go to the model.",
    pros: ["Reaches the right page more often", "Better suited to exact terms, codes and part names", "Costs about the same as basic RAG"],
    cons: ["Can bring the wrong part of the right page", "Did not score higher than basic RAG in this test"],
    when: "Documents full of exact terms, such as error codes or product names. It works best as a base for sending more context.",
  },
  D2_hybrid_pages: {
    how: "Uses the same hybrid search to find small chunks, but sends the 4 full pages they came from. The model sees tables and warnings whole.",
    pros: ["Fewest false claims in this test", "Keeps tables and warnings together", "Always one search and one model call, so it is easy to predict"],
    cons: ["More text to read, so it is slower and costs more than chunks", "Still a single search, so it sometimes gives up on tricky questions"],
    when: "Facts where a wrong answer is worse than no answer, and one search is usually enough.",
  },
  E_agent: {
    how: "The model gets two tools, search and calculate, and decides which to use and when. It can search again before it answers. A rule in the code blocks any answer given before a search.",
    pros: ["Highest score in this test", "Can split a question and search for each part", "Every step can be shown and checked"],
    cons: ["Slowest, and reads the most text", "Can choose a wrong step, such as calculating before it finds the rule", "More false claims than full pages"],
    when: "Questions with several parts or steps, when a better answer is worth the extra time and cost.",
  },
};

export function Approach({ method, title }) {
  const about = ABOUT[method.id];
  if (!about) return null; // A new method without a text yet
  return (
    <details className="about">
      <summary>{title}</summary>
      <div className="aboutBody">
        <div className="how">
          <h4>How it works</h4>
          <p>{about.how}</p>
          <h4>Measured in this project</h4>
          <p>
            Score {percent(method.score)}, false claims in {method.wrong} of {questions.length} answers,
            median {method.latency.toFixed(1)} seconds.
          </p>
        </div>
        <div>
          <h4>Pros</h4>
          <ul>{about.pros.map((x) => <li key={x}>{x}</li>)}</ul>
        </div>
        <div>
          <h4>Cons</h4>
          <ul>{about.cons.map((x) => <li key={x}>{x}</li>)}</ul>
        </div>
        <div className="how">
          <h4>When to use it</h4>
          <p>{about.when}</p>
        </div>
      </div>
    </details>
  );
}

export default function Approaches() {
  return (
    <section className="band"><div className="in">
      <h2>How each method works</h2>
      <p className="soft">Open a method to see how it works, its pros and cons, and when to use it.</p>
      <div className="abouts">
        {methods.map((m) => <Approach key={m.id} method={m} title={<><b>{m.title}</b><small>{m.note}</small></>} />)}
      </div>
    </div></section>
  );
}
