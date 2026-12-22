"""Serve the built frontend and run live comparisons. Only for this computer."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

import live

PORT = 8000
SITE = Path("frontend/dist")  # Created by "npm run build"
ALLOWED_HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
MAX_QUESTION = 500
MAX_BODY = 50_000
# One model run at a time, so two runs never slow each other down
model_lock = Lock()


def read_question(body: dict) -> str:
    question = str(body.get("question", "")).strip()
    if not 0 < len(question) <= MAX_QUESTION:
        raise ValueError(f"The question must have 1 to {MAX_QUESTION} characters")
    return question


def read_strategy(body: dict) -> str:
    if body.get("strategy") not in live.STRATEGIES:
        raise ValueError("Unknown method")
    return body["strategy"]


def api_prepare(body: dict) -> dict:
    with model_lock:
        return live.prepare(read_strategy(body))


def api_grade(body: dict) -> dict:
    answers = [str(a) for a in body["answers"]]
    if len(answers) != 2:
        raise ValueError("Two answers are needed")
    return live.grade(read_question(body), answers, body.get("pages", []))


ROUTES = {"/api/prepare": api_prepare, "/api/grade": api_grade}


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        # Other websites must not be able to use this server (grading costs money)
        is_json = self.headers.get("Content-Type") == "application/json"
        if self.headers.get("Host") not in ALLOWED_HOSTS or not is_json:
            return self.reply(403, {"error": "Not allowed"})
        if self.path not in ROUTES and self.path != "/api/ask":
            return self.reply(404, {"error": "Not found"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                raise ValueError("The request is too big")
            body = json.loads(self.rfile.read(size))
            if self.path == "/api/ask":
                self.stream_answer(read_strategy(body), read_question(body))
            else:
                self.reply(200, ROUTES[self.path](body))
        except (ValueError, KeyError, TypeError) as e:
            self.reply(400, {"error": str(e)})
        except Exception as e:
            # Show the problem on the page instead of failing silently
            print(f"Error in {self.path}: {e!r}")
            self.reply(500, {"error": str(e) or type(e).__name__})

    def stream_answer(self, strategy: str, question: str):
        # One JSON line per step, sent right away, and the result at the end
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.end_headers()

        def send(data: dict):
            self.wfile.write(json.dumps(data, ensure_ascii=False).encode() + b"\n")
            self.wfile.flush()

        try:
            with model_lock:
                result = live.run_strategy(
                    strategy, question,
                    on_step=lambda text, seconds: send({"step": text, "seconds": seconds}))
            send({"result": result})
        except (BrokenPipeError, ConnectionResetError):
            print("The page was closed before the answer was ready")
        except Exception as e:
            # The response already started, so the error goes in the stream
            print(f"Error in {strategy}: {e!r}")
            send({"error": str(e) or type(e).__name__})

    def reply(self, status: int, data: dict):
        payload = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def end_headers(self):
        # Always load the newest files while developing
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    if not SITE.exists():
        raise SystemExit("Build the frontend first: cd frontend && npm install && npm run build")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Handler, directory=SITE))
    print(f"Open http://localhost:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped")
