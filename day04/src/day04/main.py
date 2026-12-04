from pathlib import Path
from typing import Final


def does_pattern_match(*, pattern: str, window: str) -> bool:
    for lhs, rhs in zip(pattern, window, strict=False):
        if lhs != "?" and rhs != "?" and lhs != rhs:
            return False
    return True


def merge_pattern_with_window(*, pattern: str, window: str) -> str:
    result = ""
    for lhs, rhs in zip(pattern, window, strict=False):
        assert lhs == "?" or rhs == "?" or lhs == rhs
        char = lhs if rhs == "?" else rhs
        result += char
    return result


def create_windows(line: str, window_length: int) -> list[str]:
    return [
        line[
            window_index * window_length : min(
                (window_index + 1) * window_length, len(line)
            )
        ]
        for window_index in range(len(line) // window_length + 1)
    ]


def find_shortest_solution(line: str) -> int:
    for pattern_length in range(1, len(line) + 1):
        pattern = "?" * pattern_length
        windows = create_windows(line, pattern_length)
        pattern_is_possible = True
        for window in windows:
            pattern = merge_pattern_with_window(pattern=pattern, window=window)
            pattern_matches_all_windows = all(
                does_pattern_match(pattern=pattern, window=window) for window in windows
            )
            if not pattern_matches_all_windows:
                pattern_is_possible = False
                break
        if pattern_is_possible:
            return pattern_length
    raise RuntimeError("This should be unreachable.")


def main() -> None:
    part1_result: Final = sum(
        find_shortest_solution(line)
        for line in Path("example.txt").read_text().split("\n")
        if line
    )
    print(f"Part 1: {part1_result}")

    part2_result: Final = find_shortest_solution(
        Path("example2.txt").read_text().replace("\n", "").strip()
    )
    print(f"Part 2: {part2_result}")


if __name__ == "__main__":
    main()
