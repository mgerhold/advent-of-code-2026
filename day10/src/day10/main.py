from enum import Enum, auto
from pathlib import Path
from typing import Final, NamedTuple, Self, final

from dijkstar import Graph, find_path
from dijkstar.algorithm import NoPathError, PathInfo, single_source_shortest_paths


@final
class TileType(Enum):
    TIME_CRYSTAL = auto()
    PATH = auto()
    SHELTER = auto()


@final
class Position(NamedTuple):
    row: int
    column: int

    def to_node_id(self, map_width: int) -> int:
        return self.row * map_width + self.column

    @classmethod
    def from_node_id(cls, node_id: int, map_width: int) -> Self:
        return cls(
            row=node_id // map_width,
            column=node_id % map_width,
        )


@final
class Map:
    def __init__(
        self,
        rows: list[list[TileType]],
        start_positions: set[Position],
    ) -> None:
        self._rows: Final = rows
        self._start_positions: Final = start_positions
        self._walkable_positions: Final[set[Position]] = set()
        for row_index, row in enumerate(rows):
            for column_index, tile in enumerate(row):
                if tile not in (TileType.PATH, TileType.SHELTER):
                    continue
                position = Position(row_index, column_index)
                self._walkable_positions.add(position)
        assert all(
            start_position in self._walkable_positions
            for start_position in start_positions
        )

        self._graph: Final = Graph()
        to_inspect: Final = self._walkable_positions.copy()
        while to_inspect:
            position = to_inspect.pop()
            self._graph.add_node(
                position.to_node_id(self.width),
                {
                    neighbor_position.to_node_id(self.width): 1
                    for neighbor_position in self._get_walkable_neighbors(position)
                },
            )

    @property
    def width(self) -> int:
        return len(self._rows[0])

    @property
    def height(self) -> int:
        return len(self._rows)

    def find_paths(self) -> list[PathInfo]:
        shelter_positions: Final = {
            position
            for position in self._walkable_positions
            if self._rows[position.row][position.column] == TileType.SHELTER
        }
        result: Final[list[PathInfo]] = []
        for start_position in self._start_positions:
            found_paths: list[PathInfo] = []
            for shelter_position in shelter_positions:
                try:
                    path = find_path(
                        self._graph,
                        start_position.to_node_id(self.width),
                        shelter_position.to_node_id(self.width),
                    )
                except NoPathError:
                    continue
                found_paths.append(path)
            assert len(found_paths) == 1
            result.extend(found_paths)
        return result

    def _get_walkable_neighbors(self, position: Position) -> set[Position]:
        candidates: Final = {
            Position(row=position.row + 1, column=position.column),
            Position(row=position.row - 1, column=position.column),
            Position(row=position.row, column=position.column + 1),
            Position(row=position.row, column=position.column - 1),
        }
        return {
            candidate
            for candidate in candidates
            if candidate in self._walkable_positions
        }


def read_maps_from_file(path: Path) -> list[Map]:
    maps: Final = path.read_text().split("\n\n")
    result: Final[list[Map]] = []
    for map_ in maps:
        start_positions: set[Position] = set()
        rows: list[list[TileType]] = []
        lines = map_.splitlines()
        for line_index, line in enumerate(lines):
            row: list[TileType] = []
            for char_index, char in enumerate(line):
                position = Position(
                    row=line_index,
                    column=char_index,
                )
                match char:
                    case "#":
                        row.append(TileType.TIME_CRYSTAL)
                    case ".":
                        row.append(TileType.PATH)
                    case "@":
                        row.append(TileType.PATH)
                        start_positions.add(position)
                    case "S":
                        row.append(TileType.SHELTER)
                    case _:
                        raise ValueError
            rows.append(row)
        result.append(Map(rows, start_positions))
    return result


def main() -> None:
    maps: Final = read_maps_from_file(Path("input.txt"))
    product = 1
    for map_ in maps:
        paths = map_.find_paths()
        instructions_for_current_map = 0
        for path in paths:
            instructions_for_current_map += len(path.nodes) - 1
        product *= instructions_for_current_map

    print(product)


if __name__ == "__main__":
    main()
