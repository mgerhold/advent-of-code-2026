from collections.abc import Collection
from enum import Enum, auto
from pathlib import Path
from typing import Final, Self, final


@final
class TileType(Enum):
    OBSTRUCTION = "#"
    DAMAGED = "."
    VERTICAL = "|"
    HORIZONTAL = "-"
    BELOW_TO_RIGHT = "F"
    BELOW_TO_LEFT = "7"
    ABOVE_TO_RIGHT = "L"
    ABOVE_TO_LEFT = "J"

    def __str__(self) -> str:
        match self:
            case TileType.OBSTRUCTION:
                return "#"
            case TileType.DAMAGED:
                return "."
            case TileType.VERTICAL:
                return "|"
            case TileType.HORIZONTAL:
                return "-"
            case TileType.BELOW_TO_RIGHT:
                return "F"
            case TileType.BELOW_TO_LEFT:
                return "7"
            case TileType.ABOVE_TO_RIGHT:
                return "L"
            case TileType.ABOVE_TO_LEFT:
                return "J"

    @property
    def base_print_time(self) -> int:
        match self:
            case TileType.OBSTRUCTION | TileType.DAMAGED:
                return 0
            case TileType.VERTICAL:
                return 2
            case TileType.HORIZONTAL:
                return 3
            case TileType.BELOW_TO_RIGHT:
                return 5
            case TileType.BELOW_TO_LEFT:
                return 7
            case TileType.ABOVE_TO_RIGHT:
                return 11
            case TileType.ABOVE_TO_LEFT:
                return 13


@final
class Direction(Enum):
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()


@final
class Map:
    def __init__(self, tiles: list[list[TileType]]) -> None:
        self._tiles: Final = tiles

    @classmethod
    def from_file(cls, path: Path) -> Self:
        tiles: Final[list[list[TileType]]] = []
        with path.open() as file:
            for line in file:
                if not line:
                    continue
                tiles.append([TileType(char) for char in line.strip()])
        assert all(len(row) == len(tiles[0]) for row in tiles)
        return cls(tiles)

    def resolve(self) -> None:
        while self._step():
            pass

    def calculate_print_time(self) -> int:
        print_time = 0
        for row_index in range(self.height):
            for column_index in range(self.width):
                tile = self._tiles[row_index][column_index]
                position_factor = row_index + 1 + 1000 * column_index
                print_time += position_factor * tile.base_print_time
        return print_time

    def _step(self) -> bool:
        changed = False
        for row_index in range(self.height):
            for column_index in range(self.width):
                tile = self._tiles[row_index][column_index]
                if tile != TileType.DAMAGED:
                    continue
                neighbors = self._collect_connectable_neighbors(
                    row_index=row_index,
                    column_index=column_index,
                )
                if len(neighbors) == 2:
                    self._tiles[row_index][column_index] = Map._tile_to_connect(
                        neighbors
                    )
                    changed = True
        return changed

    def _collect_connectable_neighbors(
        self,
        row_index: int,
        column_index: int,
    ) -> set[Direction]:
        assert self._tiles[row_index][column_index] == TileType.DAMAGED
        neighbors: Final[set[Direction]] = set()
        if row_index > 0:
            up_neighbor = self._tiles[row_index - 1][column_index]
            if up_neighbor in (
                TileType.VERTICAL,
                TileType.BELOW_TO_RIGHT,
                TileType.BELOW_TO_LEFT,
            ):
                neighbors.add(Direction.UP)
        if column_index > 0:
            left_neighbor = self._tiles[row_index][column_index - 1]
            if left_neighbor in (
                TileType.HORIZONTAL,
                TileType.BELOW_TO_RIGHT,
                TileType.ABOVE_TO_RIGHT,
            ):
                neighbors.add(Direction.LEFT)
        if column_index < self.width - 1:
            right_neighbor = self._tiles[row_index][column_index + 1]
            if right_neighbor in (
                TileType.HORIZONTAL,
                TileType.BELOW_TO_LEFT,
                TileType.ABOVE_TO_LEFT,
            ):
                neighbors.add(Direction.RIGHT)
        if row_index < self.height - 1:
            down_neighbor = self._tiles[row_index + 1][column_index]
            if down_neighbor in (
                TileType.VERTICAL,
                TileType.ABOVE_TO_LEFT,
                TileType.ABOVE_TO_RIGHT,
            ):
                neighbors.add(Direction.DOWN)

        assert len(neighbors) <= 2

        if len(neighbors) == 2:
            return neighbors

        if row_index > 0:
            up_neighbor = self._tiles[row_index - 1][column_index]
            if up_neighbor == TileType.DAMAGED:
                neighbors.add(Direction.UP)
        if column_index > 0:
            left_neighbor = self._tiles[row_index][column_index - 1]
            if left_neighbor == TileType.DAMAGED:
                neighbors.add(Direction.LEFT)
        if column_index < self.width - 1:
            right_neighbor = self._tiles[row_index][column_index + 1]
            if right_neighbor == TileType.DAMAGED:
                neighbors.add(Direction.RIGHT)
        if row_index < self.height - 1:
            down_neighbor = self._tiles[row_index + 1][column_index]
            if down_neighbor == TileType.DAMAGED:
                neighbors.add(Direction.DOWN)

        return neighbors

    @staticmethod
    def _tile_to_connect(directions: Collection[Direction]) -> TileType:
        if len(directions) != 2:
            raise ValueError
        if directions == {Direction.UP, Direction.DOWN}:
            return TileType.VERTICAL
        if directions == {Direction.LEFT, Direction.RIGHT}:
            return TileType.HORIZONTAL
        if directions == {Direction.DOWN, Direction.RIGHT}:
            return TileType.BELOW_TO_RIGHT
        if directions == {Direction.DOWN, Direction.LEFT}:
            return TileType.BELOW_TO_LEFT
        if directions == {Direction.UP, Direction.RIGHT}:
            return TileType.ABOVE_TO_RIGHT
        assert directions == {Direction.UP, Direction.LEFT}
        return TileType.ABOVE_TO_LEFT

    @property
    def width(self) -> int:
        return len(self._tiles[0])

    @property
    def height(self) -> int:
        return len(self._tiles)

    def __str__(self) -> str:
        result = ""
        for row in self._tiles:
            result += f"{''.join(str(tile_type) for tile_type in row)}\n"
        return result


def main() -> None:
    run_examples = False
    if run_examples:
        for path in Path("examples").glob("example*.txt"):
            map_ = Map.from_file(path)
            print(f"{path}:\n{map_}")
            map_.resolve()
            print(f"{path}:\n{map_}")

            test_file = path.parent / path.name.replace("example", "expected")
            expected_text = test_file.read_text()
            assert str(map_) in expected_text
            expected_time = int(expected_text.splitlines()[-1])
            actual_time = map_.calculate_print_time()
            print(f"{expected_time = }, {actual_time = }")
            assert actual_time == expected_time
    else:
        map_ = Map.from_file(Path("input.txt"))
        map_.resolve()
        print_time = map_.calculate_print_time()
        print(f"{print_time = }")


if __name__ == "__main__":
    main()
