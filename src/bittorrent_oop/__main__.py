"""Command-line interface."""

import argparse
import sys

from . import __version__
from .errors import TorrentError
from .metainfo import Metainfo


def main(argv: list[str] | None = None) -> int:
    """Show information about a .torrent file."""
    parser = argparse.ArgumentParser(prog="bittorrent-oop")
    parser.add_argument("torrent", help="path to a .torrent file")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)

    try:
        meta = Metainfo.from_file(args.torrent)
    except TorrentError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(f"Name:      {meta.name}")
    print(f"Size:      {meta.length} bytes")
    print(f"Pieces:    {meta.num_pieces} x {meta.piece_length} bytes")
    print(f"Tracker:   {meta.announce}")
    print(f"Info hash: {meta.info_hash.hex()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
