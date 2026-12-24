// data.json is created by src/export_frontend.py
import data from "./data.json";

export const { methods, questions, holdout } = data;
export const findMethod = (id) => methods.find((m) => m.id === id);
export const percent = (x) => Math.round(x * 100) + "%";

// Symbol and label for each grade
export const VERDICTS = {
  correct: ["✓", "Correct"],
  partial: ["½", "Partly correct"],
  none: ["–", "No useful answer"],
  wrong: ["✕", "Contains a false claim"],
};

export const TYPES = {
  simple: "One fact",
  multi_section: "Two facts from different places",
  calculation: "Needs a calculation",
  trap: "Trap: the obvious answer is wrong",
  unanswerable: "Not in the manual",
};
