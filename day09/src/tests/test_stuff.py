from pathlib import Path
from typing import Final
from day09.main import Map


def test_candidate_detection(tmp_path: Path) -> None:
    file: Final = tmp_path / "text.txt"
    file.write_text(r"""---J|FFJ|
----J|L7|
F7F-JL-JL
||L------""")

    map_: Final = Map.from_file(file)
    print(map_)
