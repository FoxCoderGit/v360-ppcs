from pathlib import Path
import struct
import unittest

from v360_client.archive import parse_archive_page
from v360_client.protocol import build_command, PacketDecoder


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "sd-page.hex"


class ArchiveTests(unittest.TestCase):
    def test_parse_final_page_across_split_ppcs_chunks(self):
        payload = bytes.fromhex(FIXTURE.read_text())
        wire = build_command(793, payload)
        decoder = PacketDecoder("command")
        self.assertEqual(decoder.feed(wire[:25]), [])
        response, = decoder.feed(wire[25:])
        page = parse_archive_page(response.payload)
        self.assertEqual((page.channel, page.total, page.index), (2, 7, 3))
        self.assertTrue(page.is_final)
        entry, = page.entries
        self.assertEqual(entry.start.isoformat(), "2026-01-02T03:04:05")
        self.assertIsNone(entry.start.utcoffset())
        self.assertEqual((entry.weekday_raw, entry.event_raw, entry.status_raw,
                          entry.duration_raw), (6, 9, 8, -1))

    def test_reject_inconsistent_counts_and_invalid_calendar_date(self):
        payload = bytearray.fromhex(FIXTURE.read_text())
        bad_count = bytearray(payload)
        struct.pack_into("<I", bad_count, 12, 0xFFFFFFFF)
        payload[22] = 13
        for raw in (b"", bytes(bad_count), bytes(payload)):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_archive_page(raw)

    def test_empty_terminal_page(self):
        page = parse_archive_page(struct.pack("<IIIIBB2x", 0, 0, 0, 0, 0, 1))
        self.assertTrue(page.is_final)
        self.assertEqual(page.entries, ())
