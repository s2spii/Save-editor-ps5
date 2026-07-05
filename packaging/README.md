# Packaging Ubuntu

Trois formats de distribution sont prévus : **archive autonome (wheel/venv)**,
**AppImage** et **paquet .deb**. La cible est Ubuntu récent (22.04+).

## 1. Archive autonome (la plus simple)

```bash
python3 -m build           # produit dist/*.whl et dist/*.tar.gz
pip install dist/ps5_save_editor-*.whl
```

## 2. AppImage

Le script `appimage/build-appimage.sh` assemble un AppDir avec un Python
embarqué (via l'outil `appimage-builder` ou `python-appimage`) puis produit un
`.AppImage` autonome.

```bash
cd packaging/appimage
./build-appimage.sh
# -> ps5-save-editor-x86_64.AppImage
```

Le fichier `.desktop` (`packaging/ps5-save-editor.desktop`) et l'icône sont
intégrés à l'AppDir. L'AppImage lance `ps5-save-editor-gui`.

## 3. Paquet .deb

```bash
cd packaging/debian
./build-deb.sh             # produit ../ps5-save-editor_0.1.0_all.deb
sudo apt install ./../ps5-save-editor_0.1.0_all.deb
```

Le paquet installe le module Python, les scripts `ps5-save-editor` (CLI) et
`ps5-save-editor-gui` (GUI), le fichier `.desktop` et déclare la dépendance
`python3-pyside6.qtwidgets` (ou l'installation via pip selon la distribution).

## Notes

- Le **noyau et la CLI** ne dépendent que de la bibliothèque standard : ils
  fonctionnent sans PySide6.
- L'**interface graphique** requiert PySide6. Sur Ubuntu :
  `sudo apt install python3-pyside6.qtwidgets` ou `pip install PySide6`.
- Les emplacements de stockage (journaux, backups) suivent la norme XDG et
  restent isolés dans le dossier utilisateur.
