# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Unified Object-Oriented Resource Registry Package

Consolidates paths, files, websites, applications, commands, projects, and
insertable text snippets into a single TOML-backed registry with live per-rule
Dragonfly DictList hot-reloading.
"""

from caster_user_content.resources.models import (
    ApplicationResource,
    CapturedResource,
    CommandResource,
    DirectoryResource,
    FileResource,
    ProjectResource,
    Resource,
    SnippetResource,
    VariableResolver,
    WebsiteResource,
)
from caster_user_content.resources.registry import CollisionInfo, ResourceRegistry, resource_registry
from caster_user_content.resources.spec_expander import expand_spoken_spec, validate_spoken_phrase
from caster_user_content.resources.store import ResourceSnapshot, ResourceStore, default_store_path

__all__ = [
    "ApplicationResource",
    "CapturedResource",
    "CollisionInfo",
    "CommandResource",
    "DirectoryResource",
    "FileResource",
    "ProjectResource",
    "Resource",
    "ResourceRegistry",
    "ResourceSnapshot",
    "ResourceStore",
    "SnippetResource",
    "VariableResolver",
    "WebsiteResource",
    "default_store_path",
    "expand_spoken_spec",
    "resource_registry",
    "validate_spoken_phrase",
]
