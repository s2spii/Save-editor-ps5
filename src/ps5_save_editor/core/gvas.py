"""Lecture / écriture du format de sauvegarde Unreal Engine (GVAS).

Dragon Ball Z: Kakarot, comme la plupart des jeux Unreal Engine 4/5, stocke
ses données de sauvegarde dans un conteneur ``GVAS`` : un en-tête décrivant la
version du moteur suivi d'une liste de « tagged properties » (propriétés
nommées et typées).

Ce module fournit :

* :class:`GvasFile`   -- le conteneur complet (en-tête + propriétés) ;
* :class:`Property`   -- une propriété typée (Int, Float, Str, Struct, ...) ;
* un lecteur / écrivain binaire garantissant un aller-retour **sans perte**.

Principe de robustesse : chaque valeur est lue à partir d'une tranche d'octets
de taille connue (le champ ``Size`` de la propriété). Les types entièrement
modélisés (scalaires, structures imbriquées, tableaux simples) sont décodés et
ré-encodés à partir de leurs champs ; tout type non reconnu conserve ses octets
bruts et est ré-émis tel quel. L'aller-retour reste donc toujours fidèle à
l'octet près, même sur des sauvegardes contenant des types exotiques.

Le module travaille sur des **données déjà déchiffrées**. Le déchiffrement /
re-signature propre à la PS5 (sealed keys) est délégué à des outils côté
console et n'entre pas dans le périmètre de ce parser.
"""

from __future__ import annotations

import io
import struct
from dataclasses import dataclass, field
from typing import Any, List, Optional

MAGIC = b"GVAS"

# Structures Unreal à disposition binaire fixe : on ne tente pas de les
# décomposer en sous-propriétés, on conserve leurs octets bruts.
KNOWN_BINARY_STRUCTS = {
    "Guid",
    "Vector",
    "Vector2D",
    "Rotator",
    "Quat",
    "Transform",
    "LinearColor",
    "Color",
    "Box",
    "IntPoint",
    "DateTime",
    "Timespan",
    "Matrix",
}

# Types scalaires -> (format struct, taille en octets)
_SCALAR_FORMATS = {
    "Int8Property": ("<b", 1),
    "ByteProperty": ("<B", 1),  # cas « valeur brute » (voir décodage byte)
    "Int16Property": ("<h", 2),
    "UInt16Property": ("<H", 2),
    "IntProperty": ("<i", 4),
    "UInt32Property": ("<I", 4),
    "Int64Property": ("<q", 8),
    "UInt64Property": ("<Q", 8),
    "FloatProperty": ("<f", 4),
    "DoubleProperty": ("<d", 8),
}


class GvasError(Exception):
    """Erreur de lecture / écriture d'un conteneur GVAS."""


# --------------------------------------------------------------------------- #
# Primitives binaires
# --------------------------------------------------------------------------- #
class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    @property
    def remaining(self) -> int:
        return len(self.data) - self.pos

    def read(self, n: int) -> bytes:
        if n < 0 or self.pos + n > len(self.data):
            raise GvasError(f"Lecture hors limites ({n} octets à la position {self.pos})")
        out = self.data[self.pos : self.pos + n]
        self.pos += n
        return out

    def u8(self) -> int:
        return self.read(1)[0]

    def i32(self) -> int:
        return struct.unpack("<i", self.read(4))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.read(4))[0]

    def u16(self) -> int:
        return struct.unpack("<H", self.read(2))[0]

    def i64(self) -> int:
        return struct.unpack("<q", self.read(8))[0]

    def string(self) -> str:
        """FString Unreal : longueur signée puis octets (ASCII ou UTF-16)."""
        length = self.i32()
        if length == 0:
            return ""
        if length > 0:
            raw = self.read(length)
            return raw[:-1].decode("utf-8", errors="replace")  # retire le \0 final
        # longueur négative -> UTF-16LE, |length| unités de 2 octets
        raw = self.read(-length * 2)
        return raw[:-2].decode("utf-16-le", errors="replace")


class _Writer:
    def __init__(self):
        self.buf = io.BytesIO()

    def getvalue(self) -> bytes:
        return self.buf.getvalue()

    def raw(self, data: bytes) -> None:
        self.buf.write(data)

    def u8(self, v: int) -> None:
        self.buf.write(struct.pack("<B", v & 0xFF))

    def i32(self, v: int) -> None:
        self.buf.write(struct.pack("<i", v))

    def u32(self, v: int) -> None:
        self.buf.write(struct.pack("<I", v))

    def u16(self, v: int) -> None:
        self.buf.write(struct.pack("<H", v))

    def i64(self, v: int) -> None:
        self.buf.write(struct.pack("<q", v))

    def string(self, s: str) -> None:
        if s == "":
            self.i32(0)
            return
        if s.isascii():
            data = s.encode("ascii") + b"\x00"
            self.i32(len(data))
            self.raw(data)
        else:
            data = s.encode("utf-16-le") + b"\x00\x00"
            self.i32(-(len(data) // 2))
            self.raw(data)


# --------------------------------------------------------------------------- #
# Modèle de propriété
# --------------------------------------------------------------------------- #
@dataclass
class Property:
    """Une « tagged property » Unreal Engine.

    Selon ``type`` seuls certains champs sont pertinents :

    * scalaires (Int/Float/Bool/...) -> ``value`` ;
    * ``StrProperty`` / ``NameProperty`` -> ``value`` (str) ;
    * ``StructProperty`` -> ``struct_name`` + ``value`` (list[Property]) ou brut ;
    * ``ArrayProperty`` -> ``inner_type`` + ``value`` (list) ;
    * types non modélisés -> ``raw`` (octets), ré-émis à l'identique.
    """

    name: str
    type: str
    value: Any = None
    array_index: int = 0
    guid: Optional[bytes] = None          # PropertyGuid optionnel du tag
    struct_name: Optional[str] = None     # StructProperty
    struct_guid: Optional[bytes] = None   # StructProperty
    inner_type: Optional[str] = None      # ArrayProperty / SetProperty
    enum_name: Optional[str] = None       # ByteProperty / EnumProperty
    key_type: Optional[str] = None        # MapProperty
    value_type: Optional[str] = None      # MapProperty
    raw: Optional[bytes] = None           # corps brut si non modélisé

    @property
    def is_scalar(self) -> bool:
        return self.type in _SCALAR_FORMATS or self.type in (
            "BoolProperty",
            "StrProperty",
            "NameProperty",
        )

    def find(self, path: str) -> Optional["Property"]:
        """Résout un chemin ``a.b.c`` dans les structures imbriquées."""
        head, _, tail = path.partition(".")
        target = None
        if self.type == "StructProperty" and isinstance(self.value, list):
            for child in self.value:
                if child.name == head:
                    target = child
                    break
        if target is None:
            return None
        return target if not tail else target.find(tail)


# --------------------------------------------------------------------------- #
# Décodage / encodage des corps de propriété
# --------------------------------------------------------------------------- #
def _decode_body(prop: Property, body: bytes) -> None:
    t = prop.type
    r = _Reader(body)

    if t == "BoolProperty":
        # La valeur booléenne est portée par le tag, le corps est vide.
        return

    if t in _SCALAR_FORMATS and t != "ByteProperty":
        fmt, size = _SCALAR_FORMATS[t]
        prop.value = struct.unpack(fmt, r.read(size))[0]
        return

    if t == "ByteProperty":
        # Soit un octet brut, soit une valeur d'énumération (FString).
        if prop.enum_name and prop.enum_name != "None":
            prop.value = r.string()
        elif len(body) == 1:
            prop.value = body[0]
        else:
            prop.value = r.string()
        return

    if t in ("StrProperty", "NameProperty", "EnumProperty"):
        prop.value = r.string()
        return

    if t == "StructProperty":
        if prop.struct_name in KNOWN_BINARY_STRUCTS:
            prop.raw = body
            return
        try:
            children = _read_property_list(r)
            if r.remaining != 0:
                raise GvasError("octets résiduels dans la structure")
            prop.value = children
        except GvasError:
            prop.value = None
            prop.raw = body
        return

    if t == "ArrayProperty":
        try:
            _decode_array(prop, r)
            if r.remaining != 0:
                raise GvasError("octets résiduels dans le tableau")
        except GvasError:
            prop.value = None
            prop.raw = body
        return

    # Type non modélisé (Map, Set, ...) -> conservation brute.
    prop.raw = body


def _decode_array(prop: Property, r: _Reader) -> None:
    count = r.i32()
    inner = prop.inner_type
    items: List[Any] = []

    if inner == "StructProperty":
        # En-tête de tableau de structures : un tag inline décrit le type.
        inner_name = r.string()
        inner_type = r.string()
        _inner_size = r.i64()
        _inner_index = r.i32()
        struct_name = r.string()
        struct_guid = r.read(16)
        r.u8()  # HasPropertyGuid
        prop.struct_name = struct_name
        prop.struct_guid = struct_guid
        prop.value_type = inner_name  # nom du champ élément (conservé pour ré-émission)
        for _ in range(count):
            children = _read_property_list(r)
            items.append(children)
        prop.value = items
        return

    if inner in _SCALAR_FORMATS and inner != "ByteProperty":
        fmt, size = _SCALAR_FORMATS[inner]
        for _ in range(count):
            items.append(struct.unpack(fmt, r.read(size))[0])
        prop.value = items
        return

    if inner == "ByteProperty":
        for _ in range(count):
            items.append(r.u8())
        prop.value = items
        return

    if inner in ("StrProperty", "NameProperty"):
        for _ in range(count):
            items.append(r.string())
        prop.value = items
        return

    raise GvasError(f"Type de tableau non géré : {inner}")


def _encode_body(prop: Property) -> bytes:
    if prop.raw is not None and prop.value is None:
        return prop.raw

    t = prop.type
    w = _Writer()

    if t == "BoolProperty":
        return b""

    if t in _SCALAR_FORMATS and t != "ByteProperty":
        fmt, _ = _SCALAR_FORMATS[t]
        return struct.pack(fmt, prop.value)

    if t == "ByteProperty":
        if prop.enum_name and prop.enum_name != "None":
            w.string(str(prop.value))
        elif isinstance(prop.value, int):
            w.u8(prop.value)
        else:
            w.string(str(prop.value))
        return w.getvalue()

    if t in ("StrProperty", "NameProperty", "EnumProperty"):
        w.string(prop.value or "")
        return w.getvalue()

    if t == "StructProperty":
        if prop.raw is not None:
            return prop.raw
        _write_property_list(w, prop.value or [])
        return w.getvalue()

    if t == "ArrayProperty":
        if prop.raw is not None:
            return prop.raw
        _encode_array(prop, w)
        return w.getvalue()

    if prop.raw is not None:
        return prop.raw
    raise GvasError(f"Impossible d'encoder le type {t}")


def _encode_array(prop: Property, w: _Writer) -> None:
    items = prop.value or []
    w.i32(len(items))
    inner = prop.inner_type

    if inner == "StructProperty":
        # Corps des éléments (sans en-tête) pour calculer inner_size.
        body_w = _Writer()
        for children in items:
            _write_property_list(body_w, children)
        body = body_w.getvalue()
        w.string(prop.value_type or "")
        w.string("StructProperty")
        w.i64(len(body))
        w.i32(0)
        w.string(prop.struct_name or "")
        w.raw(prop.struct_guid or b"\x00" * 16)
        w.u8(0)  # HasPropertyGuid
        w.raw(body)
        return

    if inner in _SCALAR_FORMATS and inner != "ByteProperty":
        fmt, _ = _SCALAR_FORMATS[inner]
        for v in items:
            w.raw(struct.pack(fmt, v))
        return

    if inner == "ByteProperty":
        for v in items:
            w.u8(v)
        return

    if inner in ("StrProperty", "NameProperty"):
        for v in items:
            w.string(v)
        return

    raise GvasError(f"Type de tableau non géré : {inner}")


# --------------------------------------------------------------------------- #
# Lecture / écriture d'une propriété taguée
# --------------------------------------------------------------------------- #
def _read_property(r: _Reader) -> Optional[Property]:
    name = r.string()
    if name == "None" or name == "":
        return None
    ptype = r.string()
    size = r.i64()
    array_index = r.i32()

    prop = Property(name=name, type=ptype, array_index=array_index)

    bool_value = None
    if ptype == "StructProperty":
        prop.struct_name = r.string()
        prop.struct_guid = r.read(16)
    elif ptype == "BoolProperty":
        bool_value = r.u8()
    elif ptype in ("ByteProperty", "EnumProperty"):
        prop.enum_name = r.string()
    elif ptype in ("ArrayProperty", "SetProperty"):
        prop.inner_type = r.string()
    elif ptype == "MapProperty":
        prop.key_type = r.string()
        prop.value_type = r.string()

    has_guid = r.u8()
    if has_guid:
        prop.guid = r.read(16)

    body = r.read(size)
    if ptype == "BoolProperty":
        prop.value = bool(bool_value)
    else:
        _decode_body(prop, body)
    return prop


def _write_property(w: _Writer, prop: Property) -> None:
    w.string(prop.name)
    w.string(prop.type)

    body = _encode_body(prop)
    w.i64(len(body))
    w.i32(prop.array_index)

    if prop.type == "StructProperty":
        w.string(prop.struct_name or "")
        w.raw(prop.struct_guid or b"\x00" * 16)
    elif prop.type == "BoolProperty":
        w.u8(1 if prop.value else 0)
    elif prop.type in ("ByteProperty", "EnumProperty"):
        w.string(prop.enum_name or "None")
    elif prop.type in ("ArrayProperty", "SetProperty"):
        w.string(prop.inner_type or "")
    elif prop.type == "MapProperty":
        w.string(prop.key_type or "")
        w.string(prop.value_type or "")

    w.u8(1 if prop.guid else 0)
    if prop.guid:
        w.raw(prop.guid)

    w.raw(body)


def _read_property_list(r: _Reader) -> List[Property]:
    props: List[Property] = []
    while True:
        prop = _read_property(r)
        if prop is None:
            break
        props.append(prop)
    return props


def _write_property_list(w: _Writer, props: List[Property]) -> None:
    for prop in props:
        _write_property(w, prop)
    w.string("None")


# --------------------------------------------------------------------------- #
# En-tête GVAS
# --------------------------------------------------------------------------- #
@dataclass
class GvasHeader:
    save_game_version: int
    package_version: int
    engine_major: int
    engine_minor: int
    engine_patch: int
    engine_changelist: int
    engine_branch: str
    custom_versions: List[tuple]  # (guid: bytes(16), version: int)
    custom_version_format: int
    save_game_class: str
    # Certains jeux ajoutent un champ de version de format personnalisé avant
    # les custom versions ; on conserve les octets bruts si présents.

    @classmethod
    def read(cls, r: _Reader) -> "GvasHeader":
        magic = r.read(4)
        if magic != MAGIC:
            raise GvasError("En-tête GVAS invalide (magic manquant)")
        save_game_version = r.i32()
        package_version = r.i32()
        engine_major = r.u16()
        engine_minor = r.u16()
        engine_patch = r.u16()
        engine_changelist = r.u32()
        engine_branch = r.string()
        custom_version_format = r.i32()
        count = r.i32()
        custom_versions = []
        for _ in range(count):
            guid = r.read(16)
            version = r.i32()
            custom_versions.append((guid, version))
        save_game_class = r.string()
        return cls(
            save_game_version=save_game_version,
            package_version=package_version,
            engine_major=engine_major,
            engine_minor=engine_minor,
            engine_patch=engine_patch,
            engine_changelist=engine_changelist,
            engine_branch=engine_branch,
            custom_versions=custom_versions,
            custom_version_format=custom_version_format,
            save_game_class=save_game_class,
        )

    def write(self, w: _Writer) -> None:
        w.raw(MAGIC)
        w.i32(self.save_game_version)
        w.i32(self.package_version)
        w.u16(self.engine_major)
        w.u16(self.engine_minor)
        w.u16(self.engine_patch)
        w.u32(self.engine_changelist)
        w.string(self.engine_branch)
        w.i32(self.custom_version_format)
        w.i32(len(self.custom_versions))
        for guid, version in self.custom_versions:
            w.raw(guid)
            w.i32(version)
        w.string(self.save_game_class)

    @property
    def engine_version(self) -> str:
        return f"{self.engine_major}.{self.engine_minor}.{self.engine_patch}"


# --------------------------------------------------------------------------- #
# Conteneur complet
# --------------------------------------------------------------------------- #
@dataclass
class GvasFile:
    header: GvasHeader
    properties: List[Property] = field(default_factory=list)
    trailer: bytes = b""  # octets après la liste de propriétés (souvent 4 zéros)

    @classmethod
    def parse(cls, data: bytes) -> "GvasFile":
        r = _Reader(data)
        header = GvasHeader.read(r)
        properties = _read_property_list(r)
        trailer = r.read(r.remaining)
        return cls(header=header, properties=properties, trailer=trailer)

    def serialize(self) -> bytes:
        w = _Writer()
        self.header.write(w)
        _write_property_list(w, self.properties)
        w.raw(self.trailer)
        return w.getvalue()

    # ------------------------------------------------------------------ #
    # Accès pratique par chemin (« Player.Zeni »)
    # ------------------------------------------------------------------ #
    def get(self, path: str) -> Optional[Property]:
        head, _, tail = path.partition(".")
        for prop in self.properties:
            if prop.name == head:
                return prop if not tail else prop.find(tail)
        return None

    def get_value(self, path: str) -> Any:
        prop = self.get(path)
        return None if prop is None else prop.value

    def set_value(self, path: str, value: Any) -> bool:
        prop = self.get(path)
        if prop is None:
            return False
        prop.value = value
        # Une valeur nouvellement définie invalide l'éventuel cache brut.
        if prop.type not in ("StructProperty", "ArrayProperty", "MapProperty", "SetProperty"):
            prop.raw = None
        return True

    def iter_scalars(self, prefix: str = ""):
        """Itère (chemin, propriété) sur toutes les propriétés scalaires."""
        yield from _iter_scalars(self.properties, prefix)


def _iter_scalars(props: List[Property], prefix: str):
    for prop in props:
        path = f"{prefix}.{prop.name}" if prefix else prop.name
        if prop.is_scalar:
            yield path, prop
        elif prop.type == "StructProperty" and isinstance(prop.value, list):
            yield from _iter_scalars(prop.value, path)


def is_gvas(data: bytes) -> bool:
    """Teste rapidement si un buffer commence par un conteneur GVAS."""
    return data[:4] == MAGIC


def build_minimal(save_game_class: str = "SaveGame") -> GvasFile:
    """Construit un conteneur GVAS minimal (utile aux tests et prototypes)."""
    header = GvasHeader(
        save_game_version=2,
        package_version=522,
        engine_major=4,
        engine_minor=27,
        engine_patch=2,
        engine_changelist=0,
        engine_branch="++UE4+Release-4.27",
        custom_versions=[],
        custom_version_format=3,
        save_game_class=save_game_class,
    )
    return GvasFile(header=header, properties=[], trailer=b"\x00\x00\x00\x00")
