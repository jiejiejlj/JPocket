"""Check the copyable workflow and its AGENTS.md entry."""
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/tools/git-workflow-template"
TEMPLATE = "git-workflow-template.md"
ENTRY = "## Git Workflow\n\n执行 Git 操作前，必须阅读并遵循 [Git 工作流]({doc})。"


class WorkflowTemplateTests(unittest.TestCase):
    def test_manual_invocation_with_optional_directory(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        _, frontmatter, body = skill.split("---", 2)
        self.assertIn("disable-model-invocation: true", frontmatter)
        self.assertRegex(frontmatter, r'(?m)^argument-hint: "\[.*docs/.*\]"$')
        self.assertIn("`docs/`", body)
        policy = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn("allow_implicit_invocation: false", policy)

    def test_single_template_is_ready_to_copy(self):
        assets = SKILL / "assets"
        self.assertEqual(list(assets.glob("*.md")), [assets / TEMPLATE])
        template = (assets / TEMPLATE).read_text(encoding="utf-8")
        self.assertNotIn("{{", template)
        self.assertIn("`dev` → `<类型>/<主题>` → `dev`", template)
        self.assertIn("`dev` → `release/<版本>` → `main`", template)
        self.assertIn("`main` → `hotfix/<版本>` → `main`", template)
        self.assertIn("`main` → `dev`", template)

    def test_inline_entry_links_to_the_installed_template(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"](assets/{TEMPLATE})", skill)
        entries = re.findall(r"^```md\n(.*?)\n```$", skill, re.MULTILINE | re.DOTALL)
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry.count("]("), 1)
        for directory in ("docs/", "guides/team/", "./"):
            with self.subTest(directory=directory):
                doc = (Path(directory) / TEMPLATE).as_posix()
                self.assertEqual(entry.replace("{{doc}}", doc), ENTRY.format(doc=doc))

    def test_project_has_one_working_entry(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        headings = re.findall(r"^## git workflow(?: template)?$", agents, re.I | re.M)
        self.assertEqual(headings, ["## Git Workflow"])
        doc = f"docs/{TEMPLATE}"
        self.assertIn(ENTRY.format(doc=doc), agents)
        self.assertEqual(agents.count(f"]({doc})"), 1)
        self.assertTrue((ROOT / doc).is_file())
