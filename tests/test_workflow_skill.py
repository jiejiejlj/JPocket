"""Exercise the portable workflow installer in isolated, non-Git projects."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/tools/git-workflow-template/scripts/setup_workflow.py"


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
        self.assertIn(b"](docs/development-workflow.md)", index)
        self.assertTrue(self.guide.is_file())
        edited = self.guide.read_bytes() + b"\n## Local release checks\n"
        self.guide.write_bytes(edited)
        self.invoke("--apply")
        self.assertEqual(self.agents.read_bytes(), index)
        self.assertEqual(self.guide.read_bytes(), edited)

    def test_custom_project(self):
        original = "# 项目约定\r\n\r\n保留此段。\r\n".encode("utf-8-sig")
        self.agents.write_bytes(original)
        self.invoke("--apply", "--doc", "guides/git.md", "--remote", "upstream",
                    "--main", "trunk", "--dev", "develop")
        index = self.agents.read_bytes()
        self.assertTrue(index.startswith(original))
        self.assertNotIn(b"\n", index.replace(b"\r\n", b""))
        self.assertIn(b"](guides/git.md)", index)
        text = (self.root / "guides/git.md").read_text(encoding="utf-8")
        commands = re.findall(r"\bgit [^`\r\n]+", text)
        for ref in ("upstream/develop", "upstream/trunk"):
            self.assertTrue(any(ref in cmd for cmd in commands), commands)
        self.assertFalse(self.guide.exists())

    def test_existing_link_and_guide(self):
        index = "[团队规范](./docs/development-workflow.md#约定)\r\n".encode("utf-8-sig")
        self.agents.write_bytes(index)
        self.guide.parent.mkdir()
        content = "## 约定\r\n\r\n自定义规则".encode()
        self.guide.write_bytes(content)
        self.invoke("--apply")
        self.assertEqual(self.agents.read_bytes(), index)
        self.assertEqual(self.guide.read_bytes(), content)

    def test_example_link_is_not_an_entry(self):
        example = "# 项目\n\n## Git 工作流\n\n```md\n[示例](指南/分支%20管理.md)\n```"
        self.agents.write_text(example, encoding="utf-8")
        args = ("--apply", "--doc", "指南/分支 管理.md")
        self.invoke(*args)
        text = self.agents.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(example))
        self.assertIn("](指南/分支%20管理.md)", text[len(example):])
        self.assertEqual(text.count("## Git 工作流"), 1)
        self.assertTrue((self.root / "指南/分支 管理.md").is_file())
        self.invoke(*args)
        self.assertEqual(self.agents.read_text(encoding="utf-8"), text)

    def test_invalid_arguments_leave_project_untouched(self):
        for args in (("--doc", "../outside.md"), ("--doc", "AGENTS.md"), ("--doc", ".git/guide.md"),
                     ("--dev", "dev;echo"), ("--remote", "-bad"),
                     ("--main", "same", "--dev", "same")):
            with self.subTest(args=args):
                self.invoke("--apply", *args, success=False)
                self.assertEqual(list(self.root.iterdir()), [])
                self.assertFalse((self.root.parent / "outside.md").exists())
