import heapq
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
        while self._num_damaged_tiles() > 0:
            if not self._fill_gap():
                raise RuntimeError
            print(self)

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
    ) -> bool:
        if not positions:
            return True
        if self._do_contain_a_loop(positions):
            print("not a valid filling since it contains a loop")
            return False
        if not self._is_gap_solvable(positions):
            return False

        unambiguous_positions_existed = True
        iteration = 0
        num_removed = 0
        while unambiguous_positions_existed:
            iteration += 1
            unambiguous_positions_existed = False

            candidates_by_position = {
                position: self._find_fill_candidates(
                    row_index=position[0],
                    column_index=position[1],
                )
                for position in positions
            }
            filled_positions: set[tuple[int, int]] = set()
            for position, candidates in candidates_by_position.items():
                if len(candidates) != 1:
                    continue
                candidate = next(iter(candidates))
                self._tiles[position[0]][position[1]] = candidate
                filled_positions.add(position)

            if filled_positions:
                unambiguous_positions_existed = True
                # print(
                #     f"Iteration {iteration}: These positions were unambiguous and have been filled: {filled_positions}"
                # )
                positions.difference_update(filled_positions)
                num_removed += len(filled_positions)
                if not self._is_valid() or not self._is_gap_solvable(positions) or not self._loop_check():
                    return False
                # if not self._is_gap_solvable(positions) or not self._is_valid():
                # print("not solvable")
                # return False

        if num_removed > 0:
            print(f"removed {num_removed} in {iteration} iterations")
        # print(self)

        if not positions:
            return self._flood_gap(positions.copy())

        queue: Final = [
            (
                len(
                    self._find_fill_candidates(
                        row_index=position[0],
                        column_index=position[1],
                    )
                ),
                position,
            )
            for position in positions
        ]
        heapq.heapify(queue)

        # for num_candidates, position in queue:
        #     print(f"position {position} has {num_candidates} candidates")

        while queue:
            _, position = heapq.heappop(queue)
            # print(f"trying to fill {position = }")
            row_index, column_index = position
            candidates = self._find_fill_candidates(
                row_index=row_index,
                column_index=column_index,
            )
            if not candidates:
                # Not possible to fill this.
                return False

            gap_positions_for_copy = positions.difference({position})
            copies = [self._copy() for _ in candidates]
            for copy, candidate in zip(copies, candidates):
                copy._tiles[row_index][column_index] = candidate

            for copy in copies:
                if copy._flood_gap(gap_positions_for_copy.copy()):
                    self._tiles = copy._tiles
                    return True
            
            # No matter what we would put into this position, it will not work. Therefore,
            # we need not check any other positions.
            return False

        return False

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
        positions: Final[set[tuple[int, int]]] = set()
        row_index, column_index = position
        for direction in self._collect_connectable_neighbors(
            position[0],
            position[1],
            only_forced_directions=True,
        ):
            match direction:
                case Direction.UP:
                    positions.add((row_index - 1, column_index))
                case Direction.DOWN:
                    positions.add((row_index + 1, column_index))
                case Direction.LEFT:
                    positions.add((row_index, column_index - 1))
                case Direction.RIGHT:
                    positions.add((row_index, column_index + 1))
        return positions

    def _is_gap_solvable(self, gap_positions: Collection[tuple[int, int]]) -> bool:
        return (
            all(
                len(
                    self._collect_connectable_neighbors(
                        row_index=row_index,
                        column_index=column_index,
                        only_forced_directions=True,
                    )
                )
                < 3
                and len(
                    self._collect_connectable_neighbors(
                        row_index=row_index,
                        column_index=column_index,
                    )
                )
                > 1
                for row_index, column_index in gap_positions
            )
            # and self._loop_check()
        )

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
    ) -> set[TileType]:
        candidates: Final = {
            TileType.HORIZONTAL,
            TileType.VERTICAL,
            TileType.BELOW_TO_LEFT,
            TileType.BELOW_TO_RIGHT,
            TileType.ABOVE_TO_LEFT,
            TileType.ABOVE_TO_RIGHT,
        }

        possible_directions: Final = self._collect_connectable_neighbors(
            row_index=row_index,
            column_index=column_index,
        )
        if Direction.LEFT not in possible_directions:
            candidates.difference_update({
                TileType.HORIZONTAL,
                TileType.BELOW_TO_LEFT,
                TileType.ABOVE_TO_LEFT,
            })
        if Direction.RIGHT not in possible_directions:
            candidates.difference_update({
                TileType.HORIZONTAL,
                TileType.BELOW_TO_RIGHT,
                TileType.ABOVE_TO_RIGHT,
            })
        if Direction.UP not in possible_directions:
            candidates.difference_update({
                TileType.VERTICAL,
                TileType.ABOVE_TO_LEFT,
                TileType.ABOVE_TO_RIGHT,
            })
        if Direction.DOWN not in possible_directions:
            candidates.difference_update({
                TileType.VERTICAL,
                TileType.BELOW_TO_LEFT,
                TileType.BELOW_TO_RIGHT,
            })

        forced_directions: Final = self._collect_connectable_neighbors(
            row_index=row_index,
            column_index=column_index,
            only_forced_directions=True,
        )
        if Direction.LEFT in forced_directions:
            candidates.difference_update({
                TileType.VERTICAL,
                TileType.BELOW_TO_RIGHT,
                TileType.ABOVE_TO_RIGHT,
            })
        if Direction.RIGHT in forced_directions:
            candidates.difference_update({
                TileType.VERTICAL,
                TileType.BELOW_TO_LEFT,
                TileType.ABOVE_TO_LEFT,
            })
        if Direction.UP in forced_directions:
            candidates.difference_update({
                TileType.HORIZONTAL,
                TileType.BELOW_TO_LEFT,
                TileType.BELOW_TO_RIGHT,
            })
        if Direction.DOWN in forced_directions:
            candidates.difference_update({
                TileType.HORIZONTAL,
                TileType.ABOVE_TO_LEFT,
                TileType.ABOVE_TO_RIGHT,
            })

        return candidates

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
        return len(self._tiles[0])

    @property
    def height(self) -> int:
        return len(self._tiles)

    def __str__(self) -> str:
        result = ""
        for row in self._tiles:
            result += f"{''.join(str(tile_type) for tile_type in row)}\n"
        return result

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
        map_ = Map.from_file(Path("examples/example04.txt"))
        #map_ = Map.from_file(Path("input.txt"))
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
