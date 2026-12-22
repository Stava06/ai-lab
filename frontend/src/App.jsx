import Approaches from "./components/Approaches.jsx";
import Board from "./components/Board.jsx";
import { Findings, Limits } from "./components/Findings.jsx";
import Live from "./components/Live.jsx";
import { Costs, Header } from "./components/Summary.jsx";

export default function App() {
  return (
    <>
      <Header />
      <Live />
      <Approaches />
      <Costs />
      <Board />
      <Findings />
      <Limits />
    </>
  );
}
