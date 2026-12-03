"""Keep game rules independent and prevent development-only runtime imports."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def imports(path):
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield node.module or ''


class ArchitectureTests(unittest.TestCase):
    def test_runtime_has_no_dependency_on_tests_or_development_tools(self):
        for path in (ROOT/'fih').rglob('*.py'):
            for name in imports(path):
                self.assertNotIn(name.split('.')[0], ('tests', 'tools', 'scripts'), (path, name))

    def test_rules_do_not_depend_on_rendering_or_screen_management(self):
        for name in ('fishing/rules.py', 'fishing/reeling.py', 'fishing/shake.py',
                     'bosses/encounter.py', 'gameplay/cheats.py'):
            for dependency in imports(ROOT/'fih'/name):
                self.assertFalse(dependency.startswith(('pygame', 'fih.ui', 'fih.screens', 'fih.app')),
                                 (name, dependency))


if __name__ == '__main__':
    unittest.main()
