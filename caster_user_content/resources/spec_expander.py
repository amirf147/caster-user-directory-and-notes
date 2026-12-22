# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Dragonfly Spoken Spec Expander

Deterministically expands choice specification syntax such as optional tokens
`[my] documents` and alternatives `(fire | firefox) c c r` into literal
lowercase strings compatible with `dragonfly.DictList`.
"""

import re
from typing import List

_WHITESPACE_RE = re.compile(r"\s+")
_DIGIT_RE = re.compile(r"\d")


def _normalize_phrase(text: str) -> str:
    """Lowercase and collapse redundant whitespace."""
    return _WHITESPACE_RE.sub(" ", text).strip().lower()


def _parse_expr(spec: str, pos: int, stop_chars: str) -> tuple[List[str], int]:
    """Parse an alternation expression `seq (| seq)*` until end or a stop char."""
    branches: List[str] = []
    while True:
        seq_parts, pos = _parse_seq(spec, pos, stop_chars + "|")
        branches.extend(seq_parts)
        if pos < len(spec) and spec[pos] == "|":
            pos += 1
            continue
        break
    return branches, pos


def _parse_seq(spec: str, pos: int, stop_chars: str) -> tuple[List[str], int]:
    """Parse a concatenation sequence of literals, `[opt]`, and `(group)`."""
    results: List[str] = [""]
    buf: List[str] = []

    def flush_buf() -> None:
        nonlocal results
        if buf:
            chunk = "".join(buf)
            buf.clear()
            results = [r + chunk for r in results]

    n = len(spec)
    while pos < n:
        ch = spec[pos]
        if ch in stop_chars:
            break
        if ch == "[":
            flush_buf()
            inner, pos = _parse_expr(spec, pos + 1, "]")
            if pos < n and spec[pos] == "]":
                pos += 1
            # Optional group: combine with empty string or any inner alternative.
            options = [""] + inner
            new_results: List[str] = []
            for prefix in results:
                for opt in options:
                    # Insert space boundary when concatenating non-empty tokens without one.
                    if prefix and opt and not prefix[-1].isspace() and not opt[0].isspace():
                        new_results.append(prefix + " " + opt)
                    else:
                        new_results.append(prefix + opt)
            results = new_results
        elif ch == "(":
            flush_buf()
            inner, pos = _parse_expr(spec, pos + 1, ")")
            if pos < n and spec[pos] == ")":
                pos += 1
            new_results = []
            for prefix in results:
                for opt in inner:
                    if prefix and opt and not prefix[-1].isspace() and not opt[0].isspace():
                        new_results.append(prefix + " " + opt)
                    else:
                        new_results.append(prefix + opt)
            results = new_results
        else:
            buf.append(ch)
            pos += 1

    flush_buf()
    return results, pos


def expand_spoken_spec(spec: str) -> List[str]:
    """
    Expand a Dragonfly spoken spec into unique, normalized literal phrases.

    Examples:
        "[my] documents" -> ["documents", "my documents"]
        "(fire | firefox) c c r" -> ["fire c c r", "firefox c c r"]
        "wind | windsurf" -> ["wind", "windsurf"]
    """
    if not spec or not spec.strip():
        return []

    raw_phrases, _ = _parse_expr(spec.strip(), 0, "")
    seen = set()
    expanded: List[str] = []
    for phrase in raw_phrases:
        norm = _normalize_phrase(phrase)
        if norm and norm not in seen:
            seen.add(norm)
            expanded.append(norm)
    return expanded


def validate_spoken_phrase(spec: str) -> List[str]:
    """Return human-readable validation warnings for a spoken spec string."""
    warnings: List[str] = []
    stripped = (spec or "").strip()
    if not stripped:
        warnings.append("Spoken alias cannot be empty.")
        return warnings

    if stripped.count("[") != stripped.count("]"):
        warnings.append("Unmatched square brackets '[' / ']'.")
    if stripped.count("(") != stripped.count(")"):
        warnings.append("Unmatched parentheses '(' / ')'.")

    expanded = expand_spoken_spec(stripped)
    if not expanded:
        warnings.append("Spec expands to zero spoken phrases.")
        return warnings

    for phrase in expanded:
        if _DIGIT_RE.search(phrase):
            warnings.append(f"Phrase '{phrase}' contains digits; spell numbers as words for Kaldi (e.g. 'two').")
    return warnings
