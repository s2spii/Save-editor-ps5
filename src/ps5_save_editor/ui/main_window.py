"""Fenêtre principale Qt (case « Interface utilisateur »).

Affichage, navigation et validation des champs. L'UI est une couche mince
au-dessus de :class:`SaveSession` : toute la logique métier (validation,
backup, historique, export) vit dans le noyau, ce qui la rend testable sans
affichage. PySide6 n'est importé que lors du lancement de l'interface, afin que
la CLI et les tests fonctionnent sans dépendance graphique.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..config import backup_dir, journal_path
from ..core.journal import Journal
from ..core.session import SaveEditError, SaveSession


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Éditeur de sauvegardes PS5 — DBZ Kakarot")
        self.resize(900, 640)

        self.session = SaveSession(journal=Journal(journal_path()))
        self._editors: Dict[str, QLineEdit] = {}

        self._build_menu()
        self._build_body()
        self.setStatusBar(QStatusBar())
        self._set_status("Ouvrez une sauvegarde pour commencer.")

    # ------------------------------------------------------------------ #
    # Construction de l'UI
    # ------------------------------------------------------------------ #
    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("&Fichier")
        act_open = QAction("&Ouvrir…", self)
        act_open.triggered.connect(self.on_open)
        act_export = QAction("&Exporter…", self)
        act_export.triggered.connect(self.on_export)
        act_quit = QAction("&Quitter", self)
        act_quit.triggered.connect(self.close)
        menu.addAction(act_open)
        menu.addAction(act_export)
        menu.addSeparator()
        menu.addAction(act_quit)

        edit_menu = self.menuBar().addMenu("&Édition")
        act_undo = QAction("&Annuler", self)
        act_undo.triggered.connect(self.on_undo)
        act_redo = QAction("&Rétablir", self)
        act_redo.triggered.connect(self.on_redo)
        act_integrity = QAction("Vérifier l'&intégrité", self)
        act_integrity.triggered.connect(self.on_integrity)
        edit_menu.addAction(act_undo)
        edit_menu.addAction(act_redo)
        edit_menu.addSeparator()
        edit_menu.addAction(act_integrity)

    def _build_body(self) -> None:
        central = QWidget()
        layout = QVBoxLayout(central)

        self.meta_label = QLabel("Aucune sauvegarde chargée.")
        self.meta_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.meta_label)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(2)
        self.tree.setHeaderLabels(["Champ", "Valeur"])
        self.tree.setColumnWidth(0, 420)
        layout.addWidget(self.tree)

        apply_btn = QPushButton("Appliquer les modifications saisies")
        apply_btn.clicked.connect(self.on_apply)
        layout.addWidget(apply_btn)

        self.setCentralWidget(central)

    # ------------------------------------------------------------------ #
    # Actions
    # ------------------------------------------------------------------ #
    def on_open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Ouvrir une sauvegarde", "", "Toutes (*)")
        if not path:
            return
        try:
            self.session.load(Path(path))
        except SaveEditError as exc:
            QMessageBox.critical(self, "Erreur", str(exc))
            return
        self._refresh()
        self._set_status(f"Chargé : {path}")

    def _refresh(self) -> None:
        meta = self.session.metadata()
        plugin = meta.get("plugin")
        name = plugin["display_name"] if plugin else "Jeu non reconnu"
        detected = plugin and plugin["detected"]
        self.meta_label.setText(
            f"Jeu : {name}  |  Moteur : {meta['engine_version']}  |  "
            f"Classe : {meta['save_game_class']}  |  Propriétés : {meta['property_count']}  |  "
            f"Détection : {'oui' if detected else 'non'}"
        )

        self.tree.clear()
        self._editors.clear()
        categories: Dict[str, QTreeWidgetItem] = {}
        for view in self.session.field_views():
            cat = view.field.category
            parent = categories.get(cat)
            if parent is None:
                parent = QTreeWidgetItem(self.tree, [cat, ""])
                parent.setExpanded(True)
                categories[cat] = parent
            item = QTreeWidgetItem(parent, [f"{view.field.label}  ({view.field.path})", ""])
            editor = QLineEdit("" if view.value is None else str(view.value))
            if not view.present:
                editor.setPlaceholderText("propriété absente de la sauvegarde")
                editor.setEnabled(False)
            self.tree.setItemWidget(item, 1, editor)
            self._editors[view.field.path] = editor

    def on_apply(self) -> None:
        if self.session.gvas is None:
            return
        applied, errors = 0, []
        for view in self.session.field_views():
            editor = self._editors.get(view.field.path)
            if editor is None or not editor.isEnabled():
                continue
            text = editor.text().strip()
            if text == "" or str(view.value) == text:
                continue
            try:
                self.session.set_field(view.field.path, self._parse(text, view.field.kind))
                applied += 1
            except SaveEditError as exc:
                errors.append(str(exc))
        if errors:
            QMessageBox.warning(self, "Validation", "\n".join(errors))
        self._refresh()
        self._set_status(f"{applied} modification(s) appliquée(s).")

    @staticmethod
    def _parse(text: str, kind: str):
        if kind == "int":
            return int(text)
        if kind == "float":
            return float(text)
        if kind == "bool":
            return text.lower() in ("true", "vrai", "1", "oui")
        return text

    def on_undo(self) -> None:
        if self.session.gvas and self.session.undo():
            self._refresh()
            self._set_status("Annulation effectuée.")

    def on_redo(self) -> None:
        if self.session.gvas and self.session.redo():
            self._refresh()
            self._set_status("Rétablissement effectué.")

    def on_integrity(self) -> None:
        if self.session.gvas is None:
            return
        report = self.session.integrity()
        icon = QMessageBox.information if report.ok else QMessageBox.warning
        icon(
            self,
            "Contrôle d'intégrité",
            f"GVAS : {report.is_gvas}\nAller-retour sans perte : {report.roundtrip_ok}\n"
            f"Propriétés : {report.property_count}\n{report.message}",
        )

    def on_export(self) -> None:
        if self.session.gvas is None:
            QMessageBox.information(self, "Export", "Aucune sauvegarde chargée.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter la sauvegarde modifiée", "", "Toutes (*)")
        if not path:
            return
        try:
            result = self.session.export(Path(path), backup=True, overwrite_source=True)
        except SaveEditError as exc:
            QMessageBox.critical(self, "Erreur", str(exc))
            return
        msg = f"Exporté : {result['target']}\nTaille : {result['size']} octets"
        if result["backup"]:
            msg += f"\nBackup de la source : {result['backup']}"
        QMessageBox.information(self, "Export réussi", msg)
        self._set_status(f"Exporté vers {path}")

    def _set_status(self, text: str) -> None:
        self.statusBar().showMessage(text)
        _ = backup_dir()  # garantit l'existence du dossier de backups
