# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Subprocess Entrypoint for the PySide2 Quick-Add and Resource Manager GUI.

Usage:
    py -3.10 -m caster_user_content.resources.gui.runner --mode quick-add --payload <file.json>
    py -3.10 -m caster_user_content.resources.gui.runner --mode manager
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from PySide2 import QtCore, QtWidgets

from caster_user_content.resources.gui.manager_window import ResourceManagerWindow
from caster_user_content.resources.gui.quick_add_dialog import QuickAddDialog
from caster_user_content.resources.models import CapturedResource
from caster_user_content.resources.registry import ResourceRegistry


def main() -> int:
    parser = argparse.ArgumentParser(description="Caster Resource Registry GUI")
    parser.add_argument("--mode", choices=("quick-add", "manager"), default="quick-add")
    parser.add_argument("--payload", help="Optional path to CapturedResource JSON payload file.")
    args = parser.parse_args()

    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    _app = QtWidgets.QApplication(sys.argv)  # noqa: F841 - keep QApplication alive

    # Child process does not need a background watcher thread.
    registry = ResourceRegistry(auto_watch=False)

    if args.mode == "manager":
        win = ResourceManagerWindow(registry)
        win.show()
        win.raise_()
        win.activateWindow()
        win.exec_()
        return 0 if win.modified else 2

    captured = None
    if args.payload:
        payload_path = Path(args.payload)
        try:
            if payload_path.exists():
                data = json.loads(payload_path.read_text(encoding="utf-8"))
                captured = CapturedResource.from_dict(data)
        finally:
            try:
                if payload_path.exists():
                    os.unlink(payload_path)
            except OSError:
                pass

    dlg = QuickAddDialog(registry, captured=captured)
    dlg.show()
    dlg.raise_()
    dlg.activateWindow()
    result = dlg.exec_()
    return 0 if result == QtWidgets.QDialog.Accepted else 2


if __name__ == "__main__":
    raise SystemExit(main())
