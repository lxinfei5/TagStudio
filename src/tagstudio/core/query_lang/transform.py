# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from tagstudio.core.query_lang.ast import (
    AST,
    ANDList,
    Constraint,
    ConstraintType,
    Not,
    ORList,
    Property,
)
from tagstudio.core.query_lang.parser import Parser
from tagstudio.core.query_lang.util import ParsingError


def folder_path_constraint(folder: str) -> str:
    """Return the path constraint value matching all entries inside a folder.

    SQLite GLOB's `*` crosses path separators, so `<folder>/*` matches every
    descendant of the folder. Glob metacharacters in the folder name are
    escaped so they only match themselves.

    Args:
        folder: Relative POSIX path of the folder.

    Returns:
        The constraint value to use with `path:`.
    """
    escaped = folder.replace("[", "[[]").replace("*", "[*]").replace("?", "[?]")
    return f"{escaped}/*"


def with_folder_filter(query: str, folder: str | None) -> str:
    """Combine a search query with a folder filter.

    Any existing path constraint is replaced by the new folder so that
    folder navigation never stacks contradictory path filters. Passing an
    empty folder (or None) removes the path constraint entirely. The result
    is rebuilt through the query language so that dangling boolean operators
    are never left behind.

    Args:
        query: The current search query.
        folder: Relative POSIX folder path, or None/"" for no folder filter.

    Returns:
        The combined search query.
    """
    folder = folder.strip() if folder else ""
    try:
        ast = Parser(query).parse()
    except ParsingError:
        # The user query cannot be parsed (e.g. mid-typing); append naively
        # rather than discarding their input.
        path_term = f'path:"{folder_path_constraint(folder)}"' if folder else ""
        return f"{query} {path_term}".strip()

    filtered = _remove_path_constraints(ast)

    if not folder:
        return _serialize(filtered) if filtered is not None else ""

    path_constraint = Constraint(
        ConstraintType.Path,
        folder_path_constraint(folder),
        [],
    )
    if filtered is None:
        return _serialize(path_constraint)

    combined: AST = (
        ANDList([filtered, path_constraint])
        if not isinstance(filtered, ANDList)
        else ANDList(filtered.terms + [path_constraint])
    )
    return _serialize(combined)


def _remove_path_constraints(node: AST) -> AST | None:
    """Drop all path constraints from an AST, returning None if nothing remains."""
    if isinstance(node, Constraint):
        return None if node.type is ConstraintType.Path else node
    if isinstance(node, Not):
        child = _remove_path_constraints(node.child)
        return Not(child) if child is not None else None
    if isinstance(node, ANDList | ORList):
        terms = [
            term
            for term in (_remove_path_constraints(child) for child in _terms_of(node))
            if term is not None
        ]
        if not terms:
            return None
        if len(terms) == 1:
            return terms[0]
        return ANDList(terms) if isinstance(node, ANDList) else ORList(terms)
    return node


def _terms_of(node: ANDList | ORList) -> list[AST]:
    return node.terms if isinstance(node, ANDList) else node.elements


def _serialize(node: AST) -> str:
    """Render an AST back into its query language text form."""
    if isinstance(node, ANDList):
        return " ".join(
            f"({_serialize(term)})" if isinstance(term, ORList) else _serialize(term)
            for term in node.terms
        )
    if isinstance(node, ORList):
        return " or ".join(_serialize(element) for element in node.elements)
    if isinstance(node, Not):
        child = (
            f"({_serialize(node.child)})"
            if isinstance(node.child, ANDList | ORList)
            else _serialize(node.child)
        )
        return f"not {child}"
    if isinstance(node, Constraint):
        result = f"{node.type.name.lower()}:{_quote(node.value)}"
        if node.properties:
            properties = ",".join(f"{prop.key}={_quote(prop.value)}" for prop in node.properties)
            result += f"[{properties}]"
        return result
    if isinstance(node, Property):
        return f"{node.key}={_quote(node.value)}"
    raise ValueError(f"Unknown AST node: {node}")  # pragma: nocover


def _quote(value: str) -> str:
    """Quote a literal for the query language, escaping quotes and backslashes."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
