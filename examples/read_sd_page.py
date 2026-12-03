"""Inspect a synthetic or sanitized SD reply payload with no network traffic."""
import argparse
from pathlib import Path

from v360_client.archive import parse_archive_page


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("hex_file", type=Path)
    args = parser.parse_args()
    print(parse_archive_page(bytes.fromhex(args.hex_file.read_text())))


if __name__ == "__main__":
    main()
