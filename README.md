# bittorrent-oop

A BitTorrent client in Python, written for an object-oriented programming course.
Single-file torrents, HTTP tracker, download only (BEP 3). Standard library only.

## Requirements

Python 3.11+ on Windows, Linux or macOS.

## Install and run

Download the `.whl` file from [Releases](../../releases), then:

```
pip install bittorrent_oop-<version>-py3-none-any.whl
bittorrent-oop file.torrent
```

## Development

```
pip install -e ".[dev]"
pytest
ruff check .
```

CI runs tests on every push to `main`. Pushing a `vX.Y.Z` tag builds the package
and publishes it as a GitHub release.

## Use of LLM

This project was developed with help from LLM (Claude). Details are in the commit
messages.