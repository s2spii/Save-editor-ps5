"""Interface en ligne de commande de l'éditeur de sauvegardes PS5.

La CLI expose l'intégralité du noyau sans dépendre d'un affichage graphique :
analyse, listing des champs, lecture/écriture, contrôle d'intégrité, export et
génération d'échantillons. Elle sert aussi de surface de test de non-régression.

Exemples :
    ps5-save-editor info sauvegarde.sav
    ps5-save-editor fields sauvegarde.sav
    ps5-save-editor set sauvegarde.sav PlayerData.Zeni 999999 -o modifie.sav
    ps5-save-editor integrity sauvegarde.sav
    ps5-save-editor make-sample demo.sav
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .core.samplegen import build_sample_from_fields
from .core.session import SaveEditError, SaveSession
from .plugins.registry import build_default_registry


def _new_session() -> SaveSession:
    return SaveSession(registry=build_default_registry())


def _print_json(obj) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


def cmd_plugins(args: argparse.Namespace) -> int:
    registry = build_default_registry()
    _print_json(
        [
            {
                "game_id": p.game_id,
                "display_name": p.display_name,
                "fields": len(p.fields()),
                "detection_hints": p.detection_hints,
            }
            for p in registry.all()
        ]
    )
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    session = _new_session()
    session.load(Path(args.save), plugin_id=args.plugin)
    _print_json(session.metadata())
    return 0


def cmd_fields(args: argparse.Namespace) -> int:
    session = _new_session()
    session.load(Path(args.save), plugin_id=args.plugin)
    views = session.field_views()
    if not views:
        print("Aucun profil de jeu détecté : aucun champ éditable.", file=sys.stderr)
        return 2
    out = []
    for v in views:
        out.append(
            {
                "path": v.field.path,
                "label": v.field.label,
                "category": v.field.category,
                "kind": v.field.kind,
                "value": v.value,
                "present": v.present,
                "min": v.field.minimum,
                "max": v.field.maximum,
            }
        )
    _print_json(out)
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    session = _new_session()
    session.load(Path(args.save), plugin_id=args.plugin)
    value = session.gvas.get_value(args.path)
    if value is None and session.gvas.get(args.path) is None:
        print(f"Propriété absente : {args.path}", file=sys.stderr)
        return 2
    _print_json({"path": args.path, "value": value})
    return 0


def _parse_value(raw: str):
    """Interprète une valeur CLI (int, float, bool ou chaîne)."""
    low = raw.lower()
    if low in ("true", "vrai"):
        return True
    if low in ("false", "faux"):
        return False
    try:
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        pass
    return raw


def cmd_set(args: argparse.Namespace) -> int:
    session = _new_session()
    session.load(Path(args.save), plugin_id=args.plugin)

    # Deux formes acceptées : « CHEMIN=VALEUR ... » ou « CHEMIN VALEUR ».
    assignments = args.assignments
    if len(assignments) == 2 and "=" not in assignments[0]:
        pairs = [(assignments[0], assignments[1])]
    else:
        pairs = []
        for a in assignments:
            if "=" not in a:
                print(f"Affectation invalide (attendu CHEMIN=VALEUR) : {a}", file=sys.stderr)
                return 2
            path, _, raw = a.partition("=")
            pairs.append((path.strip(), raw.strip()))

    for path, raw in pairs:
        session.set_field(path, _parse_value(raw))

    target = Path(args.output) if args.output else Path(args.save)
    overwrite = args.output is None or args.overwrite_source
    result = session.export(target, backup=not args.no_backup, overwrite_source=overwrite)
    _print_json({"changes": len(pairs), "export": result})
    return 0


def cmd_integrity(args: argparse.Namespace) -> int:
    session = _new_session()
    session.load(Path(args.save), plugin_id=args.plugin)
    report = session.integrity()
    _print_json(
        {
            "is_gvas": report.is_gvas,
            "roundtrip_ok": report.roundtrip_ok,
            "property_count": report.property_count,
            "original_sha256": report.original_sha256,
            "reserialized_sha256": report.reserialized_sha256,
            "message": report.message,
        }
    )
    return 0 if report.ok else 1


def cmd_export(args: argparse.Namespace) -> int:
    session = _new_session()
    session.load(Path(args.save), plugin_id=args.plugin)
    result = session.export(
        Path(args.output),
        backup=not args.no_backup,
        overwrite_source=args.overwrite_source,
    )
    _print_json(result)
    return 0


def cmd_make_sample(args: argparse.Namespace) -> int:
    registry = build_default_registry()
    plugin = registry.get(args.plugin)
    if plugin is None:
        print(f"Plugin inconnu : {args.plugin}", file=sys.stderr)
        return 2
    gvas = build_sample_from_fields(plugin.fields())
    Path(args.output).write_bytes(gvas.serialize())
    print(f"Échantillon écrit : {args.output} ({len(plugin.fields())} champs)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ps5-save-editor",
        description="Éditeur de sauvegardes PS5 (module Dragon Ball Z: Kakarot).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("plugins", help="Liste les modules de jeu disponibles.")
    p.set_defaults(func=cmd_plugins)

    common = {"plugin": dict(default=None, help="Forcer un plugin (game_id).")}

    p = sub.add_parser("info", help="Affiche les métadonnées d'une sauvegarde.")
    p.add_argument("save")
    p.add_argument("--plugin", **common["plugin"])
    p.set_defaults(func=cmd_info)

    p = sub.add_parser("fields", help="Liste les champs éditables et leurs valeurs.")
    p.add_argument("save")
    p.add_argument("--plugin", **common["plugin"])
    p.set_defaults(func=cmd_fields)

    p = sub.add_parser("get", help="Lit la valeur d'une propriété.")
    p.add_argument("save")
    p.add_argument("path")
    p.add_argument("--plugin", **common["plugin"])
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("set", help="Modifie un ou plusieurs champs puis exporte.")
    p.add_argument("save")
    p.add_argument(
        "assignments",
        nargs="+",
        help="Affectations « CHEMIN=VALEUR » (ou « CHEMIN VALEUR »).",
    )
    p.add_argument("-o", "--output", default=None, help="Fichier de sortie.")
    p.add_argument("--overwrite-source", action="store_true", help="Autoriser l'écrasement de la source.")
    p.add_argument("--no-backup", action="store_true", help="Ne pas créer de backup.")
    p.add_argument("--plugin", **common["plugin"])
    p.set_defaults(func=cmd_set)

    p = sub.add_parser("integrity", help="Vérifie l'intégrité (aller-retour sans perte).")
    p.add_argument("save")
    p.add_argument("--plugin", **common["plugin"])
    p.set_defaults(func=cmd_integrity)

    p = sub.add_parser("export", help="Réécrit la sauvegarde (reconstitution du fichier).")
    p.add_argument("save")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--overwrite-source", action="store_true")
    p.add_argument("--no-backup", action="store_true")
    p.add_argument("--plugin", **common["plugin"])
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("make-sample", help="Génère une sauvegarde d'exemple.")
    p.add_argument("output")
    p.add_argument("--plugin", default="dbz_kakarot")
    p.set_defaults(func=cmd_make_sample)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except SaveEditError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"Fichier introuvable : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
