# Documentation technique

## 1. Vue d'ensemble

L'application est structurée en modules indépendants correspondant à
l'architecture cible du cahier des charges. Le **noyau ne connaît aucun jeu** :
il manipule des conteneurs GVAS et des `GamePlugin`. Les jeux sont ajoutés sous
forme de plugins.

```
src/ps5_save_editor/
├── core/
│   ├── gvas.py         # Parser / écrivain GVAS (Unreal Engine), sans perte
│   ├── session.py      # Moteur de modification + exporteur (orchestration)
│   ├── backup.py       # Sauvegarde automatique du fichier original
│   ├── integrity.py    # Vérification d'intégrité (aller-retour)
│   ├── history.py      # Annulation / rétablissement (undo/redo)
│   ├── journal.py      # Journal / logs (traçabilité)
│   └── samplegen.py    # Génération de sauvegardes d'exemple (démo/tests)
├── plugins/
│   ├── base.py         # Interface GamePlugin + EditableField (Profil jeu)
│   ├── registry.py     # Découverte / détection des plugins
│   └── dbz_kakarot/    # Module initial : plugin + schéma de champs (JSON)
├── ui/                 # Interface graphique Qt (PySide6)
├── watch/techwatch.py  # Veille technique (compatibilités, signatures)
├── config.py           # Emplacements de stockage local (XDG)
└── cli.py              # Interface en ligne de commande
```

## 2. Format GVAS

Un conteneur GVAS se compose de :

1. **En-tête** : magic `GVAS`, versions du format et du moteur, versions
   personnalisées, nom de la classe `SaveGame`.
2. **Liste de propriétés taguées**, terminée par une propriété `None`.
3. **Trailer** : octets résiduels (souvent 4 zéros), conservés tels quels.

### 2.1 Propriétés taguées

Chaque propriété sérialise, dans l'ordre : `Name` (FString), `Type` (FString),
`Size` (int64, taille du corps de valeur), `ArrayIndex` (int32), des champs de
tag spécifiques au type, un octet `HasPropertyGuid` (+ GUID éventuel), puis le
corps de valeur.

Types entièrement modélisés : `Int8/16/32/64`, `UInt16/32/64`, `Float`,
`Double`, `Bool`, `Str`, `Name`, `Byte`, `Enum`, `StructProperty` (structures
imbriquées), `ArrayProperty` (scalaires et structures). Les types non modélisés
(`Map`, `Set`, structures binaires connues comme `Guid`/`Vector`/`DateTime`)
sont **conservés en octets bruts** et ré-émis à l'identique.

### 2.2 Garantie d'aller-retour sans perte

Chaque corps de valeur est lu à partir d'une **tranche d'octets de taille
connue** (`Size`). Les types modélisés sont décodés puis ré-encodés à partir de
leurs champs ; en cas d'échec de décodage, la propriété bascule automatiquement
sur ses octets bruts. `core/integrity.py` vérifie que
`parse(data).serialize() == data`. Cette propriété est couverte par les tests
(`tests/test_gvas.py`).

## 3. Moteur de modification (`SaveSession`)

`SaveSession` orchestre le cycle de vie :

1. **`load`** : localise le conteneur GVAS (`data.find(b"GVAS")`), conserve tout
   **préfixe** propriétaire, analyse le GVAS, détecte le plugin.
2. **`set_field`** : résout le champ du plugin, **valide** la valeur (bornes,
   type, choix), la **coerce** au bon type, l'écrit, empile un `Change` dans
   l'historique et journalise.
3. **`undo` / `redo`** : rejoue les changements enregistrés.
4. **`integrity`** : contrôle d'aller-retour.
5. **`export`** : crée un **backup horodaté** du fichier source, **refuse
   d'écraser la source** sans `overwrite_source=True`, reconstitue le fichier
   final (`préfixe + GVAS`) et journalise.

### 3.1 Reconstitution du fichier final

Si la sauvegarde d'entrée était précédée d'octets propriétaires (en-tête de
conteneur), ceux-ci sont mémorisés dans `session.prefix` et replacés à
l'identique devant le GVAS ré-sérialisé lors de l'export. La reconstitution est
donc fidèle même quand le GVAS est encapsulé.

## 4. Système de plugins

Voir [plugin_spec.md](plugin_spec.md). Un plugin déclare un `game_id`, un nom
d'affichage, des indices de détection et une liste d'`EditableField`. Le module
DBZ Kakarot charge ses champs depuis `fields.json`, rechargeable à chaud via
`load_schema()` — pratique pour recalibrer les chemins de propriétés au fil de
la veille technique.

## 5. Sécurité et qualité

- **Intégrité** avant/après modification (`integrity.py`).
- **Backup automatique** horodaté, unique (`backup.py`).
- **Undo/redo** borné (`history.py`).
- **Contrôle de cohérence** des valeurs (`EditableField.validate`).
- **Gestion d'erreurs** explicite : `SaveEditError` porte des messages lisibles
  remontés à l'UI et à la CLI.
- **Jamais d'écrasement** de la source sans confirmation.
- **Stockage local isolé** (norme XDG) pour journaux et backups (`config.py`).

## 6. Limites connues et honnêteté technique

- Le déchiffrement / la re-signature PS5 ne sont pas inclus (dépendent d'outils
  côté console et de l'état de la scène).
- Les chemins de propriétés du module Kakarot sont un **modèle** : ils doivent
  être calibrés sur de vraies sauvegardes déchiffrées. Le schéma JSON externe
  rend cette calibration triviale, sans recompilation.
- `Map`/`Set` et structures binaires non listées sont préservés mais pas édités.

## 7. Tests

`tests/` couvre : aller-retour GVAS et types, accès aux structures imbriquées,
édition + validation, backup + refus d'écrasement, undo/redo, intégrité,
préservation du préfixe, et le pipeline CLI complet. Lancer avec `pytest`.
