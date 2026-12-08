from typing import Final, NamedTuple, final


@final
class Segment(NamedTuple):
    start: int
    source_start: int
    source_end: int

    def overlaps(self, start: int, end: int) -> bool:
        this_start: Final = self.start
        this_end: Final = this_start + len(self)
        return this_start < end and start < this_end

    def __len__(self) -> int:
        return self.source_end - self.source_start


@final
class SeedSegment(NamedTuple):
    text: str

    @property
    def start(self) -> int:
        return 0

    # def overlaps(self, start: int, end: int) -> bool:
    #    return start < len(self)

    def __len__(self) -> int:
        return len(self.text)


@final
class Password:
    def __init__(self, seed: str) -> None:
        self._segments: Final[list[Segment | SeedSegment]] = [SeedSegment(seed)]
        self._step = 1
        self._cache: Final[dict[Segment | SeedSegment, str]] = {}

    def create_segments(self, required_length: int) -> None:
        while len(self) < required_length:
            self._add_segment()

    def _add_segment(self) -> None:
        start: Final = len(self)
        source_start: Final = self._step - 1
        source_end: Final = source_start + self._step
        self._step += 1
        self._segments.append(
            Segment(
                start=start,
                source_start=source_start,
                source_end=source_end,
            )
        )

    def _get_segment_text(
        self,
        segment: Segment | SeedSegment,
    ) -> str:
        """
        Gets the text of a segment that overlaps with the area specified by `start` and `end`.
        """
        cached = self._cache.get(segment)
        if cached is not None:
            return cached

        if isinstance(segment, SeedSegment):
            result = segment.text
            self._cache[segment] = result
            return result

        source_segments: Final[list[SeedSegment | Segment]] = []
        added = False
        for seg in self._segments:
            if (isinstance(seg, SeedSegment) and segment.source_start < len(seg)) or (
                isinstance(seg, Segment)
                and seg.overlaps(segment.source_start, segment.source_end)
            ):
                source_segments.append(seg)
                added = True
            elif added:
                break

        source_segments_text = ""
        for source_segment in source_segments:
            sub_start = source_segment.start
            sub_end = source_segment.start + len(source_segment)
            start = max(sub_start, segment.source_start) - sub_start
            end = min(sub_end, segment.source_end) - sub_start
            sub_text = self._get_segment_text(source_segment)[start:end]
            source_segments_text += sub_text

        result = source_segments_text[::-1]
        self._cache[segment] = result
        return result

    def part1(self, start: int, length: int) -> str:
        password_text: Final = "".join(
            self._get_segment_text(segment) for segment in self._segments
        )
        password_slice: Final = password_text[start : start + length]
        return password_slice

    def part2(self, start: int, length: int) -> str:
        for segment in self._segments:
            if start in range(segment.start, segment.start + len(segment)):
                offset = start - segment.start
                text = self._get_segment_text(segment)
                return text[offset : offset + length]
        raise RuntimeError("Solution not found")

    def __len__(self) -> int:
        last_segment: Final = self._segments[-1]
        return last_segment.start + len(last_segment)


# SEED = "abcde"
# PASSWORD_LENGTH = 8
# PASSWORD_START = 100000000000000 + 60 - 1
SEED = "nbwqgjfk"
PASSWORD_LENGTH = 16
PASSWORD_START = 100000000000000 + 1309 - 1


def main() -> None:
    password: Final = Password(seed=SEED)
    password.create_segments(PASSWORD_START + PASSWORD_LENGTH)
    # print(f"Part 1: {password.part1(start=PASSWORD_START, length=PASSWORD_LENGTH)}")
    print(f"Part 2: {password.part2(start=PASSWORD_START, length=PASSWORD_LENGTH)}")


if __name__ == "__main__":
    main()
