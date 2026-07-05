"""Génération de sauvegardes GVAS d'exemple.

Construit un conteneur GVAS cohérent à partir de la liste de champs d'un plugin.
Cela permet de tester et de démontrer toute la chaîne (analyse -> édition ->
export) sans disposer d'une vraie sauvegarde PS5 déchiffrée, et de valider le
schéma d'un plugin.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..plugins.base import EditableField, FieldType
from .gvas import GvasFile, Property, build_minimal

_KIND_TO_PROPERTY = {
    FieldType.INT: ("IntProperty", 0),
    FieldType.FLOAT: ("FloatProperty", 0.0),
    FieldType.BOOL: ("BoolProperty", False),
    FieldType.STRING: ("StrProperty", ""),
    FieldType.ENUM: ("StrProperty", ""),
}


def _leaf_property(name: str, field_def: EditableField, value: Any) -> Property:
    ptype, default = _KIND_TO_PROPERTY.get(field_def.kind, ("IntProperty", 0))
    return Property(name=name, type=ptype, value=default if value is None else value)


def build_sample_from_fields(
    fields: List[EditableField],
    values: Optional[Dict[str, Any]] = None,
    save_game_class: str = "SaveGame_Kakarot",
) -> GvasFile:
    """Construit un GVAS contenant toutes les propriétés des champs fournis.

    Les chemins ``A.B`` produisent une ``StructProperty`` ``A`` contenant la
    propriété feuille ``B``. Les chemins simples produisent une propriété au
    niveau racine.
    """
    values = values or {}
    gvas = build_minimal(save_game_class)
    structs: Dict[str, Property] = {}

    for fd in fields:
        head, sep, leaf = fd.path.partition(".")
        val = values.get(fd.path)
        if not sep:
            gvas.properties.append(_leaf_property(head, fd, val))
            continue
        struct = structs.get(head)
        if struct is None:
            struct = Property(
                name=head,
                type="StructProperty",
                struct_name=f"{head}Struct",
                struct_guid=b"\x00" * 16,
                value=[],
            )
            structs[head] = struct
            gvas.properties.append(struct)
        struct.value.append(_leaf_property(leaf, fd, val))

    return gvas
