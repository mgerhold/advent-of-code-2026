from collections import defaultdict
from enum import Enum, auto
from math import sqrt
from pathlib import Path
from typing import Final, Self, final


@final
class Connection:
    def __init__(self, *, from_: int, to: int) -> None:
        if to < from_:
            (to, from_) = (from_, to)
        self._ids: Final = (from_, to)

    @property
    def from_(self) -> int:
        return self._ids[0]

    @property
    def to(self) -> int:
        return self._ids[1]

    def __repr__(self) -> str:
        return f"({self.from_}->{self.to})"

    def __hash__(self) -> int:
        return hash(self._ids)

    def __eq__(self, value: object, /) -> bool:
        return isinstance(value, Connection) and self._ids == value._ids


@final
class Circuit:
    def __init__(self) -> None:
        self.nodes: Final[set[int]] = set()
        self._connections: Final[set[Connection]] = set()

    @classmethod
    def from_file(cls, path: Path) -> Self:
        result: Final = cls()
        with path.open() as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                from_, rest = line.split("-")
                for to in rest.split(","):
                    connection = Connection(from_=int(from_), to=int(to))
                    result.nodes.add(connection.from_)
                    result.nodes.add(connection.to)
                    result.add_connection(connection)
        return result

    def counts_by_node_id(self) -> dict[int, int]:
        counts: Final[dict[int, int]] = defaultdict(lambda: 0)
        for connection in self._connections:
            counts[connection.from_] += 1
            counts[connection.to] += 1
        return counts

    def connections_by_node_id(self) -> dict[int, frozenset[Connection]]:
        connections: Final[dict[int, set[Connection]]] = defaultdict(set)
        for connection in self._connections:
            connections[connection.from_].add(connection)
            connections[connection.to].add(connection)
        return {id_: frozenset(c) for id_, c in connections.items()}

    def add_connection(self, connection: Connection) -> None:
        self._connections.add(connection)

    def does_exist(self, connection: Connection) -> bool:
        return connection in self._connections

    def remove_nodes(self, node_ids: set[int]) -> None:
        connections_to_remove: Final = {
            connection
            for connection in self._connections
            if connection.from_ in node_ids or connection.to in node_ids
        }
        self._connections.difference_update(connections_to_remove)
        self.nodes.difference_update(node_ids)

    @property
    def num_connections(self) -> int:
        return len(self._connections)

    def nodes_without_connections(self) -> set[int]:
        connected_nodes: Final = {
            connection.from_ for connection in self._connections
        } | {connection.to for connection in self._connections}
        return self.nodes - connected_nodes

    def determine_dimensions(self) -> int:
        square_root: Final = round(sqrt(len(self.nodes)))
        assert square_root * square_root == len(self.nodes)
        return square_root


def print_map(map_: list[list[int | None]]) -> None:
    for row in map_:
        for column in row:
            if column is None:
                print(f"{'_' * 4} ", end="")
            else:
                print(f"{column:4} ", end="")
        print()


@final
class Direction(Enum):
    RIGHT = auto()
    DOWN = auto()
    LEFT = auto()
    UP = auto()

    def rotate_cw(self) -> Direction:
        match self:
            case Direction.RIGHT:
                return Direction.DOWN
            case Direction.DOWN:
                return Direction.LEFT
            case Direction.LEFT:
                return Direction.UP
            case Direction.UP:
                return Direction.RIGHT


# def rotate_edge_cw(
#     map_: list[list[int | None]],
#     diagonal_offset: int,
# ) -> list[list[int | None]]:
#     dimensions: Final = len(map_)
#     copy: Final = [row[:] for row in map_]
#     for index in range(dimensions - 2 * diagonal_offset):
#         # Copy from top to right.
#         copy[diagonal_offset + index][dimensions - diagonal_offset - 1] = map_[
#             diagonal_offset
#         ][diagonal_offset + index]
#         # Copy from right to bottom.
#         copy[dimensions - diagonal_offset - 1][
#             dimensions - diagonal_offset - 1 - index
#         ] = map_[diagonal_offset + index][dimensions - diagonal_offset - 1]
#         # Copy from bottom to left.
#         copy[dimensions - diagonal_offset - 1 - index][diagonal_offset] = map_[
#             dimensions - diagonal_offset - 1
#         ][dimensions - diagonal_offset - 1 - index]
#         # Copy from left to top.
#         copy[diagonal_offset][diagonal_offset + index] = map_[
#             dimensions - diagonal_offset - 1 - index
#         ][diagonal_offset]
#     return copy


def rotate(
    map_: list[list[int | None]],
    diagonal_offset: int,
) -> list[list[int | None]]:
    dimensions: Final = len(map_)
    copy: Final = [row[:] for row in map_]
    for row_index in range(dimensions - 2 * diagonal_offset):
        for column_index in range(dimensions - 2 * diagonal_offset):
            copy[diagonal_offset + column_index][
                dimensions - diagonal_offset - 1 - row_index
            ] = map_[diagonal_offset + row_index][diagonal_offset + column_index]
    return copy


def flip_horizontally(
    map_: list[list[int | None]],
    diagonal_offset: int,
) -> list[list[int | None]]:
    dimensions: Final = len(map_)
    copy: Final = [row[:] for row in map_]
    for row_index in range(dimensions - 2 * diagonal_offset):
        for index in range((dimensions - 2 * diagonal_offset) // 2):
            (
                copy[row_index][diagonal_offset + index],
                copy[row_index][dimensions - diagonal_offset - index - 1],
            ) = (
                map_[row_index][dimensions - diagonal_offset - index - 1],
                map_[row_index][diagonal_offset + index],
            )
    return copy


def flip_vertically(
    map_: list[list[int | None]],
    diagonal_offset: int,
) -> list[list[int | None]]:
    dimensions: Final = len(map_)
    copy: Final = [row[:] for row in map_]
    for column_index in range(dimensions - 2 * diagonal_offset):
        for index in range((dimensions - 2 * diagonal_offset) // 2):
            (
                copy[diagonal_offset + index][column_index],
                copy[dimensions - diagonal_offset - index - 1][column_index],
            ) = (
                map_[dimensions - diagonal_offset - index - 1][column_index],
                map_[diagonal_offset + index][column_index],
            )
    return copy


def test_rotate() -> None:
    map_: Final[list[list[int | None]]] = [
        [4, 9, 2],
        [1, 6, 5],
        [3, 8, 7],
    ]
    print_map(rotate(map_, 0))
    # print_map(flip_vertically(map_, 0))


def find_row_column(
    map_: list[list[int | None]],
    id_: int,
) -> tuple[int, int]:
    dimensions: Final = len(map_)
    for row_index in range(dimensions):
        for column_index in range(dimensions):
            if map_[row_index][column_index] == id_:
                return row_index, column_index
    raise ValueError


def main() -> None:
    # test_rotate()
    # return
    path: Final = Path("input.txt")
    circuit = Circuit.from_file(path)
    dimensions: Final = circuit.determine_dimensions()
    map_: Final[list[list[int | None]]] = [
        [None] * dimensions for _ in range(dimensions)
    ]

    diagonal_offset = 0
    seen: set[int] = set()
    while len(circuit.nodes) > 1:
        corners = {
            id_ for id_, count in circuit.counts_by_node_id().items() if count == 2
        }
        outer_edge = {
            id_
            for id_, count in circuit.counts_by_node_id().items()
            if count == 2 or count == 3
        }
        connections_by_node_id = circuit.connections_by_node_id()
        outer_edge_connections = {
            connections
            for connections in connections_by_node_id.items()
            if len(connections) == 2 or len(connections) == 3
        }

        last = next(iter(corners))
        direction = Direction.UP
        line_offset = 0
        while True:
            if last in corners:
                match direction:
                    case Direction.UP:
                        # Top left corner
                        map_[diagonal_offset][diagonal_offset] = last
                    case Direction.RIGHT:
                        # Top right corner
                        map_[diagonal_offset][dimensions - diagonal_offset - 1] = last
                    case Direction.DOWN:
                        # Down right corner
                        map_[dimensions - diagonal_offset - 1][
                            dimensions - diagonal_offset - 1
                        ] = last
                    case Direction.LEFT:
                        # Down left corner
                        map_[dimensions - diagonal_offset - 1][diagonal_offset] = last
                direction = direction.rotate_cw()
                line_offset = 1
            else:
                match direction:
                    case Direction.RIGHT:
                        map_[diagonal_offset][diagonal_offset + line_offset] = last
                    case Direction.DOWN:
                        map_[diagonal_offset + line_offset][
                            dimensions - diagonal_offset - 1
                        ] = last
                    case Direction.LEFT:
                        map_[dimensions - diagonal_offset - 1][
                            dimensions - diagonal_offset - 1 - line_offset
                        ] = last
                    case Direction.UP:
                        map_[dimensions - diagonal_offset - 1 - line_offset][
                            diagonal_offset
                        ] = last
                line_offset += 1
            next_ = next(
                (
                    connection
                    for connection in connections_by_node_id[last]
                    if connection.from_ in outer_edge
                    and connection.to in outer_edge
                    and connection.from_ not in seen
                    and connection.to not in seen
                ),
                None,
            )
            if next_ is None:
                diagonal_offset += 1
                assert direction == Direction.UP
                break
            seen.add(last)
            last = next(id_ for id_ in {next_.from_, next_.to} if id_ != last)

        circuit.remove_nodes(outer_edge)

        print(f"{outer_edge = }")
        print(f"{outer_edge_connections = }")

    map_[dimensions // 2][dimensions // 2] = next(iter(circuit.nodes))
    print_map(map_)

    print(f"Center: {circuit.nodes = }")

    circuit = Circuit.from_file(path)

    current_map = map_
    for diagonal_offset in range(1, dimensions // 2):
        print(f"{diagonal_offset = }")
        found = False
        for num_rotations in range(4):
            current_map = rotate(current_map, diagonal_offset)
            for flip_state in range(4):
                if flip_state == 1:
                    current_map = flip_horizontally(current_map, diagonal_offset)
                elif flip_state == 2:
                    current_map = flip_vertically(current_map, diagonal_offset)
                elif flip_state == 3:
                    current_map = flip_horizontally(
                        flip_vertically(current_map, diagonal_offset),
                        diagonal_offset,
                    )

                from_ = current_map[diagonal_offset][diagonal_offset]
                assert from_ is not None
                to = current_map[diagonal_offset - 1][diagonal_offset]
                assert to is not None
                connection = Connection(
                    from_=from_,
                    to=to,
                )
                if circuit.does_exist(connection):
                    print(f"found after {num_rotations} rotations in {flip_state = }")
                    found = True
                    break

                if flip_state == 1:
                    current_map = flip_horizontally(current_map, diagonal_offset)
                elif flip_state == 2:
                    current_map = flip_vertically(current_map, diagonal_offset)
                elif flip_state == 3:
                    current_map = flip_horizontally(
                        flip_vertically(current_map, diagonal_offset),
                        diagonal_offset,
                    )
            if found:
                break

    print(f"{diagonal_offset = }")
    diagonal_offset = 0
    for num_rotations in range(4):
        current_map = rotate(current_map, diagonal_offset)
        for flip_state in range(4):
            if flip_state == 1:
                current_map = flip_horizontally(current_map, diagonal_offset)
            elif flip_state == 2:
                current_map = flip_vertically(current_map, diagonal_offset)
            elif flip_state == 3:
                current_map = flip_horizontally(
                    flip_vertically(current_map, diagonal_offset),
                    diagonal_offset,
                )

            row_offset, column_offset = find_row_column(current_map, 1)

            row_offset = 47 - row_offset
            column_offset = 30 - column_offset

            id1_pos = (47 - row_offset, 30 - column_offset)
            valid_range = range(dimensions)
            id2_pos = (29 - row_offset, 59 - column_offset)
            id3_pos = (56 - row_offset, 35 - column_offset)
            if (
                id2_pos[0] not in valid_range
                or id2_pos[1] not in valid_range
                or id3_pos[0] not in valid_range
                or id3_pos[1] not in valid_range
            ):
                continue

            assert current_map[id1_pos[0]][id1_pos[1]] == 1

            if (
                current_map[id1_pos[0]][id1_pos[1]] == 1
                # Hääää?!
                #and current_map[id2_pos[0]][id2_pos[1]] == 2
                #and current_map[id3_pos[0]][id3_pos[1]] == 3
            ):
                row, col = find_row_column(current_map, 2026)
                print(f"Required ID at: {(row + row_offset, col + column_offset)}")
                #break

            if flip_state == 1:
                current_map = flip_horizontally(current_map, diagonal_offset)
            elif flip_state == 2:
                current_map = flip_vertically(current_map, diagonal_offset)
            elif flip_state == 3:
                current_map = flip_horizontally(
                    flip_vertically(current_map, diagonal_offset),
                    diagonal_offset,
                )


if __name__ == "__main__":
    main()
