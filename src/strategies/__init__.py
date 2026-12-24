"""All strategies, in the order they are compared."""
from strategies import (agent, agent_checker, basic_rag, cascade, full_context, hybrid_pages, hybrid_rag, no_context)

ALL = [no_context, full_context, basic_rag, hybrid_rag, hybrid_pages, agent, agent_checker, cascade]