"""A small grammar for distribution. No Python or symbolic expression evaluator."""

import re
from dataclasses import dataclass

MAX_FACTOR = 1_000
MAX_TERM = MAX_FACTOR**2
MAX_LENGTH = 100
_SYMBOLS = str.maketrans({"−": "-", "–": "-", "×": "*", "·": "*"})
# An omitted magnitude in -x or -(...) means one. A star needs a number.
_COEFF = r"[+-]?(?:[0-9]+\*?)?"
_PROBLEM = re.compile(rf"(?P<a>[+-]?[0-9]+\*?|[+-])\((?P<b>{_COEFF})x(?P<c>[+-][0-9]+)\)")
_X_FIRST = re.compile(rf"(?P<m>{_COEFF})x(?P<k>[+-][0-9]+)?")
_NUMBER_FIRST = re.compile(r"(?P<k>[+-]?[0-9]+)(?:(?P<m>[+-](?:[0-9]+\*?)?)x)?")


class Unsupported(ValueError):
    """The data lies outside the grammar or coefficient bounds."""


def _compact(text: str) -> str:
    if not 1 <= len(text) <= MAX_LENGTH or re.search(r"[0-9]\s+[0-9]", text):
        raise Unsupported("bad length or split digits")
    return "".join(text.translate(_SYMBOLS).split())


def _integer(token: str | None, bound: int) -> int:
    if token is None:
        return 0  # missing term
    number = token.removesuffix("*")
    if number in ("", "+", "-"):
        number += "1"
    value = int(number)
    if abs(value) > bound:
        raise Unsupported("coefficient outside bounds")
    return value


def _x_term(m: int) -> str:
    if abs(m) == 1:
        return "-x" if m < 0 else "x"
    return f"{m}*x"


@dataclass(frozen=True)
class Linear:
    coefficient: int
    constant: int

    def render(self) -> str:
        if not self.coefficient:
            return str(self.constant)
        return _x_term(self.coefficient) + (f"{self.constant:+}" if self.constant else "")


@dataclass(frozen=True)
class Distribution:
    a: int
    b: int
    c: int

    def expand(self) -> Linear:
        return Linear(self.a * self.b, self.a * self.c)

    def render(self) -> str:
        return f"{self.a}*({_x_term(self.b)}{self.c:+})"

    def tags(self) -> list[str]:
        tags = ["distributive-property"]
        if min(self.a, self.b, self.c) < 0:
            tags.append("negative-sign")
        return tags


def parse_problem(text: str) -> Distribution:
    match = _PROBLEM.fullmatch(_compact(text))
    if not match:
        raise Unsupported("expected a*(b*x+c)")
    return Distribution(*(_integer(t, MAX_FACTOR) for t in match.groups()))


def parse_answer(text: str) -> Linear:
    value = _compact(text)
    match = _X_FIRST.fullmatch(value) or _NUMBER_FIRST.fullmatch(value)
    if not match:
        raise Unsupported("expected an expanded integer answer")
    return Linear(_integer(match["m"], MAX_TERM), _integer(match["k"], MAX_TERM))
