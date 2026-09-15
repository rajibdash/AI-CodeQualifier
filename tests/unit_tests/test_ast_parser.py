from __future__ import annotations

import unittest

from tools.ast_parser import detect_language, parse_source


class AstParserTests(unittest.TestCase):
    def test_detect_language_from_extension(self) -> None:
        self.assertEqual(detect_language("example.py"), "python")
        self.assertEqual(detect_language("example.cpp"), "cpp")

    def test_parse_python_source_captures_classes_and_functions(self) -> None:
        result = parse_source(
            "class Example:\n    def run(self):\n        return 1\n",
            language="python",
        )
        child_kinds = [child.kind for child in result.root.children]
        self.assertIn("ClassDef", child_kinds)
        class_node = next(child for child in result.root.children if child.kind == "ClassDef")
        self.assertEqual(class_node.name, "Example")
        self.assertTrue(any(grandchild.kind == "FunctionDef" for grandchild in class_node.children))

    def test_parse_cpp_source_captures_structural_nodes(self) -> None:
        result = parse_source(
            "#include <vector>\nclass Demo {};\nint main() { return 0; }\n",
            language="cpp",
        )
        kinds = [child.kind for child in result.root.children]
        self.assertIn("include", kinds)
        self.assertIn("class", kinds)
        self.assertIn("function", kinds)

    def test_parse_go_source_preserves_import_name(self) -> None:
        result = parse_source(
            'import "fmt"\nfunc main() {}\n',
            language="go",
        )
        import_node = next(child for child in result.root.children if child.kind == "import")
        function_node = next(child for child in result.root.children if child.kind == "function")
        self.assertEqual(import_node.name, "fmt")
        self.assertEqual(function_node.name, "main")


if __name__ == "__main__":
    unittest.main()
