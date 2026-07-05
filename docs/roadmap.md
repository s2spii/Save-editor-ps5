# Feuille de route (roadmap)

## V1 — livrée

- [x] Noyau parser/écrivain GVAS sans perte (Unreal Engine).
- [x] Moteur de modification (validation, coercition, historique).
- [x] Sécurité : backup auto, intégrité, undo/redo, refus d'écrasement source.
- [x] Journal / logs des opérations.
- [x] Architecture à plugins + registre de détection.
- [x] Module Dragon Ball Z: Kakarot (schéma JSON recalibrable).
- [x] Interface graphique Qt (PySide6).
- [x] CLI complète (analyse, édition, intégrité, export).
- [x] Module de veille technique (registre de compatibilités).
- [x] Tests de non-régression.
- [x] Packaging Ubuntu (AppImage / .deb) + fichier `.desktop`.
- [x] Documentation technique, utilisateur et spec plugins.

## V1.1 — calibration & robustesse

- [ ] Calibration des chemins de propriétés Kakarot sur sauvegardes réelles.
- [ ] Éditeur d'arbre GVAS générique (visualiser/éditer toute propriété scalaire).
- [ ] Import/export du schéma d'un plugin depuis l'UI.
- [ ] Comparaison (diff) avant/après export.
- [ ] Chiffrement optionnel du dossier de profils/logs local.

## V2 — extension multi-jeux

- [ ] Ajout de 2–3 jeux Unreal Engine supplémentaires (plugins JSON).
- [ ] Chargement de plugins tiers depuis le dossier utilisateur (découverte
      dynamique par `entry_points` ou dossier `plugins/`).
- [ ] Prise en charge de tableaux/structures binaires éditables (Vector, etc.).
- [ ] Version web locale (même noyau, façade HTTP locale).

## V3 — écosystème

- [ ] Base communautaire de schémas de champs versionnés.
- [ ] Intégration de la veille technique (flux de compatibilités mis à jour).
- [ ] Assistant de récupération/rangement des sauvegardes.

## Principes directeurs

- **Ne pas dépendre d'un exploit ou d'un firmware unique.** Le format édité
  reste la charge GVAS déchiffrée ; la compatibilité PS5 est traitée par la
  veille technique et par des outils côté console externes.
- **Noyau stable, jeux en périphérie.** Ajouter un jeu ne doit jamais imposer de
  modifier le noyau.
- **Sécurité par défaut.** Backup, intégrité et confirmation restent
  systématiques.
