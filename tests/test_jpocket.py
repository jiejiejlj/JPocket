from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import jpocket  # noqa: E402


def skill_md(name: str, description: str | None = "Does a thing. Use when testing.") -> str:
    lines = ["---", f"name: {name}"]
    if description is not None:
        lines.append(f"description: {description}")
    lines += ["---", "", f"# {name}", ""]
    return "\n".join(lines)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def make_repo(root: Path, skills: dict[str, str], version: str = "0.1.0") -> Path:
    """Write the four minimal manifests and the given skills/<name>/SKILL.md files."""
    write_json(root / ".claude-plugin/plugin.json", {"name": "jpocket", "version": version})
    write_json(root / "plugin.json", {"name": "jpocket", "version": version})
    write_json(
        root / ".claude-plugin/marketplace.json",
        {"name": "jpocket", "owner": {"name": "x"}, "plugins": [{"name": "jpocket", "source": "./"}]},
    )
    write_json(
        root / ".agents/plugins/marketplace.json",
        {"name": "jpocket", "plugins": [{"name": "jpocket", "source": {"source": "url", "url": "./"}}]},
    )
    (root / "skills").mkdir(exist_ok=True)
    for name, text in skills.items():
        d = root / "skills" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")
    return root


def run_main(argv: list[str], **kwargs) -> int:
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        return jpocket.main(argv, **kwargs)


class TempDirTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write_skill(self, dir_name: str, text: str) -> Path:
        d = self.tmp / "skills" / dir_name
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")
        return d


class ParseFrontmatterTest(unittest.TestCase):
    def test_parse_frontmatter_block_and_quoted(self):
        text = "---\nname: a-b\ndescription: >\n  first line\n  second: line\nother: 'x: y'\n---\nbody\n"
        fm = jpocket.parse_frontmatter(text)
        self.assertEqual(fm["name"], "a-b")
        self.assertEqual(fm["description"], "first line second: line")
        self.assertEqual(fm["other"], "x: y")

    def test_parse_frontmatter_literal_block(self):
        text = "---\ndescription: |\n  line one\n  line two\nname: x\n---\n"
        fm = jpocket.parse_frontmatter(text)
        self.assertEqual(fm["description"], "line one\nline two")
        self.assertEqual(fm["name"], "x")

    def test_parse_frontmatter_crlf(self):
        fm = jpocket.parse_frontmatter("---\r\nname: a\r\ndescription: d\r\n---\r\n")
        self.assertEqual(fm, {"name": "a", "description": "d"})

    def test_parse_frontmatter_missing_raises(self):
        with self.assertRaises(ValueError):
            jpocket.parse_frontmatter("# no frontmatter\n")

    def test_parse_frontmatter_unclosed_raises(self):
        with self.assertRaises(ValueError):
            jpocket.parse_frontmatter("---\nname: a\n")

    def test_parse_frontmatter_unquoted_colon_raises(self):
        # Invalid YAML: Claude Code would load the skill with no fields at all.
        with self.assertRaises(ValueError) as ctx:
            jpocket.parse_frontmatter("---\nname: a\ndescription: Use when: testing\n---\n")
        self.assertIn("description", str(ctx.exception))


class CheckSkillTest(TempDirTestCase):
    def test_valid_skill_passes(self):
        d = self.write_skill("foo", skill_md("foo"))
        self.assertEqual(jpocket.check_skill(d), [])

    def test_name_must_match_directory(self):
        d = self.write_skill("foo", skill_md("bar"))
        errors = jpocket.check_skill(d)
        self.assertEqual(len(errors), 1)
        self.assertIn("foo", errors[0])
        self.assertIn("bar", errors[0])

    def test_name_format_rejected(self):
        for bad in ["Foo_Bar", "a--b", "-a", "a" * 65]:
            with self.subTest(name=bad):
                d = self.write_skill(bad, skill_md(bad))
                self.assertEqual(len(jpocket.check_skill(d)), 1, bad)

    def test_missing_description(self):
        d = self.write_skill("foo", skill_md("foo", description=None))
        errors = jpocket.check_skill(d)
        self.assertEqual(len(errors), 1)
        self.assertIn("description", errors[0])

    def test_template_description_rejected(self):
        d = self.write_skill("foo", skill_md("foo", "TODO — say what this skill does."))
        errors = jpocket.check_skill(d)
        self.assertEqual(len(errors), 1)
        self.assertIn("TODO", errors[0])

    def test_missing_skill_md(self):
        d = self.tmp / "skills" / "foo"
        d.mkdir(parents=True)
        errors = jpocket.check_skill(d)
        self.assertEqual(len(errors), 1)
        self.assertIn("SKILL.md", errors[0])

    def test_missing_frontmatter(self):
        d = self.write_skill("foo", "# foo\n\nno frontmatter here\n")
        errors = jpocket.check_skill(d)
        self.assertEqual(len(errors), 1)
        self.assertIn("frontmatter", errors[0])

    def test_description_length_counts_characters(self):
        ok = self.write_skill("ok", skill_md("ok", "汉" * 1024))
        self.assertEqual(jpocket.check_skill(ok), [])
        long = self.write_skill("long", skill_md("long", "汉" * 1025))
        errors = jpocket.check_skill(long)
        self.assertEqual(len(errors), 1)
        self.assertIn("1024", errors[0])


class ValidateRepoTest(TempDirTestCase):
    def test_validate_ignores_plain_files_in_skills(self):
        make_repo(self.tmp, {"foo": skill_md("foo")})
        (self.tmp / "skills" / ".DS_Store").write_bytes(b"\x00\x01")
        (self.tmp / "skills" / "notes.txt").write_text("hi", encoding="utf-8")
        self.assertEqual(jpocket.validate(self.tmp), [])

    def test_validate_reports_no_skills(self):
        make_repo(self.tmp, {})
        self.assertEqual(jpocket.validate(self.tmp), ["no skills found in skills/"])

    def test_versions_must_match(self):
        make_repo(self.tmp, {"foo": skill_md("foo")})
        write_json(self.tmp / "plugin.json", {"name": "jpocket", "version": "0.2.0"})
        errors = jpocket.validate(self.tmp)
        self.assertEqual(len(errors), 1)
        self.assertIn("0.1.0", errors[0])
        self.assertIn("0.2.0", errors[0])

    def test_version_must_be_semver(self):
        make_repo(self.tmp, {"foo": skill_md("foo")}, version="v1")
        errors = jpocket.validate(self.tmp)
        self.assertTrue(errors)
        self.assertTrue(all("v1" in e for e in errors), errors)

    def test_plugin_names_must_match(self):
        make_repo(self.tmp, {"foo": skill_md("foo")})
        write_json(
            self.tmp / ".agents/plugins/marketplace.json",
            {"name": "jpocket", "plugins": [{"name": "other", "source": "./"}]},
        )
        errors = jpocket.validate(self.tmp)
        self.assertEqual(len(errors), 1)
        self.assertIn(".agents/plugins/marketplace.json", errors[0])

    def test_invalid_json_reported(self):
        make_repo(self.tmp, {"foo": skill_md("foo")})
        (self.tmp / "plugin.json").write_text("{", encoding="utf-8")
        errors = jpocket.validate(self.tmp)
        self.assertTrue(any("plugin.json" in e for e in errors), errors)

    def test_missing_manifest_reported(self):
        make_repo(self.tmp, {"foo": skill_md("foo")})
        (self.tmp / ".agents/plugins/marketplace.json").unlink()
        errors = jpocket.validate(self.tmp)
        self.assertEqual(len(errors), 1)
        self.assertIn(".agents/plugins/marketplace.json", errors[0])

    def test_repo_itself_validates(self):
        self.assertEqual(jpocket.validate(jpocket.REPO_ROOT), [])

    def test_main_validate_exit_codes(self):
        good = self.tmp / "good"
        good.mkdir()
        make_repo(good, {"foo": skill_md("foo")})
        self.assertEqual(run_main(["validate", "--no-claude"], root=good), 0)

        bad = self.tmp / "bad"
        bad.mkdir()
        make_repo(bad, {"foo": skill_md("bar")})
        self.assertEqual(run_main(["validate", "--no-claude"], root=bad), 1)


if __name__ == "__main__":
    unittest.main()
