from collections.abc import Collection
from enum import Enum, auto
from pathlib import Path
from typing import Final, Self, final


# Bitmasks for the four directions, used in the hot paths of the solver.
UP: Final = 1
DOWN: Final = 2
LEFT: Final = 4
RIGHT: Final = 8


@final
class TileType(Enum):
    # Bitmask of the directions this tile connects to (0 for non-traces). Set
    # once below the class; a plain attribute is much faster to read than
    # anything that needs hashing or matching on the enum member.
    connections: int

    OBSTRUCTION = "#"
    DAMAGED = "."
    VERTICAL = "|"
    HORIZONTAL = "-"
    BELOW_TO_RIGHT = "F"
    BELOW_TO_LEFT = "7"
    ABOVE_TO_RIGHT = "L"
    ABOVE_TO_LEFT = "J"

    def is_trace(self) -> bool:
        match self:
            case TileType.OBSTRUCTION | TileType.DAMAGED:
                return False
            case (
                TileType.VERTICAL
                | TileType.HORIZONTAL
                | TileType.BELOW_TO_LEFT
                | TileType.BELOW_TO_RIGHT
                | TileType.ABOVE_TO_LEFT
                | TileType.ABOVE_TO_RIGHT
            ):
                return True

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


for _tile_type, _connections in (
    (TileType.OBSTRUCTION, 0),
    (TileType.DAMAGED, 0),
    (TileType.VERTICAL, UP | DOWN),
    (TileType.HORIZONTAL, LEFT | RIGHT),
    (TileType.BELOW_TO_RIGHT, DOWN | RIGHT),
    (TileType.BELOW_TO_LEFT, DOWN | LEFT),
    (TileType.ABOVE_TO_RIGHT, UP | RIGHT),
    (TileType.ABOVE_TO_LEFT, UP | LEFT),
):
    _tile_type.connections = _connections

_OPPOSITE: Final = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}
_STEP: Final = {UP: (-1, 0), DOWN: (1, 0), LEFT: (0, -1), RIGHT: (0, 1)}

_TRACE_TYPES: Final = tuple(
    tile_type for tile_type in TileType if tile_type.connections != 0
)


@final
class Direction(Enum):
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()


@final
class Map:
    def __init__(self, tiles: list[list[TileType]]) -> None:
        self._tiles = tiles
        self._height: Final = len(tiles)
        self._width: Final = len(tiles[0])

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

    def fill_gaps(self) -> None:
        damaged_positions: Final = {
            (row_index, column_index)
            for row_index, row in enumerate(self._tiles)
            for column_index, tile in enumerate(row)
            if tile == TileType.DAMAGED
        }
        if not self._is_valid() or not self._loop_check():
            raise RuntimeError
        if not self._flood_gap(damaged_positions):
            raise RuntimeError

    def _fill_gap(self) -> bool:
        gap: Final = self._find_first_gap()
        if gap is None:
            return False
        row_index, column_index = gap
        gap_positions: Final = self._find_gap_positions(
            row_index=row_index,
            column_index=column_index,
        )
        print(f"{len(gap_positions)} {gap_positions = }")
        return self._flood_gap(gap_positions)

    def _find_gap_positions(
        self,
        row_index: int,
        column_index: int,
    ) -> set[tuple[int, int]]:
        gap_positions: Final[set[tuple[int, int]]] = {(row_index, column_index)}
        to_consider: Final = self._find_damaged_neighbors(
            row_index=row_index,
            column_index=column_index,
        )
        while to_consider:
            next_ = to_consider.pop()
            gap_positions.add(next_)
            to_consider.update(
                self._find_damaged_neighbors(
                    row_index=next_[0],
                    column_index=next_[1],
                ).difference(gap_positions)
            )
        return gap_positions

    def _do_contain_a_loop(self, positions: set[tuple[int, int]]) -> bool:
        positions_to_check: Final = {
            position
            for position in positions
            if self._tiles[position[0]][position[1]].is_trace()
        }
        while positions_to_check:
            part_of_loop, form_a_loop = self._collect_loop_positions(
                positions_to_check.pop()
            )
            if form_a_loop:
                return True
            positions_to_check.difference_update(part_of_loop)
        return False

    def _flood_gap(
        self,
        positions: set[tuple[int, int]],
        changed_positions: Collection[tuple[int, int]] | None = None,
    ) -> bool:
        """
        `positions` are all damaged positions that are still left to fill.
        `changed_positions` are the positions that have been filled since the
        board was last checked; only their surroundings can have become invalid.
        `None` means that nothing has been checked yet.
        """
        if changed_positions is None:
            to_recheck = set(positions)
        else:
            if not self._is_valid_near(changed_positions):
                return False
            if not positions:
                return self._is_solved()
            if self._closes_a_loop(changed_positions):
                return False
            to_recheck = self._damaged_neighbors_of(changed_positions)
        if not positions:
            return self._is_solved()
        if not self._is_gap_solvable(to_recheck):
            return False

        # A position's candidates only depend on its direct neighbors. So after
        # filling some positions, only their damaged neighbors need to be checked
        # again.
        while to_recheck:
            filled_positions: set[tuple[int, int]] = set()
            for row_index, column_index in to_recheck:
                candidates = self._find_fill_candidates(
                    row_index=row_index,
                    column_index=column_index,
                )
                if len(candidates) != 1:
                    continue
                self._tiles[row_index][column_index] = next(iter(candidates))
                filled_positions.add((row_index, column_index))

            if not filled_positions:
                break
            positions.difference_update(filled_positions)
            to_recheck = self._damaged_neighbors_of(filled_positions)
            if (
                not self._is_valid_near(filled_positions)
                or not self._is_gap_solvable(to_recheck)
                or (positions and self._closes_a_loop(filled_positions))
            ):
                return False

        if not positions:
            return self._is_solved()

        # Branch on a position with the fewest candidates. Every solution must put
        # one of them there, so if none of them works, there is no solution.
        position: Final = self._find_branch_position(positions)
        row_index, column_index = position
        remaining_positions: Final = positions.difference((position,))
        for candidate in self._find_fill_candidates(row_index, column_index):
            copy = self._copy()
            copy._tiles[row_index][column_index] = candidate
            if copy._flood_gap(remaining_positions.copy(), (position,)):
                self._tiles = copy._tiles
                return True
        return False

    def _find_branch_position(
        self,
        positions: Collection[tuple[int, int]],
    ) -> tuple[int, int]:
        """
        Returns the position with the fewest candidates. On a tie, it returns the
        topmost, then leftmost one: this keeps the search close to where it
        branched before, which turns out to matter a lot for its speed.
        """
        return min(
            positions,
            key=lambda position: (
                len(self._find_fill_candidates(position[0], position[1])),
                position,
            ),
        )

    def _is_solved(self) -> bool:
        """
        Returns `True` if there is exactly one loop that covers all trace positions.
        """
        trace_positions: Final = self._collect_all_trace_positions()
        positions_to_check: Final = trace_positions.copy()
        num_loops = 0
        while positions_to_check:
            position = next(iter(positions_to_check))
            positions, form_a_loop = self._collect_loop_positions(position)
            if form_a_loop:
                num_loops += 1
                if num_loops > 0:
                    return positions == trace_positions
            assert position in positions
            positions_to_check.difference_update(positions)
        return False  # There is no loop at all.

    def _collect_all_trace_positions(self) -> set[tuple[int, int]]:
        """
        Returns the positions of all tiles for which `is_trace()` is `True`.
        """
        trace_positions: Final[set[tuple[int, int]]] = set()
        for row_index, row in enumerate(self._tiles):
            for column_index, tile in enumerate(row):
                if tile.is_trace():
                    trace_positions.add((row_index, column_index))
        return trace_positions

    def _loop_check(self) -> bool:
        """
        Returns `False` if there is a loop that does not cover all trace positions.
        """
        trace_positions: Final = self._collect_all_trace_positions()
        positions_to_check: Final = trace_positions.copy()
        num_loops = 0
        while positions_to_check:
            positions, form_a_loop = self._collect_loop_positions(
                next(iter(positions_to_check))
            )
            if form_a_loop:
                num_loops += 1
                if num_loops > 0 and positions != trace_positions:
                    # print(
                    #     f"has exactly one loop that does not cover all trace positions, {positions = }"
                    # )
                    return False
            positions_to_check.difference_update(positions)
        return True

    def _collect_loop_positions(
        self,
        position: tuple[int, int],
    ) -> tuple[set[tuple[int, int]], bool]:
        """
        Collects all positions that are part of the loop that contains the provided
        `position`. Returns a tuple of those positions and `True` or `False`,
        depending on whether there is a loop that contains these positions. If it
        is not a loop, then a segment of it is being returned.
        """
        row_index, column_index = position
        part_of_loop: Final[set[tuple[int, int]]] = {(row_index, column_index)}
        neighbor_candidates = self._get_connected_neighbors((row_index, column_index))
        if not neighbor_candidates:
            return part_of_loop, False
        next_ = neighbor_candidates.pop()
        while True:
            part_of_loop.add(next_)
            neighbor_candidates = self._get_connected_neighbors(next_)
            new_neighbors = neighbor_candidates.difference(part_of_loop)
            if not new_neighbors:
                traces_form_a_loop = (
                    len(neighbor_candidates) == 2
                    and neighbor_candidates <= part_of_loop
                )
                return part_of_loop, traces_form_a_loop
            assert len(new_neighbors) == 1
            next_ = new_neighbors.pop()

    def _get_connected_neighbors(
        self,
        position: tuple[int, int],
    ) -> set[tuple[int, int]]:
        """
        Returns the positions of the neighboring traces that connect to `position`.
        """
        row_index, column_index = position
        forced, _ = self._neighbor_masks(row_index, column_index)
        positions: Final[set[tuple[int, int]]] = set()
        if forced & UP:
            positions.add((row_index - 1, column_index))
        if forced & DOWN:
            positions.add((row_index + 1, column_index))
        if forced & LEFT:
            positions.add((row_index, column_index - 1))
        if forced & RIGHT:
            positions.add((row_index, column_index + 1))
        return positions

    def _neighbor_masks(self, row_index: int, column_index: int) -> tuple[int, int]:
        """
        Returns two direction bitmasks for the given position: the directions in
        which a neighboring trace connects to this position (the forced
        directions), and the directions in which there is a damaged neighbor.
        """
        tiles: Final = self._tiles
        damaged: Final = TileType.DAMAGED
        forced = 0
        damaged_directions = 0
        if row_index > 0:
            neighbor = tiles[row_index - 1][column_index]
            if neighbor.connections & DOWN:
                forced |= UP
            elif neighbor is damaged:
                damaged_directions |= UP
        if row_index < self._height - 1:
            neighbor = tiles[row_index + 1][column_index]
            if neighbor.connections & UP:
                forced |= DOWN
            elif neighbor is damaged:
                damaged_directions |= DOWN
        row: Final = tiles[row_index]
        if column_index > 0:
            neighbor = row[column_index - 1]
            if neighbor.connections & RIGHT:
                forced |= LEFT
            elif neighbor is damaged:
                damaged_directions |= LEFT
        if column_index < self._width - 1:
            neighbor = row[column_index + 1]
            if neighbor.connections & LEFT:
                forced |= RIGHT
            elif neighbor is damaged:
                damaged_directions |= RIGHT
        return forced, damaged_directions

    def _is_gap_solvable(self, gap_positions: Collection[tuple[int, int]]) -> bool:
        """
        Returns `False` if one of the `gap_positions` can no longer be filled:
        either more than two traces connect to it, or it has fewer than two
        directions to connect to.
        """
        for row_index, column_index in gap_positions:
            forced, damaged_directions = self._neighbor_masks(row_index, column_index)
            if forced.bit_count() > 2 or (forced | damaged_directions).bit_count() < 2:
                return False
        return True

    def _num_damaged_tiles(self) -> int:
        return sum(1 for row in self._tiles for tile in row if tile == TileType.DAMAGED)

    def _copy(self) -> Map:
        return Map([row[:] for row in self._tiles])

    def _find_damaged_neighbors(
        self,
        row_index: int,
        column_index: int,
    ) -> set[tuple[int, int]]:
        damaged_neighbors: Final[set[tuple[int, int]]] = set()
        if row_index > 0:
            up_position: Final = (row_index - 1, column_index)
            up_neighbor: Final = self._tiles[up_position[0]][up_position[1]]
            if up_neighbor == TileType.DAMAGED:
                damaged_neighbors.add(up_position)
        if column_index > 0:
            left_position: Final = (row_index, column_index - 1)
            left_neighbor: Final = self._tiles[left_position[0]][left_position[1]]
            if left_neighbor == TileType.DAMAGED:
                damaged_neighbors.add(left_position)
        if column_index < self.width - 1:
            right_position: Final = (row_index, column_index + 1)
            right_neighbor: Final = self._tiles[right_position[0]][right_position[1]]
            if right_neighbor == TileType.DAMAGED:
                damaged_neighbors.add(right_position)
        if row_index < self.height - 1:
            down_position: Final = (row_index + 1, column_index)
            down_neighbor: Final = self._tiles[down_position[0]][down_position[1]]
            if down_neighbor == TileType.DAMAGED:
                damaged_neighbors.add(down_position)
        return damaged_neighbors

    def _find_fill_candidates(
        self,
        row_index: int,
        column_index: int,
    ) -> list[TileType]:
        """
        Returns the trace types that fit into the given position: they connect to
        every neighboring trace that connects to this position, and otherwise only
        to damaged neighbors.
        """
        forced, damaged_directions = self._neighbor_masks(row_index, column_index)
        not_allowed: Final = ~(forced | damaged_directions)
        return [
            tile_type
            for tile_type in _TRACE_TYPES
            if tile_type.connections & forced == forced
            and tile_type.connections & not_allowed == 0
        ]

    def _find_first_gap(self) -> tuple[int, int] | None:
        for row_index in range(self.height):
            for column_index in range(self.width):
                tile = self._tiles[row_index][column_index]
                if tile == TileType.DAMAGED:
                    return row_index, column_index
        return None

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
        *,
        only_forced_directions: bool = False,
    ) -> set[Direction]:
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

        # assert len(neighbors) <= 2

        if only_forced_directions or len(neighbors) == 2:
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
        return self._width

    @property
    def height(self) -> int:
        return self._height

    def __str__(self) -> str:
        result = ""
        for row in self._tiles:
            result += f"{''.join(str(tile_type) for tile_type in row)}\n"
        return result

    def _closes_a_loop(self, changed_positions: Collection[tuple[int, int]]) -> bool:
        """
        Returns `True` if one of the `changed_positions` is part of a closed loop.
        Only call this while damaged tiles are left: then no closed loop can be
        the final one, since it cannot include the tiles that are still damaged.
        """
        return any(
            self._is_on_closed_loop(row_index, column_index)
            for row_index, column_index in changed_positions
        )

    def _is_on_closed_loop(self, row_index: int, column_index: int) -> bool:
        """
        Follows the traces from the given position in one direction. Returns
        `True` if this leads back to the start, i.e. the position is part of a
        closed loop.
        """
        tiles: Final = self._tiles
        connections = tiles[row_index][column_index].connections
        if connections == 0:
            return False
        start: Final = (row_index, column_index)
        direction = connections & -connections  # Any one of the two directions.
        while True:
            row_step, column_step = _STEP[direction]
            row_index += row_step
            column_index += column_step
            if not (0 <= row_index < self._height and 0 <= column_index < self._width):
                return False
            back = _OPPOSITE[direction]
            connections = tiles[row_index][column_index].connections
            if not connections & back:
                # The trace ends here, so it is not a loop.
                return False
            if (row_index, column_index) == start:
                return True
            direction = connections & ~back

    def _damaged_neighbors_of(
        self,
        positions: Collection[tuple[int, int]],
    ) -> set[tuple[int, int]]:
        damaged_neighbors: Final[set[tuple[int, int]]] = set()
        for row_index, column_index in positions:
            damaged_neighbors.update(
                self._find_damaged_neighbors(
                    row_index=row_index,
                    column_index=column_index,
                )
            )
        return damaged_neighbors

    def _is_valid_near(self, changed_positions: Collection[tuple[int, int]]) -> bool:
        """
        Like `_is_valid()`, but only checks the `changed_positions` and their
        direct neighbors, since only those can have become invalid.
        """
        to_check: Final[set[tuple[int, int]]] = set()
        for row_index, column_index in changed_positions:
            for neighbor_row, neighbor_column in (
                (row_index, column_index),
                (row_index - 1, column_index),
                (row_index + 1, column_index),
                (row_index, column_index - 1),
                (row_index, column_index + 1),
            ):
                if 0 <= neighbor_row < self._height and 0 <= neighbor_column < self._width:
                    to_check.add((neighbor_row, neighbor_column))
        tiles: Final = self._tiles
        return all(
            self._neighbor_masks(row_index, column_index)[0].bit_count() <= 2
            for row_index, column_index in to_check
            if tiles[row_index][column_index].connections != 0
        )

    def _is_valid(self) -> bool:
        trace_positions: Final = self._collect_all_trace_positions()
        return all(
            len(
                self._collect_connectable_neighbors(
                    row_index=position[0],
                    column_index=position[1],
                    only_forced_directions=True,
                )
            )
            <= 2
            for position in trace_positions
        )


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
        #map_ = Map.from_file(Path("examples/example04.txt"))
        map_ = Map.from_file(Path("input.txt"))
        map_.resolve()
        print(map_)
        print_time = map_.calculate_print_time()
        print(f"{print_time = }")
        map_.fill_gaps()
        print(map_)
        print_time = map_.calculate_print_time()
        print(f"{print_time = }")


if __name__ == "__main__":
    main()
