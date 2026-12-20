import random
from typing import Final

import portion
import pytest
from portion import Interval

from day11.main import (
    ArithmeticOperation,
    ArithmeticOperator,
    Environment,
    Expression,
    IntegerLiteral,
    RelationalOperator,
    TernaryOperation,
    Variable,
    parse_expression,
    parse_instructions,
)

ANY_NUMBER = portion.open(-portion.inf, portion.inf)
NO_NUMBER = portion.empty()


def number(value: int) -> Interval:
    return portion.singleton(value)


@pytest.mark.parametrize(("value",), [(1,), (2,), (-4,), (100,), (1000,), (42,)])
def test_integer_literal_expression_evaluates_to_value(value: int) -> None:
    assert IntegerLiteral(42).evaluate(value) == 42


@pytest.mark.parametrize(
    ("value", "expected_output", "expected_inputs"),
    [
        (42, 42, ANY_NUMBER),
        (42, 43, NO_NUMBER),
    ],
)
def test_integer_literal_correctly_finds_possible_inputs(
    value: int,
    expected_output: int,
    expected_inputs: Interval,
) -> None:
    assert (
        IntegerLiteral(value)._get_possible_inputs(expected_output) == expected_inputs
    )


@pytest.mark.parametrize(
    (
        "operator",
        "rhs",
        "then_expression",
        "else_expression",
        "value",
        "expected_result",
    ),
    [
        (
            RelationalOperator.LESS_THAN,
            42,
            IntegerLiteral(43),
            IntegerLiteral(44),
            40,
            43,
        ),
        (
            RelationalOperator.LESS_THAN,
            42,
            IntegerLiteral(43),
            IntegerLiteral(44),
            41,
            43,
        ),
        (
            RelationalOperator.LESS_THAN,
            42,
            IntegerLiteral(43),
            IntegerLiteral(44),
            42,
            44,
        ),
        (
            RelationalOperator.LESS_THAN,
            42,
            IntegerLiteral(43),
            IntegerLiteral(44),
            43,
            44,
        ),
    ],
)
def test_ternary_operation_evaluates_correctly(
    operator: RelationalOperator,
    rhs: int,
    then_expression: Expression,
    else_expression: Expression,
    value: int,
    expected_result: int,
) -> None:
    assert (
        TernaryOperation(
            Variable(),
            operator,
            rhs,
            then_expression,
            else_expression,
        ).evaluate(value)
        == expected_result
    )


@pytest.mark.parametrize(
    (
        "operator",
        "rhs",
        "then_expression",
        "else_expression",
        "expected_output",
        "expected_interval",
    ),
    [
        pytest.param(
            RelationalOperator.LESS_THAN,
            42,
            IntegerLiteral(43),
            IntegerLiteral(44),
            100,
            NO_NUMBER,
            id="(acc < 42) ? 43 : 44 == 100 (unsolvable)",
        ),
        pytest.param(
            RelationalOperator.LESS_THAN,
            42,
            IntegerLiteral(43),
            Variable(),
            100,
            number(100),
            id="(acc < 42) ? 43 : acc == 100",
        ),
        pytest.param(
            RelationalOperator.LESS_THAN,
            42,
            Variable(),
            Variable(),
            100,
            number(100),
            id="(acc < 42) ? acc : acc == 100",
        ),
    ],
)
def test_ternary_operation_correctly_finds_possible_inputs(
    operator: RelationalOperator,
    rhs: int,
    then_expression: Expression,
    else_expression: Expression,
    expected_output: int,
    expected_interval: Interval,
) -> None:
    assert (
        TernaryOperation(
            Variable(),
            operator,
            rhs,
            then_expression,
            else_expression,
        )._get_possible_inputs(expected_output)
        == expected_interval
    )


@pytest.mark.parametrize(
    (
        "lhs",
        "operator",
        "rhs",
        "value",
        "expected_result",
    ),
    [
        (IntegerLiteral(1), ArithmeticOperator.PLUS, IntegerLiteral(1), 42, 2),
        (IntegerLiteral(1), ArithmeticOperator.PLUS, Variable(), 42, 43),
        (Variable(), ArithmeticOperator.PLUS, IntegerLiteral(1), 42, 43),
    ],
)
def test_arithmetic_operation_evaluates_correctly(
    lhs: Expression,
    operator: ArithmeticOperator,
    rhs: Expression,
    value: int,
    expected_result: int,
) -> None:
    assert ArithmeticOperation(lhs, operator, rhs).evaluate(value) == expected_result


@pytest.mark.parametrize(
    ("lhs", "operator", "rhs", "expected_output", "expected_interval"),
    [
        (Variable(), ArithmeticOperator.PLUS, IntegerLiteral(48), 50, number(2)),
        (IntegerLiteral(10), ArithmeticOperator.MINUS, Variable(), 8, number(2)),
    ],
)
def test_arithmetic_operation_correctly_finds_possible_inputs(
    lhs: Expression,
    operator: ArithmeticOperator,
    rhs: Expression,
    expected_output: int,
    expected_interval: Interval,
) -> None:
    assert (
        ArithmeticOperation(lhs, operator, rhs)._get_possible_inputs(expected_output)
        == expected_interval
    )


@pytest.mark.parametrize(
    ("expression", "expected_interval"),
    [
        (
            ArithmeticOperation(
                Variable(), ArithmeticOperator.PLUS, IntegerLiteral(-359)
            ),
            number(2385),
        ),
        (
            TernaryOperation(
                Variable(),
                RelationalOperator.LESS_THAN,
                2385,
                ArithmeticOperation(
                    IntegerLiteral(4769),
                    ArithmeticOperator.MINUS,
                    ArithmeticOperation(
                        Variable(), ArithmeticOperator.PLUS, IntegerLiteral(-359)
                    ),
                ),
                ArithmeticOperation(
                    Variable(), ArithmeticOperator.PLUS, IntegerLiteral(-359)
                ),
            ),
            number(2385),
        ),
    ],
)
def test_real_cases(expression: Expression, expected_interval: Interval) -> None:
    assert expression._get_possible_inputs(2026) == expected_interval


@pytest.fixture
def random_input() -> int:
    return random.randint(0, 10000)


@pytest.mark.parametrize("n_times", range(100))
def test_random_inputs(n_times: range, random_input) -> None:
    lines: Final = [
        "acc = acc + 48 if acc < 460",
        "acc = 1538 - acc",
        "acc = 2109 - acc if acc > 1055",
        "acc = acc + 513",
        "acc = acc + -8 if acc > 1554",
        "acc = 3937 - acc",
        "acc = 4773 - acc if acc > 2385",
        "acc = acc + 1 if acc > 2380",
        "acc = 4765 - acc if acc < 2382",
        "acc = acc + -1 if acc < 2384",
        "acc = 4769 - acc if acc < 2385",
        "acc = acc + -359",
    ]
    instructions: Final = parse_instructions(lines)
    expression: Final = parse_expression(instructions)

    environment = Environment(random_input)
    for instruction in instructions:
        instruction.evaluate(environment)
    assert expression.evaluate(random_input) == environment.accumulator

    assert random_input in expression._get_possible_inputs(environment.accumulator)
