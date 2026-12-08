"""Exact comparisons for bounded, single-variable polynomial answer choices."""

import ast
from fractions import Fraction
import re

_FRACTION = re.compile(r"\\(?:d|t)?frac\{([^{}]+)\}\{([^{}]+)\}")
_SUPERSCRIPT = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+")
_SUPERSCRIPT_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def _polynomial(text):
    if len(text) > 150:
        return None
    expr = text.strip().strip("$").replace("−", "-").replace("×", "*").replace("·", "*")
    for token in (r"\left", r"\right", r"\(", r"\)", r"\,", r"\!"):
        expr = expr.replace(token, "")
    expr = expr.replace(r"\cdot", "*").replace(r"\times", "*").replace(" ", "")
    if "=" in expr:
        # Only discard a variable or derivative label. A chain can contain a false equality.
        lhs, _, rhs = expr.partition("=")
        if "=" in rhs or not re.fullmatch(r"[a-zA-Z](?:'|\^\{?\(\d{1,2}\)\}?)?", lhs):
            return None
        expr = rhs
    expr = re.sub(r"\^\{(-?\d+)\}", r"^\1", expr)
    expr = _SUPERSCRIPT.sub(lambda m: "^" + m[0].translate(_SUPERSCRIPT_DIGITS), expr)
    while _FRACTION.search(expr):
        expr = _FRACTION.sub(r"((\1)/(\2))", expr)
    if not 1 <= len(expr) <= 150 or not re.fullmatch(r"[a-zA-Z0-9.*+/()^-]+", expr):
        return None
    if re.search(r"\d[eE][+-]?\d|\d{31,}", expr):
        return None
    variables = set(re.findall(r"[a-zA-Z]", expr))
    if len(variables) > 1 or re.search(r"[A-Za-z]{2,}", expr):
        return None
    expr = re.sub(r"(?<=[0-9)])(?=[a-zA-Z(])|(?<=[a-zA-Z])(?=\()", "*", expr)
    expr = expr.replace("^", "**")
    try:
        tree = ast.parse(expr, mode="eval")
        if len(list(ast.walk(tree))) > 70:
            return None

        def evaluate(node):
            if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
                value = Fraction(ast.get_source_segment(expr, node))
                return (value,) * 9, 0
            if isinstance(node, ast.Name) and node.id in variables:
                return tuple(map(Fraction, range(9))), 1
            if isinstance(node, ast.UnaryOp):
                vals, degree = evaluate(node.operand)
                if isinstance(node.op, ast.USub):
                    return tuple(-v for v in vals), degree
                if isinstance(node.op, ast.UAdd):
                    return vals, degree
            if not isinstance(node, ast.BinOp):
                raise ValueError
            a, da = evaluate(node.left)
            b, db = evaluate(node.right)
            if isinstance(node.op, ast.Add):
                return tuple(x + y for x, y in zip(a, b)), max(da, db)
            if isinstance(node.op, ast.Sub):
                return tuple(x - y for x, y in zip(a, b)), max(da, db)
            if isinstance(node.op, ast.Mult) and da + db <= 8:
                return tuple(x * y for x, y in zip(a, b)), da + db
            if isinstance(node.op, ast.Div) and db == 0 and b[0]:
                return tuple(x / b[0] for x in a), da
            if (
                isinstance(node.op, ast.Pow)
                and db == 0
                and b[0].denominator == 1
                and 0 <= b[0] <= 8
                and da * b[0] <= 8
            ):
                if any(
                    max(abs(x.numerator).bit_length(), x.denominator.bit_length()) > 128 for x in a
                ):
                    raise ValueError
                return tuple(x ** int(b[0]) for x in a), da * int(b[0])
            raise ValueError

        values, _ = evaluate(tree.body)
    except (ValueError, SyntaxError, TypeError, OverflowError, ArithmeticError):
        return None
    # Two polynomials of degree at most eight equal at nine distinct points are identical.
    return (frozenset(variables) if len(set(values)) > 1 else frozenset(), values)


def polynomial_matches(result, choices):
    if not any(re.search(r"[0-9^+*/()-]", choice) for choice in choices):
        return None
    expected = _polynomial(result)
    if expected is None:
        return None
    options = [_polynomial(choice) for choice in choices]
    matches = [i for i, option in enumerate(options) if option == expected]
    # Two proven matches invalidate the choice set even if other options need model review.
    if len(matches) < 2 and any(option is None for option in options):
        return None
    return matches


def inline_math_choice(expression):
    notation = expression.strip().strip("$")
    if notation.startswith(r"\(") and notation.endswith(r"\)"):
        notation = notation[2:-2].strip()
    notation = notation.rsplit("=", 1)[-1].strip()
    notation = notation.replace("**", "^").replace("*", r"\cdot ")
    notation = _SUPERSCRIPT.sub(lambda m: "^" + m[0].translate(_SUPERSCRIPT_DIGITS), notation)
    notation = re.sub(r"\^(-?\d+)", r"^{\1}", notation)
    return f"${notation}$"
