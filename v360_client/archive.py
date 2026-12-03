"""Decode V360 SDK SD replies without sending commands."""
from dataclasses import dataclass
from datetime import datetime
import struct


@dataclass(frozen=True)
class ArchiveEntry:
    start: datetime
    weekday_raw: int
    event_raw: int
    status_raw: int
    duration_raw: int


@dataclass(frozen=True)
class ArchivePage:
    channel: int
    total: int
    index: int
    end_flag: int
    entries: tuple[ArchiveEntry, ...]

    @property
    def is_final(self) -> bool:
        return self.end_flag == 1


def parse_archive_page(payload: bytes) -> ArchivePage:
    """Parse command 793. Dates carry no timezone and duration units are unverified."""
    if len(payload) < 20:
        raise ValueError("Truncated SD list header")
    channel, total, count, index, end_flag = struct.unpack_from("<IIIBB", payload, 4)
    if len(payload) != 20 + 12 * count:
        raise ValueError("SD list entries do not match the declared count")
    entries = []
    for offset in range(20, len(payload), 12):
        year, month, day, weekday, hour, minute, second, event, status, duration = (
            struct.unpack_from("<H8Bh", payload, offset)
        )
        entries.append(ArchiveEntry(datetime(year, month, day, hour, minute, second),
                                   weekday, event, status, duration))
    return ArchivePage(channel, total, index, end_flag, tuple(entries))
