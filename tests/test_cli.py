from bittorrent_oop.__main__ import main


def test_prints_torrent_info(make_torrent, tmp_path, capsys):
    path = tmp_path / "test.torrent"
    path.write_bytes(make_torrent(bytes(100)))
    assert main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "file.bin" in out
    assert "100 bytes" in out


def test_invalid_file(tmp_path, capsys):
    path = tmp_path / "bad.torrent"
    path.write_bytes(b"not a torrent")
    assert main([str(path)]) == 1
    assert "Error:" in capsys.readouterr().err
