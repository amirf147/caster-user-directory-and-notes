# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Catppuccin-inspired dark QSS theme for the Caster Resource Registry dialogs.
Self-contained so tracked code has no dependency on untracked plugins.
"""

COLOR_BG_WINDOW = "#1e1e2e"
COLOR_BG_PANEL = "#252538"
COLOR_BG_HOVER = "#313244"
COLOR_BG_SELECTED = "#45475a"
COLOR_BG_INPUT = "#181825"
COLOR_BORDER = "#3b3d54"
COLOR_TEXT_PRIMARY = "#cdd6f4"
COLOR_TEXT_MUTED = "#a6adc8"
COLOR_ACCENT = "#89b4fa"
COLOR_ACCENT_HOVER = "#b4befe"
COLOR_OK = "#2ecc71"
COLOR_WARN = "#f39c12"
COLOR_ERROR = "#e74c3c"


def get_stylesheet() -> str:
    return f"""
    QDialog, QWidget {{
        background-color: {COLOR_BG_WINDOW};
        color: {COLOR_TEXT_PRIMARY};
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px;
    }}
    QLabel#headerTitle {{
        font-size: 16px;
        font-weight: 700;
        color: {COLOR_TEXT_PRIMARY};
    }}
    QLabel#sourceBadge {{
        color: {COLOR_ACCENT};
        font-size: 12px;
        font-weight: 600;
    }}
    QLabel#mutedLabel {{
        color: {COLOR_TEXT_MUTED};
        font-size: 12px;
    }}
    QLabel#okBadge {{
        color: {COLOR_OK};
        font-size: 12px;
    }}
    QLabel#warnBadge {{
        color: {COLOR_WARN};
        font-size: 12px;
    }}
    QLabel#errorBadge {{
        color: {COLOR_ERROR};
        font-size: 12px;
    }}
    QLineEdit, QPlainTextEdit, QComboBox {{
        background-color: {COLOR_BG_INPUT};
        color: {COLOR_TEXT_PRIMARY};
        border: 1px solid {COLOR_BORDER};
        border-radius: 6px;
        padding: 6px 10px;
        font-size: 13px;
        selection-background-color: {COLOR_ACCENT};
        selection-color: {COLOR_BG_WINDOW};
    }}
    QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
        border: 1px solid {COLOR_ACCENT};
    }}
    QComboBox QAbstractItemView {{
        background-color: {COLOR_BG_PANEL};
        color: {COLOR_TEXT_PRIMARY};
        selection-background-color: {COLOR_BG_SELECTED};
    }}
    QPushButton {{
        background-color: {COLOR_BG_PANEL};
        color: {COLOR_TEXT_PRIMARY};
        border: 1px solid {COLOR_BORDER};
        border-radius: 6px;
        padding: 6px 14px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background-color: {COLOR_BG_HOVER};
        border-color: {COLOR_ACCENT};
    }}
    QPushButton#primaryButton {{
        background-color: {COLOR_ACCENT};
        color: {COLOR_BG_WINDOW};
        border: none;
    }}
    QPushButton#primaryButton:hover {{
        background-color: {COLOR_ACCENT_HOVER};
    }}
    QPushButton#dangerButton {{
        border-color: {COLOR_ERROR};
        color: {COLOR_ERROR};
    }}
    QPushButton#dangerButton:hover {{
        background-color: #3b2328;
    }}
    QCheckBox {{
        spacing: 8px;
        color: {COLOR_TEXT_PRIMARY};
    }}
    QGroupBox {{
        background-color: {COLOR_BG_PANEL};
        border: 1px solid {COLOR_BORDER};
        border-radius: 8px;
        margin-top: 8px;
        padding: 12px 10px 10px 10px;
        font-weight: 600;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 4px;
        color: {COLOR_ACCENT};
    }}
    QTableWidget {{
        background-color: {COLOR_BG_INPUT};
        border: 1px solid {COLOR_BORDER};
        border-radius: 6px;
        gridline-color: {COLOR_BORDER};
        selection-background-color: {COLOR_BG_SELECTED};
        selection-color: {COLOR_TEXT_PRIMARY};
    }}
    QHeaderView::section {{
        background-color: {COLOR_BG_PANEL};
        color: {COLOR_TEXT_MUTED};
        border: none;
        border-bottom: 1px solid {COLOR_BORDER};
        padding: 6px 8px;
        font-weight: 600;
    }}
    QTabWidget::pane {{
        border: 1px solid {COLOR_BORDER};
        border-radius: 8px;
        background-color: {COLOR_BG_PANEL};
        top: -1px;
    }}
    QTabBar::tab {{
        background-color: {COLOR_BG_WINDOW};
        color: {COLOR_TEXT_MUTED};
        border: 1px solid {COLOR_BORDER};
        border-bottom: none;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
        padding: 6px 14px;
        margin-right: 4px;
        font-weight: 600;
    }}
    QTabBar::tab:selected {{
        background-color: {COLOR_BG_PANEL};
        color: {COLOR_ACCENT};
        border-bottom: 1px solid {COLOR_BG_PANEL};
    }}
    """
