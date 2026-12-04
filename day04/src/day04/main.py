from enum import Enum
from pathlib import Path
from typing import Final, final


@final
class Color(Enum):
    RED = "r"
    ORANGE = "o"
    YELLOW = "y"
    GREEN = "g"
    BLUE = "b"
    VIOLET = "v"


@final
class InstructionSequence:
    def __init__(self) -> None:
        self._instructions: Final[list[Color]] = []

    def add_instruction(self, color: Color) -> None:
        self._instructions.append(color)

    def remove_last_instruction(self) -> None:
        self._instructions.pop()

    def matches(self, barcode: str) -> bool:
        stride: Final = len(self._instructions)
        for offset, instruction in enumerate(self._instructions):
            instruction_char = instruction.value
            index = offset
            while index < len(barcode):
                barcode_char = barcode[index]
                if barcode_char != "?" and barcode_char != instruction_char:
                    return False
                index += stride
        return True

    def __len__(self) -> int:
        return len(self._instructions)


def check_line(
    line: str,
    *,
    start_index: int = 0,
    sequence: InstructionSequence | None = None,
) -> int | None:
    if start_index >= len(line):
        return None
    if sequence is None:
        sequence = InstructionSequence()
    char: Final = line[start_index]

    if char != "?":
        sequence.add_instruction(Color(char))
        if sequence.matches(line):
            result = len(sequence)
            sequence.remove_last_instruction()
            return result
        result = check_line(
            line,
            start_index=start_index + 1,
            sequence=sequence,
        )
        sequence.remove_last_instruction()
        return result

    shortest_instruction_sequence: int | None = None
    for color in Color:
        sequence.add_instruction(color)
        if sequence.matches(line):
            result = len(sequence)
            sequence.remove_last_instruction()
            return result

        if isinstance(
            result := check_line(
                line,
                start_index=start_index + 1,
                sequence=sequence,
            ),
            int,
        ):
            shortest_instruction_sequence = (
                result
                if shortest_instruction_sequence is None
                else min(
                    shortest_instruction_sequence,
                    result,
                )
            )
        sequence.remove_last_instruction()

    if shortest_instruction_sequence is not None:
        return shortest_instruction_sequence

    if start_index == 0:
        raise RuntimeError("Unable to find matching instruction sequence.")
    return None


def main() -> None:
    with Path("input.txt").open() as file:
        sum = 0
        for line_index, line in enumerate(file):
            line = line.strip()
            if not line:
                continue
            result = check_line(line)
            assert result is not None
            print(f"{line_index + 1}: {line}, sequence length: {result}")
            sum += result
    print(f"Sum: {sum}")


if __name__ == "__main__":
    main()
