"""Check manual invocation and the prompt copied into a new conversation."""
import re
import unittest
from pathlib import Path

from scripts.jpocket import parse_frontmatter


SKILL = Path(__file__).resolve().parents[1] / "skills/daily/topic-handoff"


class TopicHandoffTests(unittest.TestCase):
    def test_manual_invocation_with_optional_topic(self):
        fields = parse_frontmatter((SKILL / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(fields["disable-model-invocation"], "true")
        self.assertRegex(fields["argument-hint"], r"^\[.+\]$")
        policy = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertRegex(policy, r"(?m)^policy:\n +allow_implicit_invocation: false$")

    def test_prompt_quotes_one_path_including_spaces(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        prompts = re.findall(r"^```text\n(.*?)\n```$", skill, re.MULTILINE | re.DOTALL)
        self.assertEqual(len(prompts), 1)
        for path in (r"C:\Temp\My Notes\阅读计划.md", "/tmp/My Notes/阅读计划.md"):
            with self.subTest(path=path):
                prompt = prompts[0].replace("<交接文档的完整绝对路径>", path)
                self.assertEqual(prompt.count(path), 1)
                self.assertIn(f'"{path}"', prompt.splitlines())
