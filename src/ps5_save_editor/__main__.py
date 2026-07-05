"""Lancement par défaut : « python -m ps5_save_editor ».

Sans argument, l'interface graphique est lancée. Avec des arguments, la CLI est
utilisée (« python -m ps5_save_editor info save.sav »).
"""

from __future__ import annotations

import sys


def main() -> int:
    if len(sys.argv) > 1:
        from .cli import main as cli_main

        return cli_main()
    from .ui.app import main as gui_main

    return gui_main()


if __name__ == "__main__":
    raise SystemExit(main())
