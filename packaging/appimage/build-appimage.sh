#!/usr/bin/env bash
# Construit une AppImage autonome de l'éditeur de sauvegardes PS5.
#
# Approche : python-appimage empaquette un interpréteur Python + l'application
# (installée via pip) dans un AppDir, puis génère l'AppImage. Nécessite l'accès
# réseau pour récupérer python-appimage et PySide6.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
APPDIR="$HERE/ps5-save-editor.AppDir"
APP_NAME="ps5-save-editor"

echo "[1/5] Nettoyage"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin"

echo "[2/5] Vérification des outils"
python3 -m pip install --user --upgrade python-appimage >/dev/null

echo "[3/5] Installation de l'application dans l'AppDir"
python3 -m pip install --target "$APPDIR/usr/lib/python" "$ROOT"[gui]

echo "[4/5] Métadonnées (.desktop + icône)"
cp "$ROOT/packaging/$APP_NAME.desktop" "$APPDIR/$APP_NAME.desktop"
# Icône placeholder : remplacez par une vraie icône PNG 256x256.
touch "$APPDIR/$APP_NAME.png"

cat > "$APPDIR/AppRun" <<'EOF'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "${0}")")"
export PYTHONPATH="$HERE/usr/lib/python:${PYTHONPATH:-}"
exec python3 -m ps5_save_editor "$@"
EOF
chmod +x "$APPDIR/AppRun"

echo "[5/5] Génération de l'AppImage"
# appimagetool assemble l'AppDir en .AppImage (à installer séparément).
if command -v appimagetool >/dev/null; then
    appimagetool "$APPDIR" "$HERE/${APP_NAME}-x86_64.AppImage"
    echo "AppImage générée : $HERE/${APP_NAME}-x86_64.AppImage"
else
    echo "appimagetool introuvable. AppDir prêt dans : $APPDIR"
    echo "Installez appimagetool puis lancez : appimagetool \"$APPDIR\""
fi
