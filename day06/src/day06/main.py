from collections import defaultdict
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

    def add_connection(self, connection: Connection) -> None:
        self._connections.add(connection)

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


def main() -> None:
    circuit: Final = Circuit.from_file(Path("input.txt"))
    while len(circuit.nodes) > 1:
        outer_edge = {
            id_
            for id_, count in circuit.counts_by_node_id().items()
            if count == 2 or count == 3
        }
        circuit.remove_nodes(outer_edge)
    print(f"{circuit.nodes = }")


if __name__ == "__main__":
    main()
