from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum, auto
from pathlib import Path
from typing import Final, NamedTuple, final, override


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


@final
class AlwaysTrue(Predicate):
    @override
    def __call__(self, environment: Environment) -> bool:
        return True

    @override
    def __str__(self) -> str:
        return ""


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


class Instruction(ABC):
    def __init__(self, predicate: Predicate) -> None:
        self._predicate: Final = predicate

    @final
    def evaluate(self, environment: Environment) -> None:
        if self._predicate(environment):
            self._evaluate(environment)

    @abstractmethod
    def _evaluate(self, environment: Environment) -> None: ...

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

    @override
    def _evaluate(self, environment: Environment) -> None:
        environment.accumulator += self._addend

    @override
    def __str__(self) -> str:
        return f"acc = acc + {self._addend} {self._predicate}"


@final
class Subtract(Instruction):
    def __init__(self, minuend: int, predicate: Predicate) -> None:
        super().__init__(predicate)
        self._minuend: Final = minuend

    @override
    def _evaluate(self, environment: Environment) -> None:
        environment.accumulator = self._minuend - environment.accumulator

    @override
    def __str__(self) -> str:
        return f"acc = {self._minuend} - acc {self._predicate}"


def main() -> None:
    path: Final = Path("input.txt")
    environment: Final = Environment(2026)
    with path.open() as file:
        for line in file:
            instruction = Instruction.parse(line.strip())
            print(f"{instruction}")
            instruction.evaluate(environment)
    print(f"Result: {environment.accumulator}")


if __name__ == "__main__":
    main()
