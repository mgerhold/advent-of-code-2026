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

    def is_walkable(self) -> bool:
        match self:
            case TileType.TIME_CRYSTAL:
                return False
            case TileType.PATH | TileType.SHELTER:
                return True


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
class MapState(NamedTuple):
    robot_positions: tuple[Position, ...]


@final
class Direction(Enum):
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()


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

        self._shelter_positions_by_start_position: Final = {
            start_position: self._find_shelter_position(start_position)
            for start_position in start_positions
        }

    def get_initial_state(self) -> MapState:
        return MapState(tuple(self._start_positions))

    def get_next_state(
        self,
        current_state: MapState,
        direction: Direction,
    ) -> MapState:
        return MapState(
            tuple(
                self._move_robot(robot_position, direction)
                for robot_position in current_state.robot_positions
            )
        )

    def are_all_robots_in_shelters(self, map_state: MapState) -> bool:
        return all(
            self._rows[robot_position.row][robot_position.column] == TileType.SHELTER
            for robot_position in map_state.robot_positions
        )

    def rate_state(self, map_state: MapState) -> float:
        return sum(
            (robot_position.row - shelter_position.row) ** 2
            + (robot_position.column - shelter_position.column)
            for robot_position, shelter_position in zip(
                map_state.robot_positions,
                self._shelter_positions_by_start_position.values(),
                strict=True,
            )
        )

    def _move_robot(self, position: Position, direction: Direction) -> Position:
        match direction:
            case Direction.UP:
                target_position = Position(position.row - 1, position.column)
            case Direction.DOWN:
                target_position = Position(position.row + 1, position.column)
            case Direction.LEFT:
                target_position = Position(position.row, position.column - 1)
            case Direction.RIGHT:
                target_position = Position(position.row, position.column + 1)
        if self._is_walkable(target_position):
            return target_position
        return position

    def _is_walkable(self, position: Position) -> bool:
        return self._rows[position.row][position.column].is_walkable()

    def _find_shelter_position(self, start_position: Position) -> Position:
        for column_index in range(start_position.column, self.width):
            for row_index in range(start_position.row, self.height):
                if self._rows[row_index][column_index] == TileType.SHELTER:
                    return Position(
                        row=row_index,
                        column=column_index,
                    )
        msg: Final = (
            "Unable to find shelter position belonging "
            + f"to start position {start_position}"
        )
        raise ValueError(msg)

    @property
    def width(self) -> int:
        return len(self._rows[0])

    @property
    def height(self) -> int:
        return len(self._rows)

    def find_paths(self) -> list[PathInfo]:
        return [
            find_path(
                self._graph,
                start_position.to_node_id(self.width),
                shelter_position.to_node_id(self.width),
            )
            for (
                start_position,
                shelter_position,
            ) in self._shelter_positions_by_start_position.items()
        ]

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


def solve_part2(map_: Map) -> int:
    initial_state: Final = map_.get_initial_state()
    seen_states: Final[set[MapState]] = {initial_state}
    instruction_chains = [
        ([direction], next_state)
        for direction in Direction
        if (next_state := map_.get_next_state(initial_state, direction))
        not in seen_states
    ]
    while True:
        new_chains: list[tuple[list[Direction], MapState]] = []
        for instructions, map_state in instruction_chains:
            new_chains.extend(
                (instructions + [direction], next_state)
                for direction in Direction
                if (next_state := map_.get_next_state(map_state, direction))
                not in seen_states
            )
            new_states = {state for _, state in new_chains}
            for this_states_instructions, state in new_chains:
                if map_.are_all_robots_in_shelters(state):
                    print("solution found")
                    return len(this_states_instructions)
            seen_states.update(new_states)
        assert new_chains, "no more valid directions to explore"
        instruction_chains = new_chains
        longest_instruction_chain_length = max(
            len(instructions) for instructions, _ in instruction_chains
        )
        # print(f"{longest_instruction_chain_length}")


def main() -> None:
    maps: Final = read_maps_from_file(Path("example.txt"))
    product = 1
    for map_ in maps:
        paths = map_.find_paths()
        instructions_for_current_map = 0
        for path in paths:
            instructions_for_current_map += len(path.nodes) - 1
        product *= instructions_for_current_map

    print(product)

    product = 1
    for map_ in maps:
        result = solve_part2(map_)
        product *= result
        print(result)
    print(product)


if __name__ == "__main__":
    main()
