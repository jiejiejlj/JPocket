"""Exercise the portable workflow installer in isolated, non-Git projects."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/tools/git-workflow-template/scripts/setup_workflow.py"
ENTRY = "## git workflow template\n\n[Git 工作流索引](docs/development-workflow.md)\n"


class WorkflowSkillTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "sample project"
        self.root.mkdir()
        self.agents = self.root / "AGENTS.md"
        self.guide = self.root / "docs/development-workflow.md"

    def invoke(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", SCRIPT, self.root, *args],
            cwd=self.root.parent, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout

    def test_preview_and_repeat(self):
        self.assertTrue(self.invoke().strip())
        self.assertEqual(list(self.root.iterdir()), [])
        self.invoke("--apply")
        index = self.agents.read_bytes()
        self.assertEqual(index.decode("utf-8"), ENTRY)
        self.assertTrue(self.guide.is_file())
        edited = self.guide.read_bytes() + b"\n## Local release checks\n"
        self.guide.write_bytes(edited)
        self.invoke("--apply")
        self.assertEqual(self.agents.read_bytes(), index)
        self.assertEqual(self.guide.read_bytes(), edited)

    def test_simple_workflow_is_one_table_and_preserves_added_rules(self):
        self.invoke("--apply")
        text = self.guide.read_text(encoding="utf-8")
        title, *rows = [line for line in text.splitlines() if line.strip()]
        self.assertTrue(title.startswith("# "))
        self.assertEqual(len(rows), 4)  # header, separator and two rules
        self.assertIn("| `dev` |", rows[2])
        self.assertIn("直接提交", rows[2])
        self.assertIn("| `dev` → `main` |", rows[3])
        self.assertIn("明确要求", rows[3])
        self.assertIn("快进", rows[3])
        skill = (SCRIPT.parents[1] / "SKILL.md").read_text(encoding="utf-8")
        example = re.search(r"^\| .*topic/.*\|$", skill, re.M)
        self.assertIsNotNone(example)
        self.assertNotIn("topic/", text)
        self.assertEqual(example[0].count("|"), rows[0].count("|"))
        extended = text.replace(rows[3], rows[3] + "\n" + example[0])
        self.guide.write_text(extended, encoding="utf-8")
        self.invoke("--apply")
        self.assertEqual(self.guide.read_text(encoding="utf-8"), extended)

    def test_pr_workflow_is_available_without_rewriting_custom_rules(self):
        args = ("--workflow", "pr", "--dev", "next", "--main", "stable", "--remote", "upstream")
        self.invoke(*args, "--apply")
        text = self.guide.read_text(encoding="utf-8")
        intro, branch, tags = re.split(r"^## .+$", text, flags=re.M)
        _, definitions, workflow = re.split(r"^### .+$", branch, flags=re.M)
        self.assertIn("`upstream`", intro)
        self.assertRegex(intro, r"(?:推荐|建议).*PR")
        self.assertIn("commit message", intro.lower())
        self.assertIn("`next`", definitions)
        self.assertIn("`stable`", definitions)
        self.assertIn("`next` → `release/<版本>` → `stable`", workflow)
        self.assertIn("`stable` → `hotfix/<版本>` → `stable`", workflow)
        rows = [line for line in workflow.splitlines() if line.strip()]
        self.assertTrue(all(line.startswith("|") for line in rows))
        sync, = [row for row in rows if "`stable` → `next`" in row]
        self.assertIn("`stable`", sync.split("|")[1])
        self.assertIn("fast-forward", sync.lower())
        self.assertNotIn("chore/sync-release", workflow)
        self.assertIn("`stable`", tags)
        self.assertIn("commit", tags.lower())
        self.assert_guide_is_self_contained(text)
        edited = self.guide.read_bytes() + b"\n## Project rules\n"
        self.guide.write_bytes(edited)
        self.invoke("--workflow", "simple", "--apply")
        self.assertEqual(self.guide.read_bytes(), edited)
        self.assertEqual(self.agents.read_text(encoding="utf-8"), ENTRY)

    def test_custom_project(self):
        original = "# 项目约定\r\n\r\n保留此段。\r\n".encode("utf-8-sig")
        self.agents.write_bytes(original)
        self.invoke("--apply", "--doc", "guides/git.md", "--remote", "upstream",
                    "--main", "trunk", "--dev", "develop")
        index = self.agents.read_bytes()
        self.assertTrue(index.startswith(original))
        self.assertNotIn(b"\n", index.replace(b"\r\n", b""))
        expected = ENTRY.replace("docs/development-workflow.md", "guides/git.md").replace("\n", "\r\n")
        self.assertEqual(index, original + b"\r\n" + expected.encode())
        text = (self.root / "guides/git.md").read_text(encoding="utf-8")
        self.assertIn("| `develop` |", text)
        self.assertIn("`develop` → `trunk`", text)
        self.assertIn("`upstream`", text)
        self.assertNotRegex(text, r"`(dev|main|origin)`")
        self.assertFalse(self.guide.exists())

    def test_new_guide_links_only_to_existing_project_documents(self):
        documents = ["CONTRIBUTING.md", "TESTING.md", "CHANGELOG.md", ".github/pull_request_template.md"]
        for name in documents:
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"# Team rules\n")
        self.invoke("--apply", "--doc", "handbook/team/git.md")
        guide = self.root / "handbook/team/git.md"
        text = guide.read_text(encoding="utf-8")
        targets = re.findall(r"\]\(([^)#]+)\)", text)
        self.assertCountEqual(
            [(guide.parent / t).resolve() for t in targets],
            [(self.root / name).resolve() for name in documents],
        )
        for name in documents:
            self.assertEqual((self.root / name).read_bytes(), b"# Team rules\n")

    def test_empty_project_has_no_dangling_guide_links(self):
        self.invoke("--apply")
        self.assert_guide_is_self_contained(self.guide.read_text(encoding="utf-8"))

    def assert_guide_is_self_contained(self, text):
        self.assertNotIn("{{", text)
        self.assertNotRegex(text, r"\]\([^#]")
        headings = {h.lower().replace(" ", "-") for h in re.findall(r"^## (.+)$", text, re.M)}
        for anchor in re.findall(r"\]\(#([^)]+)\)", text):
            self.assertIn(anchor, headings)

    def test_other_references_do_not_replace_the_entry(self):
        index = "[团队规范](./docs/development-workflow.md#约定)\r\n".encode("utf-8-sig")
        self.agents.write_bytes(index)
        self.guide.parent.mkdir()
        content = "## 约定\r\n\r\n自定义规则".encode()
        self.guide.write_bytes(content)
        self.invoke("--apply")
        expected = index + b"\r\n" + ENTRY.replace("\n", "\r\n").encode()
        self.assertEqual(self.agents.read_bytes(), expected)
        self.invoke("--apply")
        self.assertEqual(self.agents.read_bytes(), expected)
        self.assertEqual(self.guide.read_bytes(), content)

    def test_migrate_only_the_old_generated_paragraph(self):
        old = ("**[开发流程与分支规范](docs/development-workflow.md)**　开始或继续任务前，"
               "查看 `git status -sb`，保留已有改动。按指南确认任务类型、工作分支、合并目标和验证步骤。")
        before = "# 开发约定\r\n\r\n" + old + "\r\n\r\n## 发布\r\n\r\n保留这段。"
        self.agents.write_bytes(before.encode("utf-8-sig"))
        self.invoke()
        self.assertEqual(self.agents.read_bytes(), before.encode("utf-8-sig"))
        self.invoke("--apply")
        expected = before.replace(old, ENTRY.rstrip().replace("\n", "\r\n")).encode("utf-8-sig")
        self.assertEqual(self.agents.read_bytes(), expected)
        self.invoke("--apply")
        self.assertEqual(self.agents.read_bytes(), expected)

        notes = "# 约定\n\n" + old + "\n\n保留这段。\n"
        self.agents.write_bytes(notes.encode())
        self.invoke("--apply")
        self.assertEqual(self.agents.read_text(encoding="utf-8"), "# 约定\n\n保留这段。\n\n" + ENTRY)
        self.invoke("--apply")

    def test_conflicting_sections_are_not_overwritten(self):
        for text in (ENTRY * 2, ENTRY + "\n项目自定义规则。\n"):
            with self.subTest(text=text):
                self.agents.write_bytes(text.encode())
                self.invoke("--apply", success=False)
                self.assertEqual(self.agents.read_bytes(), text.encode())
                self.assertFalse(self.guide.exists())

    def test_fill_empty_section_before_next_heading(self):
        original = "# 项目\n\n## git workflow template\n\n## 发布\n\n说明\n"
        self.agents.write_bytes(original.encode())
        self.invoke("--apply")
        self.assertEqual(self.agents.read_text(encoding="utf-8"), "# 项目\n\n" + ENTRY + "\n## 发布\n\n说明\n")

    def test_keep_custom_entry_and_surrounding_sections(self):
        original = "## git workflow template\n\n[团队规范](./docs/development-workflow.md)\n\n## 发布\n"
        self.agents.write_bytes(original.encode())
        self.invoke("--apply")
        self.assertEqual(self.agents.read_bytes(), original.encode())
        self.assertTrue(self.guide.is_file())

    def test_example_link_is_not_an_entry(self):
        example = "# 项目\n\n## Git 工作流\n\n```md\n## git workflow template\n\n[示例](指南/分支%20管理.md)\n```"
        self.agents.write_text(example, encoding="utf-8")
        args = ("--apply", "--doc", "指南/分支 管理.md")
        self.invoke(*args)
        text = self.agents.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(example))
        self.assertEqual(text[len(example):], "\n\n" + ENTRY.replace("docs/development-workflow.md", "指南/分支%20管理.md"))
        self.assertEqual(text.count("## Git 工作流"), 1)
        self.assertTrue((self.root / "指南/分支 管理.md").is_file())
        self.invoke(*args)
        self.assertEqual(self.agents.read_text(encoding="utf-8"), text)

    def test_invalid_arguments_leave_project_untouched(self):
        for args in (("--doc", "../outside.md"), ("--doc", "AGENTS.md"), ("--doc", ".git/guide.md"),
                     ("--dev", "dev;echo"), ("--remote", "-bad"),
                     ("--workflow", "other"),
                     ("--main", "same", "--dev", "same")):
            with self.subTest(args=args):
                self.invoke("--apply", *args, success=False)
                self.assertEqual(list(self.root.iterdir()), [])
                self.assertFalse((self.root.parent / "outside.md").exists())
