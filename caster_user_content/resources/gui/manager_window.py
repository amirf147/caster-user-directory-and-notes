# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
PySide2 Resource Manager Window

Provides tabbed browsing, live search, add/edit/delete, and direct TOML access
for all resources stored in `data/resources.toml`.
"""

from __future__ import annotations

from typing import List, Optional

from PySide2 import QtCore, QtWidgets

from caster_user_content.resources.gui.quick_add_dialog import QuickAddDialog
from caster_user_content.resources.gui.theme import get_stylesheet
from caster_user_content.resources.models import (
    ApplicationResource,
    CommandResource,
    DirectoryResource,
    FileResource,
    ProjectResource,
    Resource,
    SnippetResource,
    WebsiteResource,
)
from caster_user_content.resources.registry import ResourceRegistry

_TABS = [
    ("Directories", "directory"),
    ("Files", "file"),
    ("Websites", "website"),
    ("Applications", "application"),
    ("Commands", "command"),
    ("Projects", "project"),
    ("Snippets", "snippet"),
]


def _summary_target(res: Resource) -> str:
    if isinstance(res, DirectoryResource):
        return res.path
    if isinstance(res, FileResource):
        return res.path
    if isinstance(res, WebsiteResource):
        return res.url
    if isinstance(res, ApplicationResource):
        return res.executable or res.start_menu_query or ", ".join(res.window_titles)
    if isinstance(res, CommandResource):
        return res.command
    if isinstance(res, ProjectResource):
        return f"repo={res.repo_name} | ide={res.antigravity_name}"
    if isinstance(res, SnippetResource):
        return res.text.replace("\n", " ")[:120]
    return ""


def _summary_scopes(res: Resource) -> str:
    if isinstance(res, (DirectoryResource, FileResource)):
        return ", ".join(res.scopes)
    if isinstance(res, CommandResource):
        return ", ".join(res.shell_scopes)
    if isinstance(res, ApplicationResource):
        parts = []
        if res.window_aliases:
            parts.append(f"alias: {', '.join(res.window_aliases)}")
        if res.tab_switch_mode != "none":
            parts.append(res.tab_switch_mode)
        return " | ".join(parts) or res.platform
    if isinstance(res, WebsiteResource):
        return f"{res.category} (insertable)" if res.insertable else res.category
    if isinstance(res, ProjectResource):
        return f"dir: {res.directory_id}" if res.directory_id else ""
    if isinstance(res, SnippetResource):
        return res.category
    return ""


class ResourceManagerWindow(QtWidgets.QDialog):
    """Searchable tabbed manager window for `data/resources.toml`."""

    def __init__(self, registry: ResourceRegistry, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self.registry = registry
        self.modified = False
        self._tables: dict[str, QtWidgets.QTableWidget] = {}

        self.setWindowTitle("Caster Resource Manager")
        self.resize(900, 560)
        self.setStyleSheet(get_stylesheet())

        self._build_ui()
        self._populate_all()

    def _build_ui(self) -> None:
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Caster Resource Manager")
        title.setObjectName("headerTitle")
        top.addWidget(title)
        top.addStretch()
        self.search_edit = QtWidgets.QLineEdit()
        self.search_edit.setPlaceholderText("Filter by alias, id, or target...")
        self.search_edit.setMinimumWidth(280)
        self.search_edit.textChanged.connect(self._populate_all)
        top.addWidget(self.search_edit)
        root.addLayout(top)

        self.tabs = QtWidgets.QTabWidget()
        for label, kind in _TABS:
            table = QtWidgets.QTableWidget(0, 4)
            table.setHorizontalHeaderLabels(["ID", "Spoken Aliases", "Target / Value", "Scopes / Category"])
            table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
            table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
            table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
            table.verticalHeader().setVisible(False)
            header = table.horizontalHeader()
            header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
            header.setSectionResizeMode(1, QtWidgets.QHeaderView.Interactive)
            header.setSectionResizeMode(2, QtWidgets.QHeaderView.Stretch)
            header.setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeToContents)
            table.doubleClicked.connect(self._on_edit)
            self._tables[kind] = table
            self.tabs.addTab(table, label)
        root.addWidget(self.tabs, 1)

        bottom = QtWidgets.QHBoxLayout()
        self.count_label = QtWidgets.QLabel("")
        self.count_label.setObjectName("mutedLabel")
        bottom.addWidget(self.count_label)
        bottom.addStretch()

        add_btn = QtWidgets.QPushButton("Add New")
        add_btn.setObjectName("primaryButton")
        add_btn.clicked.connect(self._on_add)
        edit_btn = QtWidgets.QPushButton("Edit")
        edit_btn.clicked.connect(self._on_edit)
        del_btn = QtWidgets.QPushButton("Delete")
        del_btn.setObjectName("dangerButton")
        del_btn.clicked.connect(self._on_delete)
        toml_btn = QtWidgets.QPushButton("Open TOML in IDE")
        toml_btn.clicked.connect(self._on_open_toml)
        close_btn = QtWidgets.QPushButton("Close")
        close_btn.clicked.connect(self.accept)

        for btn in (add_btn, edit_btn, del_btn, toml_btn, close_btn):
            bottom.addWidget(btn)
        root.addLayout(bottom)

    def _current_kind(self) -> str:
        return _TABS[self.tabs.currentIndex()][1]

    def _selected_id(self) -> Optional[str]:
        table = self._tables.get(self._current_kind())
        if table is None:
            return None
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 0)
        return item.text() if item else None

    def _populate_all(self) -> None:
        query = self.search_edit.text().strip().lower()
        total = 0
        for _, kind in _TABS:
            table = self._tables[kind]
            items: List[Resource] = self.registry.list_resources(kind)
            filtered: List[Resource] = []
            for res in items:
                target = _summary_target(res)
                aliases = ", ".join(res.spoken)
                haystack = f"{res.id} {aliases} {target} {_summary_scopes(res)}".lower()
                if not query or query in haystack:
                    filtered.append(res)

            table.setRowCount(len(filtered))
            for row, res in enumerate(filtered):
                aliases = ", ".join(res.spoken)
                if isinstance(res, ApplicationResource) and res.window_aliases:
                    aliases = (
                        f"{aliases} [win: {', '.join(res.window_aliases)}]"
                        if aliases
                        else f"[win: {', '.join(res.window_aliases)}]"
                    )
                table.setItem(row, 0, QtWidgets.QTableWidgetItem(res.id))
                table.setItem(row, 1, QtWidgets.QTableWidgetItem(aliases))
                table.setItem(row, 2, QtWidgets.QTableWidgetItem(_summary_target(res)))
                table.setItem(row, 3, QtWidgets.QTableWidgetItem(_summary_scopes(res)))
            total += len(filtered)

        self.count_label.setText(f"{total} resource(s) shown | Store: {self.registry.store.path.name}")

    def _on_add(self) -> None:
        dlg = QuickAddDialog(self.registry, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self.modified = True
            self._populate_all()

    def _on_edit(self) -> None:
        res_id = self._selected_id()
        if not res_id:
            return
        res = self.registry.get_resource(res_id)
        if not res:
            return
        dlg = QuickAddDialog(self.registry, editing=res, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self.modified = True
            self._populate_all()

    def _on_delete(self) -> None:
        res_id = self._selected_id()
        if not res_id:
            return
        reply = QtWidgets.QMessageBox.question(
            self,
            "Confirm Delete",
            f"Delete resource '{res_id}' from resources.toml?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            if self.registry.delete(res_id, log=False):
                self.modified = True
                self._populate_all()

    def _on_open_toml(self) -> None:
        try:
            from caster_user_content.util import editor_launcher

            editor_launcher.open_file(self.registry.store.path)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Open Failed", str(exc))

    def keyPressEvent(self, event) -> None:
        if event.key() == QtCore.Qt.Key_F5:
            self.registry.reload(force=True, log=False)
            self._populate_all()
            return
        super().keyPressEvent(event)
