# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Typed Object-Oriented Resource Entity Model

Defines the resource class hierarchy, variable interpolation resolver, and
foreground context capture DTO shared across the store, registry, GUI, and rules.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Mapping, Optional, Tuple

from caster_user_content.resources.spec_expander import expand_spoken_spec

_VAR_REF_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def slugify_id(raw: str, prefix: str = "res") -> str:
    """Create a deterministic TOML-friendly identifier from a name or phrase."""
    cleaned = re.sub(r"[\[\]\(\)\|]", " ", (raw or "").lower())
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned).strip("_")
    if not cleaned:
        return prefix
    if cleaned[0].isdigit():
        cleaned = f"{prefix}_{cleaned}"
    return cleaned


class VariableResolver:
    """Expands `${var}`, `%ENV%`, and leading `~` references inside resource values."""

    def __init__(self, variables: Optional[Mapping[str, str]] = None):
        self._variables: Dict[str, str] = dict(variables or {})

    @property
    def variables(self) -> Dict[str, str]:
        return dict(self._variables)

    def resolve(self, value: str, max_depth: int = 8) -> str:
        """Recursively resolve `${var}`, `%ENV_VAR%`, and leading `~` placeholders."""
        if not value or not isinstance(value, str):
            return value

        current = value
        for _ in range(max_depth):
            changed = False

            def _replace(match: re.Match[str]) -> str:
                nonlocal changed
                key = match.group(1)
                if key in self._variables:
                    changed = True
                    return str(self._variables[key])
                env_val = os.environ.get(key)
                if env_val is not None:
                    changed = True
                    return env_val
                return match.group(0)

            updated = _VAR_REF_RE.sub(_replace, current)
            current = updated
            if not changed:
                break

        current = os.path.expandvars(current)
        if current == "~" or current.startswith(("~/", "~\\")):
            current = os.path.expanduser(current)
        return current

    def collapse(self, raw_path: str) -> str:
        """
        Replace the longest matching resolved variable prefix with `${var}` syntax.
        Used by the Quick-Add dialog's 'Use Variable' helper to keep TOML portable.
        """
        if not raw_path:
            return raw_path

        norm_target = os.path.normcase(os.path.normpath(raw_path)).replace("\\", "/")
        candidates: List[Tuple[int, str, str]] = []
        for var_name in self._variables:
            resolved = self.resolve(f"${{{var_name}}}")
            if not resolved or "${" in resolved:
                continue
            norm_prefix = os.path.normcase(os.path.normpath(resolved)).replace("\\", "/").rstrip("/")
            if norm_prefix:
                candidates.append((len(norm_prefix), var_name, norm_prefix))

        # Also consider USERPROFILE / LOCALAPPDATA when not explicitly defined in variables.
        for env_key in ("LOCALAPPDATA", "APPDATA", "USERPROFILE"):
            if env_key not in self._variables and env_key in os.environ:
                norm_prefix = os.path.normcase(os.path.normpath(os.environ[env_key])).replace("\\", "/").rstrip("/")
                if norm_prefix:
                    candidates.append((len(norm_prefix), env_key, norm_prefix))

        candidates.sort(key=lambda item: item[0], reverse=True)
        raw_forward = raw_path.replace("\\", "/")
        for prefix_len, var_name, norm_prefix in candidates:
            if norm_target == norm_prefix:
                return f"${{{var_name}}}"
            if norm_target.startswith(norm_prefix + "/"):
                suffix = raw_forward[prefix_len:]
                if not suffix.startswith("/"):
                    suffix = "/" + suffix
                return f"${{{var_name}}}{suffix}"
        return raw_path


def _dedupe_expand(specs: Tuple[str, ...] | List[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for spec in specs:
        for phrase in expand_spoken_spec(spec):
            if phrase not in seen:
                seen.add(phrase)
                out.append(phrase)
    return out


@dataclass(frozen=True)
class Resource(ABC):
    """Base entity for every managed Caster resource."""

    id: str
    spoken: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    description: str = ""

    @property
    @abstractmethod
    def kind(self) -> str:
        """Canonical TOML section / resource kind."""

    def expanded_spoken_forms(self) -> List[str]:
        """Return deduplicated literal spoken phrases for Dragonfly DictLists."""
        return _dedupe_expand(self.spoken)

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Serialize entity to a TOML-compatible dict omitting empty defaults."""

    def _base_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {"id": self.id}
        if self.spoken:
            data["spoken"] = list(self.spoken)
        if self.tags:
            data["tags"] = list(self.tags)
        if self.description:
            data["description"] = self.description
        return data


@dataclass(frozen=True)
class DirectoryResource(Resource):
    """A filesystem directory navigable from CLI shells and/or File Explorer."""

    path: str = ""
    scopes: Tuple[str, ...] = ("cli", "explorer")

    @property
    def kind(self) -> str:
        return "directory"

    def resolve(self, resolver: VariableResolver) -> str:
        return resolver.resolve(self.path)

    def to_dict(self) -> Dict[str, Any]:
        data = self._base_dict()
        data["path"] = self.path
        if self.scopes:
            data["scopes"] = list(self.scopes)
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DirectoryResource:
        return cls(
            id=str(data["id"]),
            spoken=tuple(data.get("spoken", ())),
            tags=tuple(data.get("tags", ())),
            description=str(data.get("description", "")),
            path=str(data.get("path", "")),
            scopes=tuple(data.get("scopes", ("cli", "explorer"))),
        )


@dataclass(frozen=True)
class FileResource(Resource):
    """A filesystem file whose basename is derived automatically from `path`."""

    path: str = ""
    category: str = "general"
    scopes: Tuple[str, ...] = ("editor", "ide_quick_open")
    filename_override: str = ""

    @property
    def kind(self) -> str:
        return "file"

    def resolve(self, resolver: VariableResolver) -> str:
        return resolver.resolve(self.path)

    def filename(self, resolver: VariableResolver) -> str:
        if self.filename_override:
            return self.filename_override
        resolved = self.resolve(resolver)
        return Path(resolved).name if resolved else ""

    def to_dict(self) -> Dict[str, Any]:
        data = self._base_dict()
        data["path"] = self.path
        if self.category:
            data["category"] = self.category
        if self.scopes:
            data["scopes"] = list(self.scopes)
        if self.filename_override:
            data["filename_override"] = self.filename_override
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> FileResource:
        return cls(
            id=str(data["id"]),
            spoken=tuple(data.get("spoken", ())),
            tags=tuple(data.get("tags", ())),
            description=str(data.get("description", "")),
            path=str(data.get("path", "")),
            category=str(data.get("category", "general")),
            scopes=tuple(data.get("scopes", ("editor", "ide_quick_open"))),
            filename_override=str(data.get("filename_override", "")),
        )


@dataclass(frozen=True)
class WebsiteResource(Resource):
    """A web URL or browser-internal address (e.g. `about:preferences`)."""

    url: str = ""
    category: str = "general"
    insertable: bool = False

    @property
    def kind(self) -> str:
        return "website"

    def resolve(self, resolver: VariableResolver) -> str:
        return resolver.resolve(self.url)

    def to_dict(self) -> Dict[str, Any]:
        data = self._base_dict()
        data["url"] = self.url
        if self.category:
            data["category"] = self.category
        if self.insertable:
            data["insertable"] = True
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> WebsiteResource:
        return cls(
            id=str(data["id"]),
            spoken=tuple(data.get("spoken", ())),
            tags=tuple(data.get("tags", ())),
            description=str(data.get("description", "")),
            url=str(data.get("url", "")),
            category=str(data.get("category", "general")),
            insertable=bool(data.get("insertable", False)),
        )


@dataclass(frozen=True)
class ApplicationResource(Resource):
    """A desktop or mobile application unifying titles, aliases, executables, and launch metadata."""

    display_name: str = ""
    window_titles: Tuple[str, ...] = ()
    window_aliases: Tuple[str, ...] = ()
    window_alias_priority: int = 100
    executable: str = ""
    exe_names: Tuple[str, ...] = ()
    start_menu_query: str = ""
    tab_switch_mode: str = "none"  # "ctrl_tab" | "ctrl_pgdn" | "none"
    platform: str = "windows"  # "windows" | "phone"

    @property
    def kind(self) -> str:
        return "application"

    def expanded_window_aliases(self) -> List[str]:
        return _dedupe_expand(self.window_aliases)

    def resolve_executable(self, resolver: VariableResolver) -> str:
        return resolver.resolve(self.executable)

    def to_dict(self) -> Dict[str, Any]:
        data = self._base_dict()
        data["display_name"] = self.display_name
        if self.window_titles:
            data["window_titles"] = list(self.window_titles)
        if self.window_aliases:
            data["window_aliases"] = list(self.window_aliases)
        if self.window_alias_priority != 100:
            data["window_alias_priority"] = self.window_alias_priority
        if self.executable:
            data["executable"] = self.executable
        if self.exe_names:
            data["exe_names"] = list(self.exe_names)
        if self.start_menu_query:
            data["start_menu_query"] = self.start_menu_query
        if self.tab_switch_mode and self.tab_switch_mode != "none":
            data["tab_switch_mode"] = self.tab_switch_mode
        if self.platform and self.platform != "windows":
            data["platform"] = self.platform
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ApplicationResource:
        return cls(
            id=str(data["id"]),
            spoken=tuple(data.get("spoken", ())),
            tags=tuple(data.get("tags", ())),
            description=str(data.get("description", "")),
            display_name=str(data.get("display_name", "")),
            window_titles=tuple(data.get("window_titles", ())),
            window_aliases=tuple(data.get("window_aliases", ())),
            window_alias_priority=int(data.get("window_alias_priority", 100)),
            executable=str(data.get("executable", "")),
            exe_names=tuple(data.get("exe_names", ())),
            start_menu_query=str(data.get("start_menu_query", "")),
            tab_switch_mode=str(data.get("tab_switch_mode", "none")),
            platform=str(data.get("platform", "windows")),
        )


@dataclass(frozen=True)
class CommandResource(Resource):
    """A shell executable/command snippet or Windows Run command."""

    command: str = ""
    shell_scopes: Tuple[str, ...] = ("powershell", "cmd")
    elevated: bool = False

    @property
    def kind(self) -> str:
        return "command"

    def resolve(self, resolver: VariableResolver) -> str:
        return resolver.resolve(self.command)

    def to_dict(self) -> Dict[str, Any]:
        data = self._base_dict()
        data["command"] = self.command
        if self.shell_scopes:
            data["shell_scopes"] = list(self.shell_scopes)
        if self.elevated:
            data["elevated"] = True
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CommandResource:
        return cls(
            id=str(data["id"]),
            spoken=tuple(data.get("spoken", ())),
            tags=tuple(data.get("tags", ())),
            description=str(data.get("description", "")),
            command=str(data.get("command", "")),
            shell_scopes=tuple(data.get("shell_scopes", ("powershell", "cmd"))),
            elevated=bool(data.get("elevated", False)),
        )


@dataclass(frozen=True)
class ProjectResource(Resource):
    """A repository or IDE workspace reference shared across GitHub Desktop and Antigravity."""

    repo_name: str = ""
    antigravity_name: str = ""
    directory_id: str = ""
    github_spoken: Tuple[str, ...] = ()
    antigravity_spoken: Tuple[str, ...] = ()

    @property
    def kind(self) -> str:
        return "project"

    def expanded_github_spoken(self) -> List[str]:
        return _dedupe_expand(self.github_spoken or self.spoken)

    def expanded_antigravity_spoken(self) -> List[str]:
        return _dedupe_expand(self.antigravity_spoken or self.spoken)

    def to_dict(self) -> Dict[str, Any]:
        data = self._base_dict()
        if self.repo_name:
            data["repo_name"] = self.repo_name
        if self.antigravity_name:
            data["antigravity_name"] = self.antigravity_name
        if self.directory_id:
            data["directory_id"] = self.directory_id
        if self.github_spoken:
            data["github_spoken"] = list(self.github_spoken)
        if self.antigravity_spoken:
            data["antigravity_spoken"] = list(self.antigravity_spoken)
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ProjectResource:
        return cls(
            id=str(data["id"]),
            spoken=tuple(data.get("spoken", ())),
            tags=tuple(data.get("tags", ())),
            description=str(data.get("description", "")),
            repo_name=str(data.get("repo_name", "")),
            antigravity_name=str(data.get("antigravity_name", "")),
            directory_id=str(data.get("directory_id", "")),
            github_spoken=tuple(data.get("github_spoken", ())),
            antigravity_spoken=tuple(data.get("antigravity_spoken", ())),
        )


@dataclass(frozen=True)
class SnippetResource(Resource):
    """Insertable text snippet (`INSERTABLE_TEXT`) supporting `${var}` interpolation."""

    text: str = ""
    category: str = "general"

    @property
    def kind(self) -> str:
        return "snippet"

    def resolve(self, resolver: VariableResolver) -> str:
        return resolver.resolve(self.text)

    def to_dict(self) -> Dict[str, Any]:
        data = self._base_dict()
        data["text"] = self.text
        if self.category:
            data["category"] = self.category
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SnippetResource:
        return cls(
            id=str(data["id"]),
            spoken=tuple(data.get("spoken", ())),
            tags=tuple(data.get("tags", ())),
            description=str(data.get("description", "")),
            text=str(data.get("text", "")),
            category=str(data.get("category", "general")),
        )


@dataclass
class CapturedResource:
    """Intermediate payload produced by foreground context extractors for Quick-Add."""

    kind: str  # "directory" | "file" | "website" | "application" | "command" | "snippet"
    value: str
    suggested_name: str = ""
    source_app: str = ""
    scopes: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "value": self.value,
            "suggested_name": self.suggested_name,
            "source_app": self.source_app,
            "scopes": list(self.scopes),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CapturedResource:
        return cls(
            kind=str(data.get("kind", "directory")),
            value=str(data.get("value", "")),
            suggested_name=str(data.get("suggested_name", "")),
            source_app=str(data.get("source_app", "")),
            scopes=list(data.get("scopes", [])),
            metadata=dict(data.get("metadata", {})),
        )


RESOURCE_KIND_MAP = {
    "directory": DirectoryResource,
    "file": FileResource,
    "website": WebsiteResource,
    "application": ApplicationResource,
    "command": CommandResource,
    "project": ProjectResource,
    "snippet": SnippetResource,
}

RESOURCE_SECTION_MAP = {
    "directory": "directories",
    "file": "files",
    "website": "websites",
    "application": "applications",
    "command": "commands",
    "project": "projects",
    "snippet": "snippets",
}


def resource_from_dict(kind: str, data: Mapping[str, Any]) -> Resource:
    """Deserialize a typed Resource instance from its kind and mapping."""
    cls = RESOURCE_KIND_MAP.get(kind)
    if cls is None:
        raise ValueError(f"Unknown resource kind: {kind!r}")
    return cls.from_dict(data)
