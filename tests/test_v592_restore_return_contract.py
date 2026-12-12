"""Ensure every browser restore path satisfies the four-value caller contract."""
import ast
from pathlib import Path
import unittest


class BrowserRestoreContractTests(unittest.TestCase):
    def test_all_returns_have_four_values(self):
        source = Path(__file__).resolve().parents[1] / "browser_autosave_v592.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        target = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "mount_browser_autosave"
        )
        statements = [n for n in ast.walk(target) if isinstance(n, ast.Return)]
        self.assertGreaterEqual(len(statements), 3)
        for statement in statements:
            with self.subTest(line=statement.lineno):
                self.assertIsInstance(statement.value, ast.Tuple)
                self.assertEqual(len(statement.value.elts), 4)


if __name__ == "__main__":
    unittest.main()
