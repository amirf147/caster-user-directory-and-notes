# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Foreground Context Capture Package

Provides pluggable strategy extractors to capture folders, files, URLs,
terminal working directories, selected text snippets, and active applications.
"""

from caster_user_content.resources.capture.base import (
    ContextExtractor,
    ForegroundWindow,
    get_foreground_window,
    preserve_clipboard,
    suggest_spoken_name,
)
from caster_user_content.resources.capture.service import ContextCaptureService, capture_service

__all__ = [
    "ContextCaptureService",
    "ContextExtractor",
    "ForegroundWindow",
    "capture_service",
    "get_foreground_window",
    "preserve_clipboard",
    "suggest_spoken_name",
]
