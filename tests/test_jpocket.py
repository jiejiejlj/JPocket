from __future__ import annotations

import io
import json
import os
import shutil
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
        # Invalid YAML for strict parsers (PyYAML, likely Codex).
        with self.assertRaises(ValueError) as ctx:
            jpocket.parse_frontmatter("---\nname: a\ndescription: Use when: testing\n---\n")
        self.assertIn("description", str(ctx.exception))

    def fm(self, *lines: str) -> dict[str, str]:
        return jpocket.parse_frontmatter("\n".join(["---", *lines, "---", ""]))

    def test_single_quoted_lone_apostrophe_raises(self):
        # Claude Code 2.1.346 loads this skill with empty metadata.
        with self.assertRaises(ValueError):
            self.fm("description: 'Use when the user's repo needs work.'")

    def test_single_quoted_doubled_apostrophe_unescapes(self):
        self.assertEqual(self.fm("description: 'it''s fine'")["description"], "it's fine")

    def test_double_quoted_trailing_text_raises(self):
        with self.assertRaises(ValueError):
            self.fm('description: "Hello" world')

    def test_double_quoted_escapes(self):
        self.assertEqual(self.fm(r'description: "say \"hi\" now"')["description"], 'say "hi" now')

    def test_plain_leading_indicator_raises(self):
        for value in ["`code` thing", "@user thing", "[x] thing", "*bold* thing", "& more",
                      "! bang", "% pct", "{a} b", "- item", "| pipe text", "> quote text"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.fm(f"description: {value}")

    def test_plain_comment_marker_raises(self):
        # Valid YAML, but everything after ' #' is silently dropped.
        with self.assertRaises(ValueError):
            self.fm("description: Fixes issue #12 and more")

    def test_plain_continuation_lines_fold(self):
        fm = self.fm("description: first part", "  second part", "name: x")
        self.assertEqual(fm["description"], "first part second part")
        self.assertEqual(fm["name"], "x")

    def test_plain_continuation_colon_raises(self):
        with self.assertRaises(ValueError):
            self.fm("description: Helps write commits. Use when the user asks",
                    "  for a message, e.g. note: fix bug.")

    def test_value_on_next_line_folds(self):
        self.assertEqual(self.fm("description:", "  Does a thing.", "  Use when testing.")["description"],
                         "Does a thing. Use when testing.")

    def test_nested_structures_are_skipped(self):
        fm = self.fm("metadata:", "  author: x", "  version: '1'",
                     "allowed-tools:", "  - Read", "  - Bash(git:*)",
                     "name: a", "description: d")
        self.assertEqual((fm["name"], fm["description"]), ("a", "d"))

    def test_block_header_variants(self):
        self.assertEqual(self.fm("description: >+", "  folded text")["description"], "folded text")
        self.assertEqual(self.fm("description: |2-", "  literal text")["description"], "literal text")

    def test_quoted_value_split_across_lines_raises(self):
        with self.assertRaises(ValueError):
            self.fm('description: "starts here', '  ends here"')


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

    def test_repo_has_no_skill_md_outside_skills(self):
        # Installers such as `npx skills add` may scan the whole repo for SKILL.md files;
        # a stray one (e.g. the template) would be installed as a broken "{{name}}" skill.
        stray = [
            p.relative_to(jpocket.REPO_ROOT).as_posix()
            for p in jpocket.REPO_ROOT.rglob("SKILL.md")
            if not p.relative_to(jpocket.REPO_ROOT).parts[0] in ("skills", ".git", ".superpowers")
        ]
        self.assertEqual(stray, [])

    def test_main_validate_exit_codes(self):
        good = self.tmp / "good"
        good.mkdir()
        make_repo(good, {"foo": skill_md("foo")})
        self.assertEqual(run_main(["validate", "--no-claude"], root=good), 0)

        bad = self.tmp / "bad"
        bad.mkdir()
        make_repo(bad, {"foo": skill_md("bar")})
        self.assertEqual(run_main(["validate", "--no-claude"], root=bad), 1)


class NewSkillTest(TempDirTestCase):
    def setUp(self) -> None:
        super().setUp()
        make_repo(self.tmp, {})
        (self.tmp / "templates").mkdir()
        shutil.copy(jpocket.REPO_ROOT / jpocket.TEMPLATE, self.tmp / jpocket.TEMPLATE)

    def test_new_skill_creates_from_template(self):
        path = jpocket.new_skill(self.tmp, "my-skill")
        self.assertEqual(path, self.tmp / "skills" / "my-skill" / "SKILL.md")
        text = path.read_text(encoding="utf-8")
        self.assertEqual(jpocket.parse_frontmatter(text)["name"], "my-skill")
        self.assertIn("# my-skill", text)
        self.assertNotIn("{{name}}", text)
        errors = jpocket.check_skill(path.parent)
        self.assertEqual(len(errors), 1)
        self.assertIn("TODO", errors[0])

    def test_new_skill_rejects_bad_names(self):
        for bad in ["My-Skill", "my skill", "技能", "-a", "a" * 65, "../escape"]:
            with self.subTest(name=bad):
                with self.assertRaises(ValueError):
                    jpocket.new_skill(self.tmp, bad)
                self.assertEqual(list((self.tmp / "skills").iterdir()), [])
        self.assertFalse((self.tmp / "escape").exists())

    def test_new_skill_refuses_existing(self):
        existing = self.write_skill("foo", "original\n")
        with self.assertRaises(ValueError):
            jpocket.new_skill(self.tmp, "foo")
        self.assertEqual((existing / "SKILL.md").read_text(encoding="utf-8"), "original\n")


class BumpTest(TempDirTestCase):
    def setUp(self) -> None:
        super().setUp()
        make_repo(self.tmp, {"foo": skill_md("foo")})
        write_json(
            self.tmp / "plugin.json",
            {"$schema": "https://example/schema.json", "name": "jpocket", "version": "0.1.0", "description": "中文"},
        )
        self.marketplaces = {
            rel: (self.tmp / rel).read_bytes() for rel in jpocket.MANIFEST_FILES if rel not in jpocket.VERSION_FILES
        }

    def test_bump_updates_both_versions(self):
        jpocket.bump(self.tmp, "0.2.0")
        self.assertEqual(
            (self.tmp / ".claude-plugin/plugin.json").read_text(encoding="utf-8"),
            '{\n  "name": "jpocket",\n  "version": "0.2.0"\n}\n',
        )
        self.assertEqual(
            (self.tmp / "plugin.json").read_text(encoding="utf-8"),
            '{\n  "$schema": "https://example/schema.json",\n  "name": "jpocket",\n'
            '  "version": "0.2.0",\n  "description": "中文"\n}\n',
        )
        for rel, before in self.marketplaces.items():
            self.assertEqual((self.tmp / rel).read_bytes(), before, rel)
        self.assertEqual(jpocket.validate(self.tmp), [])

    def test_bump_rejects_invalid_version_atomically(self):
        before = {rel: (self.tmp / rel).read_bytes() for rel in jpocket.VERSION_FILES}
        for bad in ["v1.2.3", "1.2", "1.2.3-beta", ""]:
            with self.subTest(version=bad):
                with self.assertRaises(ValueError):
                    jpocket.bump(self.tmp, bad)
                for rel, data in before.items():
                    self.assertEqual((self.tmp / rel).read_bytes(), data, rel)

    def test_bump_leaves_files_alone_when_one_is_unreadable(self):
        (self.tmp / "plugin.json").write_text("{", encoding="utf-8")
        before = (self.tmp / ".claude-plugin/plugin.json").read_bytes()
        with self.assertRaises(ValueError):
            jpocket.bump(self.tmp, "0.2.0")
        self.assertEqual((self.tmp / ".claude-plugin/plugin.json").read_bytes(), before)


class MainNewBumpTest(TempDirTestCase):
    def test_main_new_and_bump(self):
        make_repo(self.tmp, {})
        (self.tmp / "templates").mkdir()
        shutil.copy(jpocket.REPO_ROOT / jpocket.TEMPLATE, self.tmp / jpocket.TEMPLATE)
        self.assertEqual(run_main(["new", "x-y"], root=self.tmp), 0)
        self.assertTrue((self.tmp / "skills" / "x-y" / "SKILL.md").is_file())
        self.assertEqual(run_main(["new", "x-y"], root=self.tmp), 1)
        self.assertEqual(run_main(["bump", "9.9.9"], root=self.tmp), 0)
        self.assertEqual(json.loads((self.tmp / "plugin.json").read_text(encoding="utf-8"))["version"], "9.9.9")
        self.assertEqual(run_main(["bump", "bad"], root=self.tmp), 1)


class LinkTest(TempDirTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.root = self.tmp / "repo"
        self.root.mkdir()
        make_repo(self.root, {"foo": skill_md("foo"), "bar": skill_md("bar")})
        self.t1 = self.tmp / "home" / ".claude" / "skills"
        self.t2 = self.tmp / "home" / ".agents" / "skills"

    def test_link_creates_symlinks_in_every_target(self):
        report = jpocket.link(self.root, [self.t1, self.t2])
        self.assertEqual(
            sorted(report),
            sorted([("linked", self.t1 / "bar"), ("linked", self.t1 / "foo"),
                    ("linked", self.t2 / "bar"), ("linked", self.t2 / "foo")]),
        )
        for target in (self.t1, self.t2):
            for name in ("foo", "bar"):
                dest = target / name
                self.assertTrue(dest.is_symlink(), dest)
                self.assertEqual(dest.resolve(), (self.root / "skills" / name).resolve())

    def test_link_is_idempotent(self):
        jpocket.link(self.root, [self.t1, self.t2])
        report = jpocket.link(self.root, [self.t1, self.t2])
        self.assertEqual({status for status, _ in report}, {"unchanged"})
        self.assertEqual(len(report), 4)

    def test_link_skips_real_directory(self):
        real = self.t1 / "foo"
        real.mkdir(parents=True)
        (real / "keep.txt").write_text("mine", encoding="utf-8")
        report = dict((path, status) for status, path in jpocket.link(self.root, [self.t1]))
        self.assertEqual(report[self.t1 / "foo"], "conflict")
        self.assertEqual(report[self.t1 / "bar"], "linked")
        self.assertFalse(real.is_symlink())
        self.assertEqual((real / "keep.txt").read_text(encoding="utf-8"), "mine")

    def test_link_skips_foreign_symlink(self):
        elsewhere = self.tmp / "elsewhere"
        elsewhere.mkdir()
        self.t1.mkdir(parents=True)
        os.symlink(elsewhere, self.t1 / "foo")
        report = dict((path, status) for status, path in jpocket.link(self.root, [self.t1]))
        self.assertEqual(report[self.t1 / "foo"], "conflict")
        self.assertEqual(os.readlink(self.t1 / "foo"), str(elsewhere))

    def test_unlink_removes_dangling_repo_links_only(self):
        self.t1.mkdir(parents=True)
        elsewhere = self.tmp / "elsewhere"
        elsewhere.mkdir()
        repo_link = self.t1 / "foo"
        dangling = self.t1 / "gone"
        foreign = self.t1 / "other"
        real = self.t1 / "real"
        os.symlink(self.root / "skills" / "foo", repo_link)  # unresolved path (/var vs /private/var on macOS)
        os.symlink(self.root / "skills" / "gone", dangling)
        os.symlink(elsewhere, foreign)
        real.mkdir()
        removed = jpocket.unlink(self.root, [self.t1, self.t2])  # t2 does not exist
        self.assertEqual(sorted(removed), sorted([repo_link, dangling]))
        self.assertEqual(sorted(p.name for p in self.t1.iterdir()), ["other", "real"])
        self.assertTrue(foreign.is_symlink())

    def test_unlink_removes_relative_repo_links(self):
        self.t1.mkdir(parents=True)
        rel_link = self.t1 / "foo"
        os.symlink(os.path.relpath(self.root / "skills" / "foo", self.t1), rel_link)
        self.assertEqual(jpocket.unlink(self.root, [self.t1]), [rel_link])

    def test_main_link_uses_given_targets(self):
        self.assertEqual(run_main(["link"], root=self.root, targets=[self.t1]), 0)
        self.assertTrue((self.t1 / "foo").is_symlink())
        self.assertEqual(run_main(["unlink"], root=self.root, targets=[self.t1]), 0)
        self.assertEqual(list(self.t1.iterdir()), [])
        (self.t1 / "foo").mkdir()
        self.assertEqual(run_main(["link"], root=self.root, targets=[self.t1]), 1)


if __name__ == "__main__":
    unittest.main()
