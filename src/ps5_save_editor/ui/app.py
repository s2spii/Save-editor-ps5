"""Point d'entrée de l'interface graphique."""

from __future__ import annotations

import sys


def main() -> int:
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        sys.stderr.write(
            "PySide6 est requis pour l'interface graphique.\n"
            "Installez-le avec « pip install PySide6 » ou utilisez la CLI "
            "« ps5-save-editor --help ».\n"
        )
        return 1

    from .main_window import MainWindow

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
