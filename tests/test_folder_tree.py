# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from tagstudio.core.library.folder_tree import build_folder_tree


class TestBuildFolderTree:
    def test_empty_paths_give_root_only(self):
        root = build_folder_tree([])
        assert root.path == ""
        assert root.name == ""
        assert root.file_count == 0
        assert root.children == {}

    def test_root_level_files_are_counted_on_root(self):
        root = build_folder_tree(["a.png", "b.jpg"])
        assert root.file_count == 2
        assert root.children == {}

    def test_nested_path_creates_folder_chain(self):
        root = build_folder_tree(["a/b/c/file.md"])
        assert root.file_count == 0
        a = root.children["a"]
        assert a.path == "a"
        assert a.file_count == 0
        b = a.children["b"]
        assert b.path == "a/b"
        assert b.file_count == 0
        c = b.children["c"]
        assert c.path == "a/b/c"
        assert c.file_count == 1

    def test_sibling_folders_are_sorted(self):
        root = build_folder_tree(["b/x.png", "a/x.png", "c/x.png"])
        assert list(root.children.keys()) == ["a", "b", "c"]

    def test_files_in_same_folder_are_aggregated(self):
        root = build_folder_tree(["a/1.png", "a/2.png", "a/3.png"])
        assert root.children["a"].file_count == 3

    def test_duplicate_paths_counted_once(self):
        root = build_folder_tree(["a/1.png", "a/1.png"])
        assert root.children["a"].file_count == 1

    def test_mixed_root_files_and_folders(self):
        root = build_folder_tree(["top.png", "a/x.png"])
        assert root.file_count == 1
        assert list(root.children.keys()) == ["a"]

    def test_intermediate_folder_with_no_direct_files(self):
        root = build_folder_tree(["a/b/c.png", "a/d.png"])
        a = root.children["a"]
        assert a.file_count == 1
        assert a.children["b"].file_count == 1
        assert a.children["b"].children == {}

    def test_deep_nesting(self):
        root = build_folder_tree(["l1/l2/l3/l4/l5/file.png"])
        node = root
        for part in ["l1", "l2", "l3", "l4", "l5"]:
            node = node.children[part]
        assert node.file_count == 1

    def test_duplicate_paths_dont_create_duplicate_nodes(self):
        root = build_folder_tree(["a/b//x.png", "a/b/x.png"])
        assert list(root.children["a"].children.keys()) == ["b"]
        assert root.children["a"].children["b"].file_count == 1

    def test_many_folders_scale(self):
        paths = [f"folder_{i // 10}/sub_{i}/file_{i}.png" for i in range(2_000)]
        root = build_folder_tree(paths)
        assert len(root.children) == 200
        assert sum(child.file_count for child in root.children.values()) == 0
