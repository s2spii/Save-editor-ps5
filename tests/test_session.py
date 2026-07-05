"""Tests du moteur de modification, backup, undo/redo, intégrité et export."""

import pytest

from ps5_save_editor.core.samplegen import build_sample_from_fields
from ps5_save_editor.core.session import SaveEditError, SaveSession
from ps5_save_editor.plugins.registry import build_default_registry


@pytest.fixture
def sample_save(tmp_path):
    registry = build_default_registry()
    plugin = registry.get("dbz_kakarot")
    gvas = build_sample_from_fields(plugin.fields())
    path = tmp_path / "kakarot.sav"
    path.write_bytes(gvas.serialize())
    return path


def test_detection_and_metadata(sample_save):
    session = SaveSession()
    session.load(sample_save)
    meta = session.metadata()
    assert meta["plugin"]["game_id"] == "dbz_kakarot"
    assert meta["plugin"]["detected"] is True


def test_edit_with_validation(sample_save):
    session = SaveSession()
    session.load(sample_save)
    session.set_field("PlayerData.Zeni", 500000)
    assert session.gvas.get_value("PlayerData.Zeni") == 500000


def test_validation_rejects_out_of_range(sample_save):
    session = SaveSession()
    session.load(sample_save)
    with pytest.raises(SaveEditError):
        session.set_field("PlayerData.Zeni", -5)  # sous le minimum


def test_validation_rejects_unknown_field(sample_save):
    session = SaveSession()
    session.load(sample_save)
    with pytest.raises(SaveEditError):
        session.set_field("Inexistant.Champ", 1)


def test_undo_redo(sample_save):
    session = SaveSession()
    session.load(sample_save)
    session.set_field("PartyLeader.Level", 99)
    assert session.gvas.get_value("PartyLeader.Level") == 99
    session.undo()
    assert session.gvas.get_value("PartyLeader.Level") == 0  # valeur par défaut de l'échantillon
    session.redo()
    assert session.gvas.get_value("PartyLeader.Level") == 99


def test_export_creates_backup_and_refuses_source_overwrite(sample_save, tmp_path):
    session = SaveSession()
    session.load(sample_save)
    session.set_field("PlayerData.Zeni", 12345)

    # Refus d'écraser la source sans confirmation explicite.
    with pytest.raises(SaveEditError):
        session.export(sample_save)

    out = tmp_path / "modifie.sav"
    result = session.export(out, backup=True)
    assert out.exists()
    assert result["backup"] is not None

    # La sauvegarde exportée relit bien la nouvelle valeur.
    session2 = SaveSession()
    session2.load(out)
    assert session2.gvas.get_value("PlayerData.Zeni") == 12345


def test_integrity_roundtrip_ok(sample_save):
    session = SaveSession()
    session.load(sample_save)
    report = session.integrity()
    assert report.ok


def test_prefix_preserved_on_export(sample_save, tmp_path):
    # Ajoute un préfixe propriétaire devant le conteneur GVAS.
    raw = sample_save.read_bytes()
    wrapped = b"\xDE\xAD\xBE\xEF" + raw
    wrapped_path = tmp_path / "wrapped.sav"
    wrapped_path.write_bytes(wrapped)

    session = SaveSession()
    session.load(wrapped_path)
    assert session.prefix == b"\xDE\xAD\xBE\xEF"
    session.set_field("PlayerData.Zeni", 777)

    out = tmp_path / "wrapped_out.sav"
    session.export(out, backup=False)
    assert out.read_bytes()[:4] == b"\xDE\xAD\xBE\xEF"
