# Éditeur de sauvegardes PS5 — module Dragon Ball Z: Kakarot

Application de bureau **Linux (Ubuntu)** — avec une version web locale possible —
pour **importer, analyser, modifier et exporter** des sauvegardes PS5, dans un
cadre technique contrôlé. La V1 embarque un **module Dragon Ball Z: Kakarot** et
une **architecture à plugins** conçue pour ajouter d'autres jeux sans réécrire
le noyau.

> ⚠️ **Périmètre & honnêteté technique.** L'outil édite des **charges de
> sauvegarde déjà déchiffrées**. Le déchiffrement et la re-signature propres à
> la PS5 (sealed keys) dépendent de la scène (jailbreak, save mounter, firmware)
> et de outils **côté console** qui ne font pas partie de ce projet. La
> compatibilité dépend donc des méthodes de sauvegarde disponibles et évolue
> avec la scène PS5 — d'où le module de **veille technique** intégré.

## Pourquoi GVAS ?

Dragon Ball Z: Kakarot est un jeu **Unreal Engine** : ses sauvegardes sont des
conteneurs **GVAS** (en-tête moteur + « tagged properties »). Le noyau embarque
un vrai parser/écrivain GVAS **sans perte** (aller-retour identique à l'octet
près), ce qui rend l'édition sûre : seules les valeurs modifiées changent.

## Architecture (modules)

| Module | Rôle | Emplacement |
|---|---|---|
| Interface utilisateur | Affichage, navigation, validation des champs | `ui/` (Qt/PySide6) |
| Parser de sauvegarde | Lecture / écriture des formats (GVAS) | `core/gvas.py` |
| Profil jeu | Règles spécifiques à chaque jeu (plugins) | `plugins/` |
| Moteur de modification | Transformation des valeurs, validation, historique | `core/session.py` |
| Exporteur | Reconstitution du fichier final | `core/session.py` |
| Journal / logs | Traçabilité des actions | `core/journal.py` |
| Veille technique | Mise à jour des compatibilités et signatures | `watch/techwatch.py` |

Sécurité intégrée : vérification d'intégrité (`core/integrity.py`), sauvegarde
automatique du fichier original (`core/backup.py`), annulation/rétablissement
(`core/history.py`), contrôle de cohérence des valeurs (`plugins/base.py`),
refus d'écraser la source sans confirmation explicite.

## Installation

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[gui]"     # noyau + interface Qt
# ou, sans interface graphique :
pip install -e .
```

Le noyau et la CLI n'ont **aucune dépendance externe** (bibliothèque standard).
L'interface graphique nécessite **PySide6**.

## Utilisation — interface graphique

```bash
ps5-save-editor-gui           # ou : python -m ps5_save_editor
```

Ouvrir une sauvegarde → les champs éditables apparaissent, regroupés par
catégorie → modifier → *Vérifier l'intégrité* → *Exporter* (un backup horodaté
de la source est créé automatiquement).

## Utilisation — ligne de commande

```bash
ps5-save-editor plugins                       # modules de jeu disponibles
ps5-save-editor make-sample demo.sav          # sauvegarde d'exemple (démo/tests)
ps5-save-editor info demo.sav                 # métadonnées + détection du jeu
ps5-save-editor fields demo.sav               # champs éditables et valeurs
ps5-save-editor get demo.sav PlayerData.Zeni
ps5-save-editor set demo.sav PlayerData.Zeni=999999 PartyLeader.Level=150 -o out.sav
ps5-save-editor integrity demo.sav            # aller-retour sans perte
```

## Tests

```bash
pip install pytest
pytest
```

## Documentation

- [Documentation technique](docs/technical.md)
- [Guide utilisateur](docs/user_guide.md)
- [Spécification du format des plugins](docs/plugin_spec.md)
- [Feuille de route (roadmap)](docs/roadmap.md)
- [Packaging Ubuntu (AppImage / .deb)](packaging/README.md)

## Statut

V1 fonctionnelle : noyau GVAS, moteur d'édition, module DBZ Kakarot, CLI, GUI
Qt, tests de non-régression, packaging. Les chemins de propriétés du module
Kakarot sont un **modèle fonctionnel à calibrer** sur de vraies sauvegardes
déchiffrées (voir la spec plugins et le module de veille).

## Licence

MIT — voir [LICENSE](LICENSE).
