"""Tools the agent can choose to use."""
import ast
import operator

from page_search import find_pages

OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub,
             ast.Mult: operator.mul, ast.Div: operator.truediv}


def search_manual(query: str) -> str:
    """Search the owner's manual. Returns the best matching pages.

    Args:
        query: What to look for, for example "towing capacity"
    """
    return find_pages(query)[1]


def calculate(expression: str) -> str:
    """Calculate a math expression. Use it for every calculation.

    Args:
        expression: Numbers with + - * / and parentheses, for example "3 * 180"
    """
    def evaluate(node):
        # Allow only numbers and basic math, never run arbitrary code
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.left), evaluate(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -evaluate(node.operand)
        raise ValueError("Only numbers and + - * / are allowed")

    return str(round(evaluate(ast.parse(expression, mode="eval").body), 4))


TOOLS = {"search_manual": search_manual, "calculate": calculate}