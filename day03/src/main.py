from pathlib import Path
from typing import Final, NamedTuple, Self, final

USE_EXAMPLES = True

if USE_EXAMPLES:
    PART1_DIRECTORY = Path("examples/")
    PART2_DIRECTORY = Path("examples-part2/")
else:
    PART1_DIRECTORY = Path("input/")
    PART2_DIRECTORY = PART1_DIRECTORY


@final
class Vector(NamedTuple):
    x: int
    y: int

    def __add__(self, other: object) -> Vector:
        if not isinstance(other, Vector):
            msg: Final = f"Invalid operand type for addition (expected Vector, got {type(other)})"
            raise TypeError(msg)
        return Vector(
            x=self.x + other.x,
            y=self.y + other.y,
        )

    def __sub__(self, other: object) -> Vector:
        if not isinstance(other, Vector):
            msg: Final = f"Invalid operand type for subtraction (expected Vector, got {type(other)})"
            raise TypeError(msg)
        return Vector(
            x=self.x - other.x,
            y=self.y - other.y,
        )


@final
class Square(NamedTuple):
    top_left: Vector
    top_right: Vector
    bottom_right: Vector
    bottom_left: Vector


@final
class Map:
    def __init__(
        self,
        *,
        width: int,
        height: int,
        tree_positions: set[Vector],
    ) -> None:
        self._width: Final = width
        self._height: Final = height
        self._tree_positions: Final = tree_positions

    def count_squares(
        self,
        *,
        consider_rotated_squares: bool = False,
    ) -> int:
        num_squares_found = 0

        for position in self._tree_positions:
            for candidate in self._tree_positions:
                if Map.should_candidate_be_discarded(
                    consider_rotated_squares=consider_rotated_squares,
                    top_left=position,
                    candidate=candidate,
                ):
                    continue
                top_left = position
                top_right = candidate
                # a: vector from top_left to top_right
                a = top_right - top_left
                # b: vector top_left to bottom_left
                b = Vector(
                    x=a.y,
                    y=-a.x,
                )
                bottom_left = top_left + b
                bottom_right = bottom_left + a
                square = Square(
                    top_left=top_left,
                    top_right=top_right,
                    bottom_right=bottom_right,
                    bottom_left=bottom_left,
                )
                if self._check_square(square):
                    num_squares_found += 1
        return num_squares_found

    def _check_square(self, square: Square) -> bool:
        positions: Final = [
            square.top_left,
            square.top_right,
            square.bottom_right,
            square.bottom_left,
        ]
        return all(position in self._tree_positions for position in positions)

    @staticmethod
    def should_candidate_be_discarded(
        *,
        consider_rotated_squares: bool,
        top_left: Vector,
        candidate: Vector,
    ) -> bool:
        if consider_rotated_squares:
            return candidate.x <= top_left.x or candidate.y < top_left.y
        else:
            return candidate.x <= top_left.x or candidate.y != top_left.y

    @classmethod
    def from_file(cls, filename: Path) -> Self:
        tree_positions: Final[set[Vector]] = set()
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
                        Vector(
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
                position = Vector(x=column_index, y=line_index)
                if position in self._tree_positions:
                    result += "#"
                else:
                    result += "."
            if line_index < self._height - 1:
                result += "\n"
        return result


def main() -> None:
    for part_index, directory in enumerate((PART1_DIRECTORY, PART2_DIRECTORY)):
        print(f"============ Part {part_index + 1} ============")
        for path in directory.glob("*.txt"):
            map_ = Map.from_file(path)
            num_squares = map_.count_squares(consider_rotated_squares=part_index == 1)
            print(f"{path = }:\n{map_}\n  ⇒ {num_squares}")


if __name__ == "__main__":
    main()
