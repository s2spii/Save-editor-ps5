"""Tests de bout en bout de la CLI (surface de non-régression)."""

import json

from ps5_save_editor.cli import main


def _make_sample(path):
    assert main(["make-sample", str(path)]) == 0


def test_make_sample_and_info(tmp_path, capsys):
    save = tmp_path / "demo.sav"
    _make_sample(save)
    capsys.readouterr()

    assert main(["info", str(save)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["plugin"]["game_id"] == "dbz_kakarot"


def test_fields_lists_editable(tmp_path, capsys):
    save = tmp_path / "demo.sav"
    _make_sample(save)
    capsys.readouterr()

    assert main(["fields", str(save)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert any(f["path"] == "PlayerData.Zeni" for f in out)


def test_set_and_get_roundtrip(tmp_path, capsys):
    save = tmp_path / "demo.sav"
    out_file = tmp_path / "out.sav"
    _make_sample(save)
    capsys.readouterr()

    rc = main(["set", str(save), "PlayerData.Zeni=424242", "-o", str(out_file)])
    assert rc == 0

    capsys.readouterr()
    assert main(["get", str(out_file), "PlayerData.Zeni"]) == 0
    got = json.loads(capsys.readouterr().out)
    assert got["value"] == 424242


def test_integrity_command(tmp_path, capsys):
    save = tmp_path / "demo.sav"
    _make_sample(save)
    capsys.readouterr()
    assert main(["integrity", str(save)]) == 0


def test_plugins_command(capsys):
    assert main(["plugins"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert any(p["game_id"] == "dbz_kakarot" for p in out)


def test_set_rejects_invalid_value(tmp_path, capsys):
    save = tmp_path / "demo.sav"
    out_file = tmp_path / "out.sav"
    _make_sample(save)
    capsys.readouterr()
    # Zeni négatif -> sous le minimum -> échec de validation -> code retour 1.
    rc = main(["set", str(save), "PlayerData.Zeni=-1", "-o", str(out_file)])
    assert rc == 1
