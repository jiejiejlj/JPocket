"""Check the workflow template and the AGENTS.md entry in the skill."""
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills/tools/git-workflow-template"
TEMPLATE = "git-workflow-template.md"


class WorkflowTemplateTests(unittest.TestCase):
    def test_manual_invocation_with_optional_directory(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        frontmatter = skill.split("---", 2)[1]
        self.assertIn("disable-model-invocation: true", frontmatter)
        self.assertRegex(frontmatter, r'(?m)^argument-hint: "\[.*docs/.*\]"$')

    def test_single_template_supports_custom_branches(self):
        assets = SKILL / "assets"
        self.assertEqual(list(assets.glob("*.md")), [assets / TEMPLATE])
        template = (assets / TEMPLATE).read_text(encoding="utf-8")
        guide = template.replace("{{dev}}", "next").replace("{{main}}", "stable")
        self.assertIn("`next`", guide)
        self.assertIn("`stable`", guide)
        self.assertNotIn("{{", guide)

    def test_inline_entry_links_to_the_installed_template(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"](assets/{TEMPLATE})", skill)
        entry = skill.split("```md\n", 1)[1].split("```", 1)[0]
        self.assertTrue(entry.startswith("## git workflow template\n"))
        self.assertEqual(entry.count("]("), 1)
        for directory in ("docs/", "guides/team/", "./"):
            doc = (Path(directory) / TEMPLATE).as_posix()
            self.assertIn(f"]({doc})", entry.replace("{{doc}}", doc))
