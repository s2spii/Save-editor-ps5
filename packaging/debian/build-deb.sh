#!/usr/bin/env bash
# Construit un paquet .deb « all » de l'éditeur de sauvegardes PS5.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
VERSION="0.1.0"
PKG="ps5-save-editor"
BUILD="$HERE/build/${PKG}_${VERSION}_all"

echo "[1/4] Nettoyage"
rm -rf "$HERE/build"
mkdir -p "$BUILD/DEBIAN" \
         "$BUILD/usr/lib/python3/dist-packages" \
         "$BUILD/usr/share/applications" \
         "$BUILD/usr/bin"

echo "[2/4] Installation du module Python"
python3 -m pip install --target "$BUILD/usr/lib/python3/dist-packages" "$ROOT"

echo "[3/4] Scripts et métadonnées"
cp "$ROOT/packaging/$PKG.desktop" "$BUILD/usr/share/applications/$PKG.desktop"

cat > "$BUILD/usr/bin/ps5-save-editor" <<'EOF'
#!/usr/bin/env bash
exec python3 -m ps5_save_editor "$@"
EOF
chmod +x "$BUILD/usr/bin/ps5-save-editor"

cat > "$BUILD/usr/bin/ps5-save-editor-gui" <<'EOF'
#!/usr/bin/env bash
exec python3 -m ps5_save_editor.ui.app "$@"
EOF
chmod +x "$BUILD/usr/bin/ps5-save-editor-gui"

cat > "$BUILD/DEBIAN/control" <<EOF
Package: $PKG
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.10)
Recommends: python3-pyside6.qtwidgets
Maintainer: s2spii
Description: Editeur modulaire de sauvegardes PS5 (module Dragon Ball Z: Kakarot)
 Importe, analyse, modifie et exporte des sauvegardes PS5 deja dechiffrees.
 Architecture a plugins ; module initial Dragon Ball Z: Kakarot.
EOF

echo "[4/4] Construction du paquet"
dpkg-deb --build --root-owner-group "$BUILD"
mv "$HERE/build/${PKG}_${VERSION}_all.deb" "$HERE/../${PKG}_${VERSION}_all.deb"
echo "Paquet généré : packaging/${PKG}_${VERSION}_all.deb"
