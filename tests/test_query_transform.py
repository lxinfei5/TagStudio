# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from pathlib import Path

import pytest

from tagstudio.core.library.alchemy.enums import BrowsingState
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.query_lang.parser import Parser
from tagstudio.core.query_lang.transform import folder_path_constraint, with_folder_filter


def assert_same_semantics(query_a: str, query_b: str):
    """Assert two query strings parse into the same AST."""
    assert str(Parser(query_a).parse()) == str(Parser(query_b).parse())


class TestFolderPathConstraint:
    def test_simple_folder(self):
        assert folder_path_constraint("a") == "a/*"

    def test_nested_folder(self):
        assert folder_path_constraint("photos/2024") == "photos/2024/*"

    def test_wildcards_are_escaped(self):
        assert folder_path_constraint("100* ?[x]") == "100[*] [?][[]x]/*"

    def test_folder_with_spaces(self):
        assert folder_path_constraint("My Photos") == "My Photos/*"


class TestWithFolderFilter:
    def test_add_to_empty_query(self):
        assert with_folder_filter("", "a") == 'path:"a/*"'

    def test_remove_from_empty_query(self):
        assert with_folder_filter("", None) == ""

    def test_empty_folder_string_removes_filter(self):
        assert with_folder_filter('path:"a/*"', "") == ""

    def test_appends_to_query_without_path(self):
        assert with_folder_filter('tag:"red"', "a") == 'tag:"red" path:"a/*"'

    def test_replaces_quoted_path_term(self):
        assert with_folder_filter('tag:"red" path:"old/*"', "new") == 'tag:"red" path:"new/*"'

    def test_replaces_bare_path_term(self):
        assert with_folder_filter('tag:"red" path:old', "new") == 'tag:"red" path:"new/*"'

    def test_replaces_multiple_path_terms(self):
        assert with_folder_filter('path:a path:"b/*" tag:"x"', "new") == 'tag:"x" path:"new/*"'

    def test_removal_cleans_trailing_and(self):
        assert with_folder_filter('tag:"red" and path:"x/*"', None) == 'tag:"red"'

    def test_removal_cleans_leading_and(self):
        assert with_folder_filter('path:"x/*" and tag:"red"', None) == 'tag:"red"'

    def test_removal_keeps_surrounding_terms(self):
        assert with_folder_filter('tag:"a" and path:"x" and tag:"b"', None) == 'tag:"a" tag:"b"'

    def test_removal_of_negated_path(self):
        assert with_folder_filter('not path:"x"', None) == ""

    def test_removal_of_negated_path_among_terms(self):
        assert with_folder_filter('tag:"a" and not path:"x"', None) == 'tag:"a"'

    def test_or_branch_with_path_is_dropped(self):
        # Documented behavior: folder navigation is an AND filter; OR branches
        # containing only a path constraint are removed with the constraint.
        assert with_folder_filter('tag:"a" or path:"x"', "n") == 'tag:"a" path:"n/*"'

    def test_parenthesized_or_is_preserved(self):
        result = with_folder_filter('(tag:"a" or tag:"b") path:"x/*"', "n")
        assert result == '(tag:"a" or tag:"b") path:"n/*"'

    def test_round_trip_preserves_semantics_of_implicit_terms(self):
        result = with_folder_filter('red circle path:"old"', "new")
        assert_same_semantics(result, 'tag:"red" tag:"circle" path:"new/*"')

    def test_unparseable_query_falls_back_to_append(self):
        assert with_folder_filter("tag:(", "a") == 'tag:( path:"a/*"'

    def test_folder_with_spaces_is_quoted(self):
        result = with_folder_filter("", "My Photos")
        assert result == 'path:"My Photos/*"'
        assert Parser(result).parse() is not None

    def test_folder_with_quote_is_escaped(self):
        result = with_folder_filter("", 'a"b')
        assert_same_semantics(result, 'path:"a\\"b/*"')

    def test_resulting_queries_stay_parseable(self):
        cases = [
            with_folder_filter('tag:"red" path:old', "new"),
            with_folder_filter('(tag:"a" or tag:"b") and path:"x"', "n"),
            with_folder_filter('not path:"x" tag:"y"', None),
        ]
        for query in cases:
            assert Parser(query).parse() is not None


@pytest.mark.parametrize(
    ["folder", "expected_paths"],
    [
        ("a", ["a/x.png", "a/sub/y.png"]),
        ("a/sub", ["a/sub/y.png"]),
    ],
)
def test_folder_filter_matches_recursively(
    library: Library, folder: str, expected_paths: list[str]
):
    library.add_entries(
        [
            Entry(path=Path("a/x.png"), fields=[]),
            Entry(path=Path("a/sub/y.png"), fields=[]),
            Entry(path=Path("ab/z.png"), fields=[]),
        ]
    )
    query = with_folder_filter("", folder)
    results = library.search_library(
        BrowsingState.from_search_query(query),
        page_size=100,
    )
    found = [e.path.as_posix() for e in library.get_entries(results.ids)]
    assert set(found) == set(expected_paths)


def test_folder_filter_is_case_sensitive_for_mixed_case_folders(library: Library):
    library.add_entries(
        [
            Entry(path=Path("Photos/x.png"), fields=[]),
            Entry(path=Path("photos/y.png"), fields=[]),
        ]
    )
    query = with_folder_filter("", "Photos")
    results = library.search_library(BrowsingState.from_search_query(query), page_size=100)
    assert results.total_count == 1
    assert library.get_entries(results.ids)[0].path.as_posix() == "Photos/x.png"


def test_folder_filter_ignores_sibling_folder_prefixes(library: Library):
    library.add_entries(
        [
            Entry(path=Path("2024/photo.png"), fields=[]),
            Entry(path=Path("2024backup/photo.png"), fields=[]),
        ]
    )
    query = with_folder_filter("", "2024")
    results = library.search_library(BrowsingState.from_search_query(query), page_size=100)
    assert results.total_count == 1
    assert library.get_entries(results.ids)[0].path.as_posix() == "2024/photo.png"
