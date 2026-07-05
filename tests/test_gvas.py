"""Tests du parser GVAS : aller-retour sans perte et types de propriétés."""

from ps5_save_editor.core.gvas import (
    GvasFile,
    Property,
    build_minimal,
    is_gvas,
)


def _sample_gvas() -> GvasFile:
    gvas = build_minimal("SaveGame_Test")
    gvas.properties.extend(
        [
            Property(name="Zeni", type="IntProperty", value=1000),
            Property(name="Ratio", type="FloatProperty", value=1.5),
            Property(name="Unlocked", type="BoolProperty", value=True),
            Property(name="Name", type="StrProperty", value="Goku"),
            Property(name="BigNumber", type="Int64Property", value=9_000_000_000),
            Property(
                name="Player",
                type="StructProperty",
                struct_name="PlayerStruct",
                struct_guid=b"\x00" * 16,
                value=[
                    Property(name="Level", type="IntProperty", value=42),
                    Property(name="Health", type="FloatProperty", value=250.0),
                ],
            ),
            Property(
                name="Scores",
                type="ArrayProperty",
                inner_type="IntProperty",
                value=[10, 20, 30],
            ),
        ]
    )
    return gvas


def test_roundtrip_is_lossless():
    original = _sample_gvas()
    data = original.serialize()
    assert is_gvas(data)

    reparsed = GvasFile.parse(data)
    assert reparsed.serialize() == data


def test_scalar_values_survive_roundtrip():
    data = _sample_gvas().serialize()
    g = GvasFile.parse(data)
    assert g.get_value("Zeni") == 1000
    assert abs(g.get_value("Ratio") - 1.5) < 1e-6
    assert g.get_value("Unlocked") is True
    assert g.get_value("Name") == "Goku"
    assert g.get_value("BigNumber") == 9_000_000_000


def test_nested_struct_access():
    g = GvasFile.parse(_sample_gvas().serialize())
    assert g.get_value("Player.Level") == 42
    assert g.get("Player.Health").value == 250.0


def test_array_property_roundtrip():
    g = GvasFile.parse(_sample_gvas().serialize())
    assert g.get_value("Scores") == [10, 20, 30]


def test_set_value_and_reserialize():
    g = GvasFile.parse(_sample_gvas().serialize())
    assert g.set_value("Zeni", 999999)
    assert g.set_value("Player.Level", 100)
    g2 = GvasFile.parse(g.serialize())
    assert g2.get_value("Zeni") == 999999
    assert g2.get_value("Player.Level") == 100


def test_unicode_string_roundtrip():
    gvas = build_minimal()
    gvas.properties.append(Property(name="Titre", type="StrProperty", value="Sangoku ★ 気"))
    g2 = GvasFile.parse(gvas.serialize())
    assert g2.get_value("Titre") == "Sangoku ★ 気"


def test_prefix_bytes_preserved_via_find():
    # Un conteneur précédé d'octets propriétaires doit rester localisable.
    data = b"\x01\x02\x03\x04" + _sample_gvas().serialize()
    idx = data.find(b"GVAS")
    assert idx == 4
    g = GvasFile.parse(data[idx:])
    assert g.get_value("Zeni") == 1000
