"""Check the assets used to add a workflow guide and its AGENTS.md entry."""
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills/tools/git-workflow-template"


class WorkflowTemplateTests(unittest.TestCase):
    def asset(self, name):
        path = f"assets/{name}"
        self.assertIn(f"]({path})", (SKILL / "SKILL.md").read_text(encoding="utf-8"))
        return (SKILL / path).read_text(encoding="utf-8")

    def test_branch_names_in_both_templates(self):
        for name in ("simple-workflow.md", "development-workflow.md"):
            with self.subTest(name=name):
                guide = self.asset(name).replace("{{dev}}", "next").replace("{{main}}", "stable")
                self.assertIn("`next`", guide)
                self.assertIn("`stable`", guide)
                self.assertNotIn("{{", guide)

    def test_entry_is_a_single_link_to_the_guide(self):
        doc = "docs/development-workflow.md"
        entry = self.asset("agents-entry.md").replace("{{doc}}", doc)
        self.assertTrue(entry.startswith("## git workflow template\n"))
        self.assertEqual(entry.count("]("), 1)
        self.assertIn(f"]({doc})", entry)
