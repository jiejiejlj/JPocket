"""Check the workflow template and the AGENTS.md entry in the skill."""
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills/tools/git-workflow-template"
TEMPLATE = "git-workflow-template.md"


class WorkflowTemplateTests(unittest.TestCase):
    def test_manual_invocation_with_optional_directory(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        _, frontmatter, body = skill.split("---", 2)
        self.assertIn("disable-model-invocation: true", frontmatter)
        self.assertRegex(frontmatter, r'(?m)^argument-hint: "\[.*docs/.*\]"$')
        self.assertIn("`docs/`", body)

    def test_single_template_is_ready_to_copy(self):
        assets = SKILL / "assets"
        self.assertEqual(list(assets.glob("*.md")), [assets / TEMPLATE])
        template = (assets / TEMPLATE).read_text(encoding="utf-8")
        self.assertNotIn("{{", template)
        self.assertIn("`dev` → `release/<版本>` → `main`", template)
        self.assertIn("`main` → `dev`", template)

    def test_inline_entry_links_to_the_installed_template(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"](assets/{TEMPLATE})", skill)
        entry = skill.split("```md\n", 1)[1].split("```", 1)[0]
        self.assertTrue(entry.startswith("## git workflow template\n"))
        self.assertEqual(entry.count("]("), 1)
        for directory in ("docs/", "guides/team/", "./"):
            doc = (Path(directory) / TEMPLATE).as_posix()
            self.assertIn(f"]({doc})", entry.replace("{{doc}}", doc))
