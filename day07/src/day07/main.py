from collections.abc import Sequence
from pathlib import Path
from typing import Final, NamedTuple, final

import sympy  # type: ignore[reportUnknownVariableType]
from sympy import Symbol, linsolve

# A = (10606,13707)
# B = A + (17,-161)
# Shovel = 0.5 * (F + C)


@final
class Position(NamedTuple):
    name: str
    x: int
    y: int


@final
class Offset(NamedTuple):
    name: str
    pivot: str
    dx: int
    dy: int


@final
class Middle(NamedTuple):
    name: str
    first: str
    second: str


type Info = Position | Offset | Middle


def parse_info(line: str) -> Info:
    if " is at " in line:
        point, position = line.split(" is at ")
        x, y = [int(value) for value in position.split(",")]
        return Position(name=point, x=x, y=y)

    if " from " in line:
        point, rest = line.split(" is ")
        offset, pivot = rest.split(" from ")
        dx, dy = [int(value) for value in offset.split(",")]
        return Offset(name=point, pivot=pivot, dx=dx, dy=dy)

    if " is between " in line:
        point, rest = line.split(" is between ")
        first, second = rest.split(" and ")
        return Middle(name=point, first=first, second=second)

    raise RuntimeError(f"Invalid line {line}.")


def gather_names(info_sequence: Sequence[Info]) -> set[str]:
    names: Final[set[str]] = set()
    for info in info_sequence:
        match info:
            case Position():
                names.add(info.name)
            case Offset():
                names.add(info.name)
                names.add(info.pivot)
            case Middle():
                names.add(info.name)
                names.add(info.first)
                names.add(info.second)
    return names


def main() -> None:
    with Path("input.txt").open() as file:
        info_list: Final = [parse_info(line.strip()) for line in file]
    names: Final = gather_names(info_list)
    symbols_by_name: Final[dict[str, Symbol]] = {}
    for name in names:
        x_name, y_name = f"{name}_x", f"{name}_y"
        symbols_by_name[x_name] = Symbol(x_name)
        symbols_by_name[y_name] = Symbol(y_name)

    print(symbols_by_name)

    equations: Final[list[object]] = []
    for info in info_list:
        match info:
            case Position():
                equations.append(sympy.Eq(symbols_by_name[f"{info.name}_x"], info.x))
                equations.append(sympy.Eq(symbols_by_name[f"{info.name}_y"], info.y))
            case Offset():
                equations.append(
                    sympy.Eq(
                        symbols_by_name[f"{info.pivot}_x"]
                        + info.dx
                        - symbols_by_name[f"{info.name}_x"],
                        0,
                    )
                )
                equations.append(
                    sympy.Eq(
                        symbols_by_name[f"{info.pivot}_y"]
                        + info.dy
                        - symbols_by_name[f"{info.name}_y"],
                        0,
                    )
                )
            case Middle():
                equations.append(
                    sympy.Eq(
                        (
                            symbols_by_name[f"{info.first}_x"]
                            + symbols_by_name[f"{info.second}_x"]
                        )
                        / 2
                        - symbols_by_name[f"{info.name}_x"],
                        0,
                    )
                )
                equations.append(
                    sympy.Eq(
                        (
                            symbols_by_name[f"{info.first}_y"]
                            + symbols_by_name[f"{info.second}_y"]
                        )
                        / 2
                        - symbols_by_name[f"{info.name}_y"],
                        0,
                    )
                )

    print("Equations:")
    for equation in equations:
        print(f"  {equation}")
    all_symbols = list(symbols_by_name.values())
    solution = linsolve(
        equations,
        all_symbols,
    )
    solutions_by_symbol = {}
    for symbol, sol in zip(all_symbols, next(iter(solution))):
        solutions_by_symbol[symbol] = sol

    print(
        f"{solutions_by_symbol[symbols_by_name['SHOVEL_x']]},"
        + f"{solutions_by_symbol[symbols_by_name['SHOVEL_y']]}",
    )


if __name__ == "__main__":
    main()
