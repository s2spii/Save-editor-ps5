# Spécification du format des plugins de jeu

Un plugin décrit les **règles spécifiques à un jeu** (case « Profil jeu »). Le
noyau ne connaît aucun jeu : ajouter un titre consiste à fournir un plugin, sans
modifier le noyau.

## 1. Deux façons de définir un plugin

### 1.1 Plugin piloté par schéma JSON (recommandé)

C'est l'approche du module DBZ Kakarot. Le plugin charge sa liste de champs
depuis un fichier JSON, ce qui permet de recalibrer les chemins de propriétés
sans recompiler.

Structure du schéma (`fields.json`) :

```json
{
  "game_id": "dbz_kakarot",
  "display_name": "Dragon Ball Z: Kakarot",
  "schema_version": 1,
  "detection_hints": ["Kakarot", "DBZ", "DragonBall"],
  "fields": [
    {
      "path": "PlayerData.Zeni",
      "label": "Zeni (argent)",
      "category": "Ressources",
      "kind": "int",
      "minimum": 0,
      "maximum": 999999999,
      "help": "Monnaie du jeu."
    }
  ]
}
```

Champs d'un `field` :

| Clé | Type | Obligatoire | Rôle |
|---|---|---|---|
| `path` | string | oui | Chemin GVAS `Struct.Propriete` (ou propriété racine) |
| `label` | string | non | Libellé affiché |
| `category` | string | non | Regroupement UI (défaut : « Général ») |
| `kind` | `int`\|`float`\|`bool`\|`string`\|`enum` | non | Type logique (défaut `int`) |
| `minimum` / `maximum` | number | non | Bornes de cohérence |
| `choices` | array | non | Valeurs autorisées (enum) |
| `help` | string | non | Description courte |

### 1.2 Plugin en code (cas complexes)

Pour un format nécessitant une logique dédiée, dériver `GamePlugin` :

```python
from ps5_save_editor.plugins.base import GamePlugin, EditableField, FieldType

class MonJeuPlugin(GamePlugin):
    game_id = "mon_jeu"
    display_name = "Mon Jeu"
    detection_hints = ["MonJeu"]

    def fields(self):
        return [
            EditableField(path="Save.Gold", label="Or", category="Ressources",
                          kind=FieldType.INT, minimum=0, maximum=1_000_000),
        ]

    # Facultatif : surcharger la détection ou l'accès aux valeurs
    # def detect(self, gvas): ...
    # def read_field(self, gvas, field_def): ...
    # def write_field(self, gvas, field_def, value): ...
```

## 2. Chemins de propriétés (`path`)

Un `path` suit la hiérarchie GVAS avec le séparateur `.` :

- `Zeni` → propriété racine `Zeni`.
- `PlayerData.Zeni` → propriété `Zeni` dans la `StructProperty` `PlayerData`.
- `A.B.C` → imbrication à plusieurs niveaux.

Seules les propriétés **scalaires** (Int, Float, Bool, Str) sont éditables via un
`path`. Pour les tableaux et structures binaires, prévoir une logique dédiée.

## 3. Détection du jeu

Par défaut, `detect()` cherche les `detection_hints` (insensibles à la casse)
dans le nom de classe `SaveGame` et dans les noms de propriétés. Un plugin peut
surcharger `detect()` pour une logique plus fine (version de schéma, propriété
signature, etc.).

## 4. Enregistrement

Ajouter le plugin au registre par défaut dans
`plugins/registry.py::build_default_registry` :

```python
from .mon_jeu.plugin import MonJeuPlugin
registry.register(MonJeuPlugin())
```

## 5. Validation et cohérence

`EditableField.validate(value)` applique automatiquement : conversion de type,
bornes `minimum`/`maximum`, appartenance à `choices`. `coerce(value)` convertit
au type attendu avant écriture. Le moteur (`SaveSession.set_field`) refuse toute
valeur invalide avec un message lisible.

## 6. Bonnes pratiques

- Versionner le schéma (`schema_version`) et le déclarer au module de veille
  technique (`watch/techwatch.py`) pour suivre les compatibilités.
- Documenter chaque champ (`help`) et le regrouper par `category` cohérente.
- Fournir des bornes réalistes pour éviter des sauvegardes corrompues.
- Calibrer les `path` sur de vraies sauvegardes déchiffrées avant diffusion.
