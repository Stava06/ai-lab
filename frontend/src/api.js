// All calls to src/server.py
async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  // Without the Python server there is no JSON answer
  const data = await response.json().catch(() => ({ error: "Start the server with: python src/server.py" }));
  if (!response.ok) throw new Error(data.error);
  return data;
}

export const prepare = (strategy) => post("/api/prepare", { strategy });

// The answer arrives as lines of JSON: steps first, the result last
export async function ask(strategy, question, onStep) {
  const response = await fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ strategy, question }),
  });
  if (!response.ok) throw new Error((await response.json()).error);

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let text = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) throw new Error("The server stopped before the answer was ready");
    text += value;
    const lines = text.split("\n");
    text = lines.pop(); // The last line may still be incomplete
    for (const line of lines) {
      const message = JSON.parse(line);
      if (message.error) throw new Error(message.error);
      if (message.result) return message.result;
      onStep(message);
    }
  }
}

export const grade = (question, answers, pages) => post("/api/grade", { question, answers, pages });
