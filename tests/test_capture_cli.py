from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from client.__main__ import capture
from v360_client.protocol import Frame


class CaptureTests(unittest.TestCase):
    def test_capture_filters_audio_and_preserves_original_annex_b_bytes(self):
        session = MagicMock()
        first = Frame("video", 1, 1, b"\0\0\1\x67")
        audio = Frame("audio", 1, 0, b"synthetic-audio")
        delta = Frame("video", 1, 2, b"\0\0\1\x41")
        session.frames.return_value = iter((first, audio, delta))
        with TemporaryDirectory() as directory, patch("client.__main__.LiveSession", return_value=session):
            path = Path(directory) / "video.es"
            result = capture({}, Path(directory), path, 1)
            self.assertEqual(path.read_bytes(), first.payload + delta.payload)
            self.assertEqual(result, {"codec": "h264", "video_frames": 2, "bytes_written": 8})
            with self.assertRaises(FileExistsError):
                capture({}, Path(directory), path, 1)
        self.assertEqual(session.__exit__.call_count, 2)
