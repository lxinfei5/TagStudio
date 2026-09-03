# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import PurePosixPath


@dataclass
class FolderNode:
    """A folder node derived from the paths of library entries.

    Attributes:
        name: Display name of the folder. Empty for the library root.
        path: Relative POSIX path of the folder. Empty for the library root.
        children: Child folders sorted by name.
        file_count: Number of entries directly inside this folder.
    """

    name: str
    path: str
    children: dict[str, "FolderNode"] = field(default_factory=dict)
    file_count: int = 0


def build_folder_tree(entry_paths: Iterable[str | PurePosixPath]) -> FolderNode:
    """Build a folder tree from the paths of library entries.

    Args:
        entry_paths: Relative entry paths (POSIX style).

    Returns:
        The root folder node ("") with one child per unique folder.
    """
    root = FolderNode(name="", path="")
    # PurePosixPath collapses duplicate separators, so normalization and
    # deduplication happen on the parsed parts.
    normalized_paths = sorted({PurePosixPath(p).parts for p in map(str, entry_paths)})
    for parts in normalized_paths:
        # A path with no filename component cannot count as an entry.
        if not parts or not parts[-1]:
            continue

        node = root
        for depth, part in enumerate(parts[:-1], start=1):
            child = node.children.get(part)
            if child is None:
                child = FolderNode(name=part, path="/".join(parts[:depth]))
                node.children[part] = child
            node = child
        node.file_count += 1

    _sort_children(root)
    return root


def _sort_children(node: FolderNode) -> None:
    """Sort the children of a node and all of its descendants by name."""
    node.children = {name: node.children[name] for name in sorted(node.children)}
    for child in node.children.values():
        _sort_children(child)
