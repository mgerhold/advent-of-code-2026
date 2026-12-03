from pathlib import Path
from typing import Final, NamedTuple, Self, final

DIRECTORY = Path("input/")


@final
class Position(NamedTuple):
    x: int
    y: int


@final
class Square(NamedTuple):
    top_left: Position
    width: int
    height: int


@final
class Map:
    def __init__(
        self,
        *,
        width: int,
        height: int,
        tree_positions: set[Position],
    ) -> None:
        self._width: Final = width
        self._height: Final = height
        self._tree_positions: Final = tree_positions

    def count_squares(self) -> int:
        num_squares_found = 0
        for position in self._tree_positions:
            for candidate in self._tree_positions:
                if candidate.x <= position.x or candidate.y != position.y:
                    continue
                top_left = position
                width = candidate.x - position.x
                height = width
                y = position.y + height
                if y >= self._height:
                    continue
                square = Square(
                    top_left=top_left,
                    width=width,
                    height=height,
                )
                if self._check_square(square):
                    num_squares_found += 1
        return num_squares_found

    def _check_square(self, square: Square) -> bool:
        positions: Final = [
            square.top_left,
            Position(
                square.top_left.x + square.width,
                square.top_left.y,
            ),
            Position(
                square.top_left.x + square.width,
                square.top_left.y + square.height,
            ),
            Position(
                square.top_left.x,
                square.top_left.y + square.height,
            ),
        ]
        return all(position in self._tree_positions for position in positions)

    @classmethod
    def from_file(cls, filename: Path) -> Self:
        tree_positions: Final[set[Position]] = set()
        height = 0
        width = 0
        for line_index, line in enumerate(filename.open()):
            line = line.strip()
            if not line:
                continue
            height += 1
            if width == 0:
                width = len(line)
            else:
                assert width == len(line)
            for column_index, char in enumerate(line):
                if char == "#":
                    tree_positions.add(
                        Position(
                            x=column_index,
                            y=line_index,
                        )
                    )
        return cls(
            width=width,
            height=height,
            tree_positions=tree_positions,
        )

    def __str__(self) -> str:
        result = ""
        for line_index in range(self._height):
            for column_index in range(self._width):
                position = Position(x=column_index, y=line_index)
                if position in self._tree_positions:
                    result += "#"
                else:
                    result += "."
            if line_index < self._height - 1:
                result += "\n"
        return result


def main() -> None:
    for path in DIRECTORY.glob("*.txt"):
        map_ = Map.from_file(path)
        num_squares = map_.count_squares()
        print(f"{path = }:\n{map_}\n  ⇒ {num_squares}")


if __name__ == "__main__":
    main()
