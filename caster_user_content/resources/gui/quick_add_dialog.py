# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
PySide2 Quick-Add / Edit Resource Dialog

Pre-fills captured foreground context, previews expanded Kaldi spoken phrases,
detects alias collisions live, collapses paths to `${var}` placeholders, and
writes atomically to `data/resources.toml`.
"""

from __future__ import annotations

from typing import List, Optional

from PySide2 import QtCore, QtWidgets

from caster_user_content.resources.gui.theme import get_stylesheet
from caster_user_content.resources.models import (
    ApplicationResource,
    CapturedResource,
    CommandResource,
    DirectoryResource,
    FileResource,
    ProjectResource,
    Resource,
    SnippetResource,
    WebsiteResource,
    slugify_id,
)
from caster_user_content.resources.registry import ResourceRegistry
from caster_user_content.resources.spec_expander import expand_spoken_spec, validate_spoken_phrase

_KIND_ITEMS = [
    ("Directory", "directory"),
    ("File", "file"),
    ("Website", "website"),
    ("Application", "application"),
    ("Command", "command"),
    ("Project (Antigravity / GitHub)", "project"),
    ("Snippet (Insertable Text)", "snippet"),
]


class QuickAddDialog(QtWidgets.QDialog):
    """Interactive always-on-top dialog for adding or editing a single Resource."""

    def __init__(
        self,
        registry: ResourceRegistry,
        captured: Optional[CapturedResource] = None,
        editing: Optional[Resource] = None,
        parent: Optional[QtWidgets.QWidget] = None,
    ):
        super().__init__(parent)
        self.registry = registry
        self.captured = captured
        self.editing = editing
        self.saved_resource: Optional[Resource] = None

        self.setWindowTitle("Edit Caster Resource" if editing else "Add Caster Resource")
        self.setWindowFlags(self.windowFlags() | QtCore.Qt.WindowStaysOnTopHint)
        self.setMinimumWidth(560)
        self.setStyleSheet(get_stylesheet())

        self._build_ui()
        self._populate_initial()
        self._on_kind_changed()
        self._refresh_preview()

        # Focus spoken alias so user can immediately speak or type the name.
        QtCore.QTimer.singleShot(0, self._focus_alias)

    def _focus_alias(self) -> None:
        self.alias_edit.setFocus()
        self.alias_edit.selectAll()

    def _build_ui(self) -> None:
        root = QtWidgets.QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(16, 14, 16, 14)

        # Header
        header_row = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Edit Resource" if self.editing else "Quick-Add Resource")
        title.setObjectName("headerTitle")
        header_row.addWidget(title)
        header_row.addStretch()
        source_text = (
            f"ID: {self.editing.id}"
            if self.editing
            else (f"Captured from {self.captured.source_app}" if self.captured and self.captured.source_app else "")
        )
        self.source_label = QtWidgets.QLabel(source_text)
        self.source_label.setObjectName("sourceBadge")
        header_row.addWidget(self.source_label)
        root.addLayout(header_row)

        # Core fields form
        form = QtWidgets.QFormLayout()
        form.setSpacing(8)

        self.kind_combo = QtWidgets.QComboBox()
        for label, key in _KIND_ITEMS:
            self.kind_combo.addItem(label, key)
        if self.editing:
            self.kind_combo.setEnabled(False)
        self.kind_combo.currentIndexChanged.connect(self._on_kind_changed)
        form.addRow("Type:", self.kind_combo)

        self.alias_edit = QtWidgets.QLineEdit()
        self.alias_edit.setPlaceholderText("Comma-separated spoken aliases, e.g. my project, [my] repo")
        self.alias_edit.textChanged.connect(self._refresh_preview)
        form.addRow("Spoken alias:", self.alias_edit)

        # Single-line target row (Directory / File / Website / App / Command)
        self.target_widget = QtWidgets.QWidget()
        target_layout = QtWidgets.QHBoxLayout(self.target_widget)
        target_layout.setContentsMargins(0, 0, 0, 0)
        target_layout.setSpacing(6)
        self.target_edit = QtWidgets.QLineEdit()
        self.browse_btn = QtWidgets.QPushButton("Browse...")
        self.browse_btn.clicked.connect(self._on_browse)
        self.var_btn = QtWidgets.QPushButton("Use Variable")
        self.var_btn.setToolTip("Collapse known path prefix into ${var} placeholder")
        self.var_btn.clicked.connect(self._on_collapse_var)
        target_layout.addWidget(self.target_edit, 1)
        target_layout.addWidget(self.browse_btn)
        target_layout.addWidget(self.var_btn)
        self.target_label = QtWidgets.QLabel("Path / URL:")
        form.addRow(self.target_label, self.target_widget)

        # Multi-line text editor (Snippet / Insertable Text)
        self.snippet_edit = QtWidgets.QPlainTextEdit()
        self.snippet_edit.setMinimumHeight(90)
        self.snippet_edit.setPlaceholderText("Enter insertable text snippet (supports ${var} interpolation)...")
        self.snippet_label = QtWidgets.QLabel("Text snippet:")
        form.addRow(self.snippet_label, self.snippet_edit)

        root.addLayout(form)

        # Live spoken expansion + collision status
        self.preview_label = QtWidgets.QLabel("")
        self.preview_label.setWordWrap(True)
        self.preview_label.setObjectName("mutedLabel")
        root.addWidget(self.preview_label)

        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        # Type-specific options stack
        self.options_group = QtWidgets.QGroupBox("Scopes & Options")
        opts_layout = QtWidgets.QVBoxLayout(self.options_group)
        opts_layout.setSpacing(6)

        self.options_stack = QtWidgets.QStackedWidget()

        # 0: Directory options
        dir_page = QtWidgets.QWidget()
        dir_l = QtWidgets.QHBoxLayout(dir_page)
        dir_l.setContentsMargins(0, 0, 0, 0)
        self.dir_cli_cb = QtWidgets.QCheckBox("CLI (PowerShell / CMD)")
        self.dir_cli_cb.setChecked(True)
        self.dir_exp_cb = QtWidgets.QCheckBox("File Explorer & Dialogs")
        self.dir_exp_cb.setChecked(True)
        self.dir_ag_cb = QtWidgets.QCheckBox("Antigravity")
        self.dir_ins_cb = QtWidgets.QCheckBox("Insertable Text")
        for cb in (self.dir_cli_cb, self.dir_exp_cb, self.dir_ag_cb, self.dir_ins_cb):
            cb.toggled.connect(self._refresh_preview)
            dir_l.addWidget(cb)
        dir_l.addStretch()
        self.options_stack.addWidget(dir_page)

        # 1: File options
        file_page = QtWidgets.QWidget()
        file_l = QtWidgets.QHBoxLayout(file_page)
        file_l.setContentsMargins(0, 0, 0, 0)
        self.file_caster_cb = QtWidgets.QCheckBox("Caster Rule (edit + IDE go)")
        self.file_caster_cb.setChecked(True)
        self.file_cli_cb = QtWidgets.QCheckBox("CLI")
        self.file_exp_cb = QtWidgets.QCheckBox("Explorer")
        for cb in (self.file_caster_cb, self.file_cli_cb, self.file_exp_cb):
            cb.toggled.connect(self._refresh_preview)
            file_l.addWidget(cb)
        file_l.addStretch()
        self.options_stack.addWidget(file_page)

        # 2: Website options
        web_page = QtWidgets.QWidget()
        web_l = QtWidgets.QHBoxLayout(web_page)
        web_l.setContentsMargins(0, 0, 0, 0)
        web_l.addWidget(QtWidgets.QLabel("Category:"))
        self.web_cat_combo = QtWidgets.QComboBox()
        self.web_cat_combo.setEditable(True)
        self.web_cat_combo.addItems(["general", "dev", "school", "job-search", "media", "social"])
        web_l.addWidget(self.web_cat_combo)
        self.web_insertable_cb = QtWidgets.QCheckBox("Also expose in Insertable Text")
        self.web_insertable_cb.toggled.connect(self._refresh_preview)
        web_l.addWidget(self.web_insertable_cb)
        web_l.addStretch()
        self.options_stack.addWidget(web_page)

        # 3: Application options
        app_page = QtWidgets.QWidget()
        app_l = QtWidgets.QFormLayout(app_page)
        app_l.setContentsMargins(0, 0, 0, 0)
        self.app_display_edit = QtWidgets.QLineEdit()
        self.app_window_alias_edit = QtWidgets.QLineEdit()
        self.app_window_alias_edit.setPlaceholderText("e.g. webs, colt (comma-separated)")
        self.app_window_alias_edit.textChanged.connect(self._refresh_preview)
        self.app_start_menu_edit = QtWidgets.QLineEdit()
        self.app_start_menu_edit.setPlaceholderText("Start Menu search query for 'bring oh <program>'")
        self.app_tab_mode_combo = QtWidgets.QComboBox()
        self.app_tab_mode_combo.addItems(["none", "ctrl_tab", "ctrl_pgdn"])
        app_l.addRow("Display name:", self.app_display_edit)
        app_l.addRow("Window alias:", self.app_window_alias_edit)
        app_l.addRow("Start menu query:", self.app_start_menu_edit)
        app_l.addRow("Tab switch mode:", self.app_tab_mode_combo)
        self.options_stack.addWidget(app_page)

        # 4: Command options
        cmd_page = QtWidgets.QWidget()
        cmd_l = QtWidgets.QHBoxLayout(cmd_page)
        cmd_l.setContentsMargins(0, 0, 0, 0)
        self.cmd_ps_cb = QtWidgets.QCheckBox("PowerShell")
        self.cmd_ps_cb.setChecked(True)
        self.cmd_cmd_cb = QtWidgets.QCheckBox("CMD")
        self.cmd_cmd_cb.setChecked(True)
        self.cmd_run_cb = QtWidgets.QCheckBox("Run dialog")
        for cb in (self.cmd_ps_cb, self.cmd_cmd_cb, self.cmd_run_cb):
            cb.toggled.connect(self._refresh_preview)
            cmd_l.addWidget(cb)
        cmd_l.addStretch()
        self.options_stack.addWidget(cmd_page)

        # 5: Snippet options
        snip_page = QtWidgets.QWidget()
        snip_l = QtWidgets.QHBoxLayout(snip_page)
        snip_l.setContentsMargins(0, 0, 0, 0)
        snip_l.addWidget(QtWidgets.QLabel("Category:"))
        self.snip_cat_combo = QtWidgets.QComboBox()
        self.snip_cat_combo.setEditable(True)
        self.snip_cat_combo.addItems(["general", "contact", "resume", "job-search", "code"])
        snip_l.addWidget(self.snip_cat_combo)
        snip_l.addStretch()
        self.options_stack.addWidget(snip_page)

        # 6: Project options
        proj_page = QtWidgets.QWidget()
        proj_l = QtWidgets.QFormLayout(proj_page)
        proj_l.setContentsMargins(0, 0, 0, 0)
        self.proj_ag_edit = QtWidgets.QLineEdit()
        self.proj_ag_edit.setPlaceholderText("Antigravity workspace name (e.g. my-workspace)")
        self.proj_ag_edit.textChanged.connect(self._refresh_preview)
        self.proj_repo_edit = QtWidgets.QLineEdit()
        self.proj_repo_edit.setPlaceholderText("GitHub Desktop repository name (optional)")
        self.proj_repo_edit.textChanged.connect(self._refresh_preview)
        self.proj_dir_combo = QtWidgets.QComboBox()
        self.proj_dir_combo.setEditable(True)
        self.proj_dir_combo.addItem("")
        for d in self.registry.list_resources("directory"):
            self.proj_dir_combo.addItem(d.id)
        self.proj_dir_combo.currentTextChanged.connect(self._refresh_preview)
        proj_l.addRow("Antigravity name:", self.proj_ag_edit)
        proj_l.addRow("GitHub repo name:", self.proj_repo_edit)
        proj_l.addRow("Linked directory ID:", self.proj_dir_combo)
        self.options_stack.addWidget(proj_page)

        opts_layout.addWidget(self.options_stack)
        root.addWidget(self.options_group)

        self.overwrite_cb = QtWidgets.QCheckBox("Overwrite colliding entry if one exists")
        self.overwrite_cb.setVisible(False)
        root.addWidget(self.overwrite_cb)

        # Buttons
        btn_row = QtWidgets.QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QtWidgets.QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        self.save_btn = QtWidgets.QPushButton("Save & Hot-Reload")
        self.save_btn.setObjectName("primaryButton")
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(self.save_btn)
        root.addLayout(btn_row)

    def _current_kind(self) -> str:
        return str(self.kind_combo.currentData())

    def _set_kind(self, kind: str) -> None:
        idx = self.kind_combo.findData(kind)
        if idx >= 0:
            self.kind_combo.setCurrentIndex(idx)

    def _populate_initial(self) -> None:
        if self.editing is not None:
            r = self.editing
            self._set_kind(r.kind)
            self.alias_edit.setText(", ".join(r.spoken))
            if isinstance(r, DirectoryResource):
                self.target_edit.setText(r.path)
                self.dir_cli_cb.setChecked("cli" in r.scopes)
                self.dir_exp_cb.setChecked("explorer" in r.scopes)
                self.dir_ag_cb.setChecked("antigravity" in r.scopes)
                self.dir_ins_cb.setChecked("insertable" in r.scopes)
            elif isinstance(r, FileResource):
                self.target_edit.setText(r.path)
                self.file_caster_cb.setChecked("editor" in r.scopes or "ide_quick_open" in r.scopes)
                self.file_cli_cb.setChecked("cli" in r.scopes)
                self.file_exp_cb.setChecked("explorer" in r.scopes)
            elif isinstance(r, WebsiteResource):
                self.target_edit.setText(r.url)
                self.web_cat_combo.setCurrentText(r.category)
                self.web_insertable_cb.setChecked(r.insertable)
            elif isinstance(r, ApplicationResource):
                self.target_edit.setText(r.executable)
                self.app_display_edit.setText(r.display_name)
                self.app_window_alias_edit.setText(", ".join(r.window_aliases))
                self.app_start_menu_edit.setText(r.start_menu_query)
                idx = self.app_tab_mode_combo.findText(r.tab_switch_mode)
                if idx >= 0:
                    self.app_tab_mode_combo.setCurrentIndex(idx)
            elif isinstance(r, CommandResource):
                self.target_edit.setText(r.command)
                self.cmd_ps_cb.setChecked("powershell" in r.shell_scopes)
                self.cmd_cmd_cb.setChecked("cmd" in r.shell_scopes)
                self.cmd_run_cb.setChecked("run" in r.shell_scopes)
            elif isinstance(r, SnippetResource):
                self.snippet_edit.setPlainText(r.text)
                self.snip_cat_combo.setCurrentText(r.category)
            elif isinstance(r, ProjectResource):
                aliases = r.spoken or r.antigravity_spoken or r.github_spoken
                self.alias_edit.setText(", ".join(aliases))
                self.proj_ag_edit.setText(r.antigravity_name)
                self.proj_repo_edit.setText(r.repo_name)
                self.proj_dir_combo.setCurrentText(r.directory_id)
            return

        if self.captured is not None:
            c = self.captured
            self._set_kind(c.kind)
            self.alias_edit.setText(c.suggested_name)
            if c.kind == "snippet":
                self.snippet_edit.setPlainText(c.value)
            else:
                collapsed = self.registry.resolver.collapse(c.value) if c.kind in ("directory", "file") else c.value
                self.target_edit.setText(collapsed)
            if c.kind == "application":
                self.app_display_edit.setText(str(c.metadata.get("display_name", "")))
                self.app_start_menu_edit.setText(str(c.metadata.get("display_name", "")).lower())

    def _on_kind_changed(self) -> None:
        kind = self._current_kind()
        is_snippet = kind == "snippet"
        is_project = kind == "project"
        self.target_widget.setVisible(not is_snippet and not is_project)
        self.target_label.setVisible(not is_snippet and not is_project)
        self.snippet_edit.setVisible(is_snippet)
        self.snippet_label.setVisible(is_snippet)

        show_browse = kind in ("directory", "file", "application")
        self.browse_btn.setVisible(show_browse)
        self.var_btn.setVisible(kind in ("directory", "file", "command"))

        labels = {
            "directory": "Folder path:",
            "file": "File path:",
            "website": "URL:",
            "application": "Executable path:",
            "command": "Command:",
        }
        self.target_label.setText(labels.get(kind, "Target:"))

        stack_map = {
            "directory": 0,
            "file": 1,
            "website": 2,
            "application": 3,
            "command": 4,
            "snippet": 5,
            "project": 6,
        }
        self.options_stack.setCurrentIndex(stack_map.get(kind, 0))
        self._refresh_preview()

    def _parse_specs(self, text: str) -> List[str]:
        return [part.strip() for part in text.split(",") if part.strip()]

    def _target_projections(self) -> List[str]:
        kind = self._current_kind()
        projs: List[str] = []
        if kind == "directory":
            if self.dir_cli_cb.isChecked():
                projs.append("cli_paths")
            if self.dir_exp_cb.isChecked():
                projs.append("explorer_paths")
            if self.dir_ag_cb.isChecked():
                projs.append("antigravity_projects")
            if self.dir_ins_cb.isChecked():
                projs.append("insertable_text")
        elif kind == "file":
            if self.file_caster_cb.isChecked():
                projs.extend(["caster_file_paths", "caster_file_names"])
            if self.file_cli_cb.isChecked():
                projs.append("cli_paths")
            if self.file_exp_cb.isChecked():
                projs.append("explorer_paths")
        elif kind == "website":
            projs.append("websites")
            if self.web_insertable_cb.isChecked():
                projs.append("insertable_text")
        elif kind == "application":
            if self.app_start_menu_edit.text().strip():
                projs.append("programs")
        elif kind == "command":
            if self.cmd_ps_cb.isChecked() or self.cmd_cmd_cb.isChecked():
                projs.append("executables")
            if self.cmd_run_cb.isChecked():
                projs.append("run_commands")
        elif kind == "snippet":
            projs.append("insertable_text")
        elif kind == "project":
            if self.proj_ag_edit.text().strip() or self.proj_dir_combo.currentText().strip():
                projs.append("antigravity_projects")
            if self.proj_repo_edit.text().strip():
                projs.append("github_repos")
        return projs

    def _refresh_preview(self) -> None:
        specs = self._parse_specs(self.alias_edit.text())
        expanded: List[str] = []
        warnings: List[str] = []
        for s in specs:
            warnings.extend(validate_spoken_phrase(s))
            for phrase in expand_spoken_spec(s):
                if phrase not in expanded:
                    expanded.append(phrase)

        if expanded:
            self.preview_label.setText(f"Recognized phrases: {', '.join(repr(p) for p in expanded)}")
        else:
            self.preview_label.setText("Recognized phrases: (none yet)")

        exclude_id = self.editing.id if self.editing else None
        collisions = self.registry.find_collisions(specs, self._target_projections(), exclude_id=exclude_id)
        if self._current_kind() == "application":
            win_aliases = self._parse_specs(self.app_window_alias_edit.text())
            collisions.extend(
                self.registry.find_collisions(win_aliases, ["windows_app_aliases"], exclude_id=exclude_id)
            )

        if collisions:
            details = "; ".join(f"'{c.phrase}' in {c.projection} ({c.existing_id})" for c in collisions[:3])
            self.status_label.setObjectName("warnBadge")
            self.status_label.setText(f"Collision detected: {details}")
            self.overwrite_cb.setVisible(True)
        elif warnings:
            self.status_label.setObjectName("warnBadge")
            self.status_label.setText(" ".join(warnings))
            self.overwrite_cb.setVisible(False)
        else:
            self.status_label.setObjectName("okBadge")
            self.status_label.setText("Ready to save (no alias collisions).")
            self.overwrite_cb.setVisible(False)

        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def _on_browse(self) -> None:
        kind = self._current_kind()
        if kind == "directory":
            path = QtWidgets.QFileDialog.getExistingDirectory(self, "Select Folder")
        elif kind == "application":
            path, _ = QtWidgets.QFileDialog.getOpenFileName(
                self, "Select Application", "", "Executables (*.exe *.bat *.cmd);;All Files (*)"
            )
        else:
            path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Select File")
        if path:
            self.target_edit.setText(self.registry.resolver.collapse(path))

    def _on_collapse_var(self) -> None:
        current = self.target_edit.text().strip()
        if current:
            self.target_edit.setText(self.registry.resolver.collapse(current))

    def _build_resource(self) -> Optional[Resource]:
        kind = self._current_kind()
        specs = self._parse_specs(self.alias_edit.text())
        if kind != "application" and not specs:
            QtWidgets.QMessageBox.warning(self, "Missing Alias", "Please enter at least one spoken alias.")
            return None

        if kind == "snippet":
            value = self.snippet_edit.toPlainText()
            if not value.strip():
                QtWidgets.QMessageBox.warning(self, "Missing Text", "Please enter snippet text.")
                return None
        elif kind == "project":
            value = ""
        else:
            value = self.target_edit.text().strip()
            if kind != "application" and not value:
                QtWidgets.QMessageBox.warning(self, "Missing Target", "Please enter a path, URL, or command.")
                return None

        res_id = (
            self.editing.id
            if self.editing
            else slugify_id(specs[0] if specs else self.app_display_edit.text(), prefix=kind)
        )
        tags = self.editing.tags if self.editing else ()
        desc = self.editing.description if self.editing else ""

        if kind == "directory":
            scopes = tuple(
                s
                for s, cb in (
                    ("cli", self.dir_cli_cb),
                    ("explorer", self.dir_exp_cb),
                    ("antigravity", self.dir_ag_cb),
                    ("insertable", self.dir_ins_cb),
                )
                if cb.isChecked()
            )
            return DirectoryResource(
                id=res_id, spoken=tuple(specs), tags=tags, description=desc, path=value, scopes=scopes
            )

        if kind == "file":
            scopes_list: List[str] = []
            if self.file_caster_cb.isChecked():
                scopes_list.extend(["editor", "ide_quick_open"])
            if self.file_cli_cb.isChecked():
                scopes_list.append("cli")
            if self.file_exp_cb.isChecked():
                scopes_list.append("explorer")
            cat = "caster" if self.file_caster_cb.isChecked() else "general"
            return FileResource(
                id=res_id,
                spoken=tuple(specs),
                tags=tags,
                description=desc,
                path=value,
                category=cat,
                scopes=tuple(scopes_list),
            )

        if kind == "website":
            return WebsiteResource(
                id=res_id,
                spoken=tuple(specs),
                tags=tags,
                description=desc,
                url=value,
                category=self.web_cat_combo.currentText().strip() or "general",
                insertable=self.web_insertable_cb.isChecked(),
            )

        if kind == "application":
            display = self.app_display_edit.text().strip()
            if not display:
                QtWidgets.QMessageBox.warning(self, "Missing Display Name", "Enter a window/app display name.")
                return None
            win_aliases = tuple(self._parse_specs(self.app_window_alias_edit.text()))
            exe_names = self.editing.exe_names if isinstance(self.editing, ApplicationResource) else ()
            if not exe_names and self.captured and self.captured.metadata.get("exe_name"):
                exe_names = (str(self.captured.metadata["exe_name"]),)
            win_titles = self.editing.window_titles if isinstance(self.editing, ApplicationResource) else (display,)
            return ApplicationResource(
                id=res_id,
                spoken=tuple(specs),
                tags=tags,
                description=desc,
                display_name=display,
                window_titles=win_titles,
                window_aliases=win_aliases,
                executable=value,
                exe_names=exe_names,
                start_menu_query=self.app_start_menu_edit.text().strip(),
                tab_switch_mode=self.app_tab_mode_combo.currentText(),
            )

        if kind == "command":
            scopes = tuple(
                s
                for s, cb in (("powershell", self.cmd_ps_cb), ("cmd", self.cmd_cmd_cb), ("run", self.cmd_run_cb))
                if cb.isChecked()
            )
            return CommandResource(
                id=res_id, spoken=tuple(specs), tags=tags, description=desc, command=value, shell_scopes=scopes
            )

        if kind == "snippet":
            return SnippetResource(
                id=res_id,
                spoken=tuple(specs),
                tags=tags,
                description=desc,
                text=value,
                category=self.snip_cat_combo.currentText().strip() or "general",
            )

        if kind == "project":
            ag_name = self.proj_ag_edit.text().strip()
            repo_name = self.proj_repo_edit.text().strip()
            dir_id = self.proj_dir_combo.currentText().strip()
            if not ag_name and not repo_name and not dir_id:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Missing Project Target",
                    "Enter an Antigravity name, GitHub repo name, or linked directory ID.",
                )
                return None
            return ProjectResource(
                id=res_id,
                spoken=tuple(specs),
                tags=tags,
                description=desc,
                repo_name=repo_name,
                antigravity_name=ag_name,
                directory_id=dir_id,
            )

        return None

    def _on_save(self) -> None:
        resource = self._build_resource()
        if resource is None:
            return

        if not self.editing:
            collisions = self.registry.find_collisions(resource.spoken, self._target_projections())
            if collisions and not self.overwrite_cb.isChecked():
                QtWidgets.QMessageBox.warning(
                    self,
                    "Alias Collision",
                    "An entry already uses one of these spoken aliases. Check 'Overwrite colliding entry' or pick a different name.",
                )
                return
            if collisions and self.overwrite_cb.isChecked():
                # Update existing resource id when explicitly overwriting.
                target_id = collisions[0].existing_id
                existing = self.registry.get_resource(target_id)
                if existing and existing.kind == resource.kind:
                    data = resource.to_dict()
                    data["id"] = target_id
                    resource = type(existing).from_dict(data)

        self.registry.upsert(resource, log=False)
        self.saved_resource = resource
        self.accept()
