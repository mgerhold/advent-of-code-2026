from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from enum import Enum, auto
from pathlib import Path
from typing import Final, NamedTuple, final, override

import portion  # type: ignore[reportMissingTypeStubs]


@final
class Environment:
    def __init__(self, input_: int) -> None:
        self.accumulator = input_


@final
class RelationalOperator(Enum):
    LESS_THAN = auto()
    GREATER_THAN = auto()

    def __str__(self) -> str:
        match self:
            case RelationalOperator.LESS_THAN:
                return "<"
            case RelationalOperator.GREATER_THAN:
                return ">"


@final
class Accumulator:
    def __str__(self) -> str:
        return "acc"


@final
class Integer(NamedTuple):
    value: int

    def __str__(self) -> str:
        return f"{self.value}"


type Operand = Accumulator | Integer


class Predicate(ABC):
    @abstractmethod
    def __call__(self, environment: Environment) -> bool: ...

    @abstractmethod
    def __str__(self) -> str: ...

    @abstractmethod
    def interval(self) -> portion.Interval:
        """All accumulator values for which the predicate holds."""


@final
class AlwaysTrue(Predicate):
    @override
    def __call__(self, environment: Environment) -> bool:
        return True

    @override
    def __str__(self) -> str:
        return ""

    @override
    def interval(self) -> portion.Interval:
        return portion.open(-portion.inf, portion.inf)


@final
class RelationalOperation(Predicate):
    def __init__(
        self,
        lhs: Operand,
        operator: RelationalOperator,
        rhs: Operand,
    ) -> None:
        self._lhs: Final = lhs
        self._operator: Final = operator
        self._rhs: Final = rhs

    @property
    def operator(self) -> RelationalOperator:
        return self._operator

    @property
    def rhs(self) -> Operand:
        return self._rhs

    def __str__(self) -> str:
        return f"if {self._lhs} {self._operator} {self._rhs}"

    @staticmethod
    def _evaluate_operand(operand: Operand, environment: Environment) -> int:
        match operand:
            case Accumulator():
                return environment.accumulator
            case Integer():
                return operand.value

    def __call__(self, environment: Environment) -> bool:
        lhs: Final = RelationalOperation._evaluate_operand(self._lhs, environment)
        rhs: Final = RelationalOperation._evaluate_operand(self._rhs, environment)
        match self._operator:
            case RelationalOperator.LESS_THAN:
                return lhs < rhs
            case RelationalOperator.GREATER_THAN:
                return lhs > rhs

    @override
    def interval(self) -> portion.Interval:
        assert isinstance(self._lhs, Accumulator)
        assert isinstance(self._rhs, Integer)
        match self._operator:
            case RelationalOperator.LESS_THAN:
                return portion.closedopen(-portion.inf, self._rhs.value)
            case RelationalOperator.GREATER_THAN:
                return portion.closedopen(self._rhs.value + 1, portion.inf)


class Instruction(ABC):
    def __init__(self, predicate: Predicate) -> None:
        self._predicate: Final = predicate

    @final
    def evaluate(self, environment: Environment) -> None:
        if self._predicate(environment):
            self._evaluate(environment)

    @property
    def predicate(self) -> Predicate:
        return self._predicate

    @abstractmethod
    def _evaluate(self, environment: Environment) -> None: ...

    @final
    def get_possible_inputs(self, outputs: portion.Interval) -> portion.Interval:
        """All accumulator values that this instruction maps into `outputs`."""
        applies: Final = self._predicate.interval()
        return (applies & self._invert(outputs)) | (~applies & outputs)

    @abstractmethod
    def _invert(self, outputs: portion.Interval) -> portion.Interval:
        """All values that the unconditional operation maps into `outputs`."""

    @classmethod
    def parse(cls, line: str) -> Instruction:
        tokens = line.split(" ")
        predicate: Predicate = AlwaysTrue()
        if len(tokens) >= 6:
            assert tokens[5] == "if"
            assert tokens[6] == "acc"
            relational_operator = tokens[7]
            predicate_rhs = int(tokens[8])
            match relational_operator:
                case "<":
                    predicate = RelationalOperation(
                        Accumulator(),
                        RelationalOperator.LESS_THAN,
                        Integer(predicate_rhs),
                    )
                case ">":
                    predicate = RelationalOperation(
                        Accumulator(),
                        RelationalOperator.GREATER_THAN,
                        Integer(predicate_rhs),
                    )
                case _:
                    raise AssertionError(
                        "unreachable: unknown relational "
                        + f"operator '{relational_operator}'"
                    )
        assert tokens[0] == "acc"
        assert tokens[1] == "="
        lhs = tokens[2]
        if lhs == "acc":
            assert tokens[3] == "+"
            rhs = int(tokens[4])
            return Add(rhs, predicate)
        assert tokens[3] == "-"
        assert tokens[4] == "acc"
        return Subtract(int(lhs), predicate)

    @abstractmethod
    def __str__(self) -> str: ...


@final
class Add(Instruction):
    def __init__(self, addend: int, predicate: Predicate) -> None:
        super().__init__(predicate)
        self._addend: Final = addend

    @property
    def addend(self) -> int:
        return self._addend

    @override
    def _evaluate(self, environment: Environment) -> None:
        environment.accumulator += self._addend

    @override
    def _invert(self, outputs: portion.Interval) -> portion.Interval:
        return outputs.apply(
            lambda atomic: atomic.replace(
                lower=lambda bound: bound - self._addend,
                upper=lambda bound: bound - self._addend,
            )
        )

    @override
    def __str__(self) -> str:
        return f"acc = acc + {self._addend} {self._predicate}"


@final
class Subtract(Instruction):
    def __init__(self, minuend: int, predicate: Predicate) -> None:
        super().__init__(predicate)
        self._minuend: Final = minuend

    @property
    def minuend(self):
        return self._minuend

    @override
    def _evaluate(self, environment: Environment) -> None:
        environment.accumulator = self._minuend - environment.accumulator

    @override
    def _invert(self, outputs: portion.Interval) -> portion.Interval:
        # Mirrors the half-open integer range `[a, b)` to `[m - b + 1, m - a + 1)`.
        def mirror(bound: int) -> int:
            # `portion`'s infinities don't support arithmetic.
            if bound == portion.inf:
                return -portion.inf
            if bound == -portion.inf:
                return portion.inf
            return self._minuend - bound + 1

        return outputs.apply(
            lambda atomic: portion.closedopen(
                mirror(atomic.upper),
                mirror(atomic.lower),
            )
        )

    @override
    def __str__(self) -> str:
        return f"acc = {self._minuend} - acc {self._predicate}"


@final
class ArithmeticOperator(Enum):
    PLUS = auto()
    MINUS = auto()

    def __str__(self) -> str:
        match self:
            case ArithmeticOperator.PLUS:
                return "+"
            case ArithmeticOperator.MINUS:
                return "-"


type Cache = dict[int, portion.Interval]


class Expression(ABC):
    def __init__(self) -> None:
        self._get_possible_inputs_cache: Final[Cache] = {}
        self._get_possible_inputs_lower_bound_cache: Final[Cache] = {}
        self._get_possible_inputs_upper_bound_cache: Final[Cache] = {}

    @abstractmethod
    def __str__(self) -> str: ...

    @final
    @staticmethod
    def _try_get_cached_value(
        key: int,
        cache: Cache,
        calculation_function: Callable[[int], portion.Interval],
    ):
        cached: Final = cache.get(key)
        if cached is not None:
            return cached
        value: Final = discretize(calculation_function(key))
        cache[key] = value
        return value

    @final
    def get_possible_inputs(self, expected_output: int) -> portion.Interval:
        return Expression._try_get_cached_value(
            expected_output,
            self._get_possible_inputs_cache,
            self._get_possible_inputs,
        )

    @abstractmethod
    def _get_possible_inputs(self, expected_output: int) -> portion.Interval: ...

    @final
    def get_possible_inputs_lower_bound(
        self,
        lower_bound: int,
    ) -> portion.Interval:
        return Expression._try_get_cached_value(
            lower_bound,
            self._get_possible_inputs_lower_bound_cache,
            self._get_possible_inputs_lower_bound,
        )

    @abstractmethod
    def _get_possible_inputs_lower_bound(
        self,
        lower_bound: int,
    ) -> portion.Interval: ...

    @final
    def get_possible_inputs_upper_bound(
        self,
        upper_bound: int,
    ) -> portion.Interval:
        return Expression._try_get_cached_value(
            upper_bound,
            self._get_possible_inputs_upper_bound_cache,
            self._get_possible_inputs_upper_bound,
        )

    @abstractmethod
    def _get_possible_inputs_upper_bound(
        self,
        upper_bound: int,
    ) -> portion.Interval: ...

    @abstractmethod
    def evaluate(self, value: int) -> int: ...


@final
class ArithmeticOperation(Expression):
    def __init__(
        self,
        lhs: Expression,
        operator: ArithmeticOperator,
        rhs: Expression,
    ) -> None:
        super().__init__()
        self._lhs: Final = lhs
        self._operator: Final = operator
        self._rhs: Final = rhs

    @override
    def evaluate(self, value: int) -> int:
        match self._operator:
            case ArithmeticOperator.PLUS:
                return self._lhs.evaluate(value) + self._rhs.evaluate(value)
            case ArithmeticOperator.MINUS:
                return self._lhs.evaluate(value) - self._rhs.evaluate(value)

    @override
    def __str__(self) -> str:
        return f"({self._lhs} {self._operator} {self._rhs})"

    @override
    def _get_possible_inputs(self, expected_output: int) -> portion.Interval:
        match self._operator:
            case ArithmeticOperator.PLUS:
                # E.g., `acc + 1`.
                # x + 1 = o
                # x = o - 1
                rhs = self._rhs
                assert isinstance(rhs, IntegerLiteral)
                return self._lhs.get_possible_inputs(expected_output - rhs.value)
            case ArithmeticOperator.MINUS:
                # E.g., `10 - acc`.
                # 10 - x = o
                # 10 - o = x
                # x = 10 - o
                lhs = self._lhs
                assert isinstance(lhs, IntegerLiteral)
                return self._rhs.get_possible_inputs(lhs.value - expected_output)

    @override
    def _get_possible_inputs_lower_bound(self, lower_bound: int) -> portion.Interval:
        match self._operator:
            case ArithmeticOperator.PLUS:
                # E.g., `acc + 1`.
                # x + 1 > l
                # x > l - 1
                rhs = self._rhs
                assert isinstance(rhs, IntegerLiteral)
                return self._lhs.get_possible_inputs_lower_bound(
                    lower_bound - rhs.value
                )
            case ArithmeticOperator.MINUS:
                # E.g., `10 - acc`.
                # 10 - x > l
                # 10 - l > x
                # x < 10 - l
                lhs = self._lhs
                assert isinstance(lhs, IntegerLiteral)
                return self._rhs.get_possible_inputs_upper_bound(
                    lhs.value - lower_bound
                )

    @override
    def _get_possible_inputs_upper_bound(self, upper_bound: int) -> portion.Interval:
        match self._operator:
            case ArithmeticOperator.PLUS:
                # E.g., `acc + 1`.
                # x + 1 < u
                # x < u - 1
                rhs = self._rhs
                assert isinstance(rhs, IntegerLiteral)
                return self._lhs.get_possible_inputs_upper_bound(
                    upper_bound - rhs.value
                )
            case ArithmeticOperator.MINUS:
                # E.g., `10 - acc`.
                # 10 - x < u
                # 10 < u + x
                # 10 - u < x
                # x > 10 - u
                lhs = self._lhs
                assert isinstance(lhs, IntegerLiteral)
                return self._rhs.get_possible_inputs_lower_bound(
                    lhs.value - upper_bound
                )


@final
class TernaryOperation(Expression):
    def __init__(
        self,
        lhs: Expression,
        operator: RelationalOperator,
        rhs: int,
        then: Expression,
        else_: Expression,
    ) -> None:
        super().__init__()
        self._lhs: Final = lhs
        self._operator: Final = operator
        self._rhs: Final = rhs
        self._then: Final = then
        self._else: Final = else_
        self._predicate_interval: Final = self._calculate_predicate_interval()

    @override
    def evaluate(self, value: int) -> int:
        if self._evaluate_predicate(value):
            return self._then.evaluate(value)
        return self._else.evaluate(value)

    def _evaluate_predicate(self, value: int) -> bool:
        match self._operator:
            case RelationalOperator.LESS_THAN:
                return self._lhs.evaluate(value) < self._rhs
            case RelationalOperator.GREATER_THAN:
                return self._lhs.evaluate(value) > self._rhs

    @override
    def __str__(self) -> str:
        return (
            f"({self._lhs} {self._operator} {self._rhs} "
            + f"? {self._then} : {self._else})"
        )

    def _calculate_predicate_interval(self) -> portion.Interval:
        """
        Creates the interval that represents all values that lead to the
        predicate being evaluated to `True`.
        """
        match self._operator:
            case RelationalOperator.LESS_THAN:
                # E.g., `acc < 460`.
                return self._lhs.get_possible_inputs_upper_bound(self._rhs)
            case RelationalOperator.GREATER_THAN:
                # E.g., `acc > 460`.
                return self._lhs.get_possible_inputs_lower_bound(self._rhs)

    @override
    def _get_possible_inputs(self, expected_output: int) -> portion.Interval:
        return (
            self._predicate_interval & self._then.get_possible_inputs(expected_output)
        ) | (
            ~self._predicate_interval & self._else.get_possible_inputs(expected_output)
        )

    @override
    def _get_possible_inputs_lower_bound(self, lower_bound: int) -> portion.Interval:
        return (
            self._predicate_interval
            & self._then.get_possible_inputs_lower_bound(lower_bound)
        ) | (
            ~self._predicate_interval
            & self._else.get_possible_inputs_lower_bound(lower_bound)
        )

    @override
    def _get_possible_inputs_upper_bound(self, upper_bound: int) -> portion.Interval:
        return (
            self._predicate_interval
            & self._then.get_possible_inputs_upper_bound(upper_bound)
        ) | (
            ~self._predicate_interval
            & self._else.get_possible_inputs_upper_bound(upper_bound)
        )


@final
class IntegerLiteral(Expression):
    def __init__(self, value: int) -> None:
        super().__init__()
        self._value: Final = value

    @override
    def evaluate(self, value: int) -> int:
        return self._value

    @property
    def value(self) -> int:
        return self._value

    @override
    def __str__(self) -> str:
        return f"{self._value}"

    @override
    def _get_possible_inputs(self, expected_output: int) -> portion.Interval:
        if self._value == expected_output:
            return portion.open(-portion.inf, portion.inf)
        return portion.empty()

    @override
    def _get_possible_inputs_lower_bound(self, lower_bound: int) -> portion.Interval:
        if self._value > lower_bound:
            return portion.open(-portion.inf, portion.inf)
        return portion.empty()

    @override
    def _get_possible_inputs_upper_bound(self, upper_bound: int) -> portion.Interval:
        if self._value < upper_bound:
            return portion.open(-portion.inf, portion.inf)
        return portion.empty()


@final
class Variable(Expression):
    @override
    def evaluate(self, value: int) -> int:
        return value

    @override
    def __str__(self) -> str:
        return "acc"

    @override
    def _get_possible_inputs(self, expected_output: int) -> portion.Interval:
        return portion.singleton(expected_output)

    @override
    def _get_possible_inputs_lower_bound(self, lower_bound: int) -> portion.Interval:
        return portion.open(lower_bound, portion.inf)

    @override
    def _get_possible_inputs_upper_bound(self, upper_bound: int) -> portion.Interval:
        return portion.open(-portion.inf, upper_bound)


def parse_instructions(lines: list[str]) -> list[Instruction]:
    return [Instruction.parse(line) for line in lines]


def parse_expression(instructions: list[Instruction]) -> Expression:
    expression: Expression = Variable()
    for instruction in instructions:
        match instruction:
            case Add():
                new_expression = ArithmeticOperation(
                    expression,
                    ArithmeticOperator.PLUS,
                    IntegerLiteral(instruction.addend),
                )
            case Subtract():
                new_expression = ArithmeticOperation(
                    IntegerLiteral(instruction.minuend),
                    ArithmeticOperator.MINUS,
                    expression,
                )
            case _:
                msg = f"Unknown instruction type {type(instruction)}"
                raise AssertionError(msg)
        predicate = instruction.predicate
        if isinstance(predicate, RelationalOperation):
            rhs = predicate.rhs
            assert isinstance(rhs, Integer), (
                f"Expected {rhs} to be of type integer, got {type(rhs)}"
            )
            new_expression = TernaryOperation(
                expression,
                predicate.operator,
                rhs.value,
                new_expression,
                expression,
            )
        expression = new_expression
    return expression


def discretize(i: portion.Interval, incr=1):
    first_step = lambda s: (
        portion.OPEN,
        (s.lower - incr if s.left is portion.CLOSED else s.lower),
        (s.upper + incr if s.right is portion.CLOSED else s.upper),
        portion.OPEN,
    )
    second_step = lambda s: (
        portion.CLOSED,
        (
            s.lower + incr
            if s.left is portion.OPEN and s.lower != -portion.inf
            else s.lower
        ),
        (
            s.upper - incr
            if s.right is portion.OPEN and s.upper != portion.inf
            else s.upper
        ),
        portion.CLOSED,
    )
    return i.apply(first_step).apply(second_step)


def main() -> None:
    path: Final = Path("input.txt")
    environment: Final = Environment(412)
    with path.open() as file:
        for line in file:
            instruction = Instruction.parse(line.strip())
            print(f"{instruction}")
            instruction.evaluate(environment)
    print(f"Result: {environment.accumulator}")

    lines: Final = [
        line for line in path.read_text().splitlines() if not line.startswith("//")
    ]
    num_lines_to_consider: Final = len(lines)
    environment.accumulator = 2385
    instructions: Final = parse_instructions(lines[:num_lines_to_consider])

    start: Final = time.monotonic()
    # Integer sets are represented as half-open intervals `[a, b)` so that
    # neighboring ranges like `[1, 2)` and `[2, 3)` merge automatically.
    possible_inputs = portion.closedopen(2026, 2027)
    for instruction in reversed(instructions):
        possible_inputs = instruction.get_possible_inputs(possible_inputs)
    end: Final = time.monotonic()
    print(f"calculation finished after {float(end - start):} s")
    num_inputs: Final = sum(atomic.upper - atomic.lower for atomic in possible_inputs)
    print(f"{len(possible_inputs) = }")
    print(f"{num_inputs = }")

    # Enumerating every input is infeasible, so only the ends of each range
    # are checked.
    for atomic in possible_inputs:
        for input_ in (atomic.lower, atomic.upper - 1):
            environment.accumulator = input_
            for instruction in instructions:
                instruction.evaluate(environment)
            assert environment.accumulator == 2026



if __name__ == "__main__":
    main()
