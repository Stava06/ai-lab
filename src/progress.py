"""Let the code report what it is doing right now, for the live page."""
from contextlib import contextmanager
from contextvars import ContextVar

# Nobody listens during an experiment, so reporting does nothing there
_listener = ContextVar("listener", default=None)


def report(text: str):
    if callback := _listener.get():
        callback(text)


@contextmanager
def listen(callback):
    token = _listener.set(callback)
    try:
        yield
    finally:
        _listener.reset(token)
