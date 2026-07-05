"""Tests du plugin DBZ Kakarot et de la validation des champs."""

from ps5_save_editor.plugins.base import EditableField, FieldType
from ps5_save_editor.plugins.registry import build_default_registry


def test_registry_contains_kakarot():
    registry = build_default_registry()
    assert registry.get("dbz_kakarot") is not None


def test_plugin_exposes_fields():
    plugin = build_default_registry().get("dbz_kakarot")
    fields = plugin.fields()
    assert len(fields) > 0
    paths = {f.path for f in fields}
    assert "PlayerData.Zeni" in paths


def test_field_validation_bounds():
    f = EditableField(path="x", label="x", kind=FieldType.INT, minimum=0, maximum=100)
    assert f.validate(50)[0] is True
    assert f.validate(-1)[0] is False
    assert f.validate(101)[0] is False
    assert f.validate("abc")[0] is False


def test_field_choices():
    f = EditableField(path="x", label="x", kind=FieldType.INT, choices=[1, 2, 3])
    assert f.validate(2)[0] is True
    assert f.validate(4)[0] is False


def test_field_coerce():
    f = EditableField(path="x", label="x", kind=FieldType.FLOAT)
    assert f.coerce("2.5") == 2.5
