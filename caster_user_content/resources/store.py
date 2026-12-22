# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Atomic TOML Persistence Layer for Caster Resources

Reads and writes `data/resources.toml` with `tomlkit` (bundled in Caster's
runtime environment), performing atomic writes via a same-directory temp file
and `os.replace()`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import tempfile
from typing import Dict, List, Optional

import tomlkit

from caster_user_content.resources.models import (
    ApplicationResource,
    CommandResource,
    DirectoryResource,
    FileResource,
    ProjectResource,
    RESOURCE_SECTION_MAP,
    Resource,
    SnippetResource,
    WebsiteResource,
)

SCHEMA_VERSION = 1


def default_store_path() -> Path:
    """Resolve `<caster_user>/data/resources.toml` relative to this package."""
    return Path(__file__).resolve().parents[2] / "data" / "resources.toml"


@dataclass
class ResourceSnapshot:
    """In-memory representation of a parsed `resources.toml` document."""

    schema_version: int = SCHEMA_VERSION
    variables: Dict[str, str] = field(default_factory=dict)
    directories: List[DirectoryResource] = field(default_factory=list)
    files: List[FileResource] = field(default_factory=list)
    websites: List[WebsiteResource] = field(default_factory=list)
    applications: List[ApplicationResource] = field(default_factory=list)
    commands: List[CommandResource] = field(default_factory=list)
    projects: List[ProjectResource] = field(default_factory=list)
    snippets: List[SnippetResource] = field(default_factory=list)

    def collection_for(self, kind: str) -> List[Resource]:
        section = RESOURCE_SECTION_MAP.get(kind)
        if not section:
            raise ValueError(f"Unknown resource kind: {kind!r}")
        return getattr(self, section)

    def all_resources(self) -> List[Resource]:
        items: List[Resource] = []
        items.extend(self.directories)
        items.extend(self.files)
        items.extend(self.websites)
        items.extend(self.applications)
        items.extend(self.commands)
        items.extend(self.projects)
        items.extend(self.snippets)
        return items

    def get_by_id(self, resource_id: str) -> Optional[Resource]:
        for item in self.all_resources():
            if item.id == resource_id:
                return item
        return None


def _build_toml_value(value):
    """Use multiline basic strings for multiline snippet values."""
    if isinstance(value, str) and "\n" in value:
        return tomlkit.string(value, multiline=True)
    return value


class ResourceStore:
    """Persistent TOML store supporting atomic saves and mtime tracking."""

    def __init__(self, path: Optional[Path] = None):
        self.path = Path(path) if path is not None else default_store_path()

    def exists(self) -> bool:
        return self.path.exists()

    def get_mtime_ns(self) -> Optional[int]:
        try:
            return self.path.stat().st_mtime_ns
        except OSError:
            return None

    def load(self) -> ResourceSnapshot:
        """Load and deserialize `resources.toml`. Returns an empty snapshot if absent."""
        if not self.path.exists():
            return ResourceSnapshot()

        with open(self.path, "r", encoding="utf-8") as fh:
            raw = tomlkit.parse(fh.read()).unwrap()

        variables = {str(k): str(v) for k, v in raw.get("variables", {}).items()}
        return ResourceSnapshot(
            schema_version=int(raw.get("schema_version", SCHEMA_VERSION)),
            variables=variables,
            directories=[DirectoryResource.from_dict(d) for d in raw.get("directories", [])],
            files=[FileResource.from_dict(d) for d in raw.get("files", [])],
            websites=[WebsiteResource.from_dict(d) for d in raw.get("websites", [])],
            applications=[ApplicationResource.from_dict(d) for d in raw.get("applications", [])],
            commands=[CommandResource.from_dict(d) for d in raw.get("commands", [])],
            projects=[ProjectResource.from_dict(d) for d in raw.get("projects", [])],
            snippets=[SnippetResource.from_dict(d) for d in raw.get("snippets", [])],
        )

    def _serialize_snapshot(self, snapshot: ResourceSnapshot) -> tomlkit.TOMLDocument:
        doc = tomlkit.document()
        doc.add(tomlkit.comment("Caster Unified Resource Registry (untracked local file)"))
        doc.add(tomlkit.comment("Auto-reloaded live by ResourceRegistry when saved."))
        doc.add(tomlkit.nl())
        doc["schema_version"] = snapshot.schema_version
        doc.add(tomlkit.nl())

        vars_table = tomlkit.table()
        for k, v in snapshot.variables.items():
            vars_table[k] = v
        doc["variables"] = vars_table

        sections = [
            ("directories", snapshot.directories),
            ("files", snapshot.files),
            ("websites", snapshot.websites),
            ("applications", snapshot.applications),
            ("commands", snapshot.commands),
            ("projects", snapshot.projects),
            ("snippets", snapshot.snippets),
        ]

        for section_name, items in sections:
            if not items:
                continue
            aot = tomlkit.aot()
            for item in items:
                tbl = tomlkit.table()
                for k, v in item.to_dict().items():
                    tbl[k] = _build_toml_value(v)
                aot.append(tbl)
            doc.add(tomlkit.nl())
            doc[section_name] = aot

        return doc

    def save(self, snapshot: ResourceSnapshot) -> None:
        """Atomically persist `snapshot` to disk via a same-directory temp file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        doc = self._serialize_snapshot(snapshot)
        serialized = tomlkit.dumps(doc)

        fd, tmp_path = tempfile.mkstemp(prefix=".resources_", suffix=".tmp", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as tmp_fh:
                tmp_fh.write(serialized)
                tmp_fh.flush()
                os.fsync(tmp_fh.fileno())
            os.replace(tmp_path, self.path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def upsert(self, resource: Resource) -> ResourceSnapshot:
        """Insert or replace a resource by `id` (preserving position if updating)."""
        snapshot = self.load()
        collection = snapshot.collection_for(resource.kind)
        for idx, existing in enumerate(collection):
            if existing.id == resource.id:
                collection[idx] = resource
                break
        else:
            # Ensure no stale item with the same id exists in another section.
            for section in RESOURCE_SECTION_MAP.values():
                items = getattr(snapshot, section)
                items[:] = [it for it in items if it.id != resource.id]
            collection.append(resource)
        self.save(snapshot)
        return snapshot

    def delete(self, resource_id: str) -> bool:
        """Remove a resource by `id` across all sections. Returns True if removed."""
        snapshot = self.load()
        removed = False
        for section in RESOURCE_SECTION_MAP.values():
            items = getattr(snapshot, section)
            new_items = [it for it in items if it.id != resource_id]
            if len(new_items) != len(items):
                items[:] = new_items
                removed = True
        if removed:
            self.save(snapshot)
        return removed
