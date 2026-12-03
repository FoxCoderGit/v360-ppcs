import argparse
import json
from pathlib import Path
import threading

from v360_client.live import LiveSession
from v360_client.native import PPCSBridge


def capture(profile, runtime, output, duration):
    session = LiveSession(**profile, bridge_factory=lambda: PPCSBridge(runtime))
    stop = threading.Event()
    timer = threading.Timer(duration, stop.set)
    frames = size = 0
    codec = None
    with session:
        with output.open("xb") as stream:
            timer.start()
            try:
                for frame in session.frames(stop):
                    if frame.kind != "video" or frame.video_codec is None:
                        continue
                    if codec is None:
                        codec = frame.video_codec
                    elif codec != frame.video_codec:
                        raise ValueError("Video codec changed during capture")
                    size += len(frame.payload)
                    if size > 64 * 1024 * 1024:
                        raise ValueError("Capture exceeded 64 MiB")
                    stream.write(frame.payload)
                    frames += 1
            finally:
                timer.cancel()
    if frames == 0:
        raise ValueError("No keyframe received during capture")
    return {"codec": codec, "video_frames": frames, "bytes_written": size}


def main():
    parser = argparse.ArgumentParser(description="Capture video from your configured V360 camera")
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, default=Path("/opt/v360/runtime"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=15, choices=range(1, 121), metavar="1..120")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file")
    try:
        config = json.loads(args.profile.read_text(encoding="utf-8"))
        if not isinstance(config, dict) or set(config) != {
            "did", "password", "user_id", "initialize_profile", "device_profile"
        }:
            raise ValueError("Invalid profile fields")
        result = capture(config, args.runtime.resolve(), args.output, args.seconds)
    except (TypeError, ValueError, OSError) as exc:
        parser.exit(1, f"{type(exc).__name__}: capture did not complete\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
