from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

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
    """Create a grouped repo. Bare fixture names go in dev/chat/."""
    write_json(root / ".claude-plugin/plugin.json", {"name": "jpocket", "version": version})
    write_json(root / ".codex-plugin/plugin.json", {"name": "jpocket", "version": version})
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
        d = root / "skills" / (name if "/" in name else f"dev/chat/{name}")
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")
    jpocket.sync_packages(root)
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
        d = self.tmp / "skills" / "dev" / "chat" / dir_name
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")
        return d

    def assert_lf_manifests(self, paths):
        for rel in paths:
            with self.subTest(path=rel):
                data = (self.tmp / rel).read_bytes()
                self.assertNotIn(b"\r", data)
                self.assertTrue(data.endswith(b"\n"))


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
        d = self.tmp / "skills" / "dev" / "chat" / "foo"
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
        write_json(self.tmp / ".codex-plugin/plugin.json",
                   {"name": "jpocket", "version": "0.2.0", "skills": ["./skills/dev/chat"]})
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
        (self.tmp / ".codex-plugin/plugin.json").write_text("{", encoding="utf-8")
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


class PackageTest(TempDirTestCase):
    def setUp(self):
        super().setUp()
        names = ["dev/chat/chat-talk", "dev/rule/rule-first", "dev/chat/chat-ask",
                 "dev/mgr/mgr-save", "dev/audit/audit-check"]
        make_repo(self.tmp, {name: skill_md(Path(name).name) for name in names})
        self.claude = self.tmp / ".claude-plugin/marketplace.json"
        self.codex = self.tmp / ".agents/plugins/marketplace.json"

    def catalog(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def test_sync_writes_lf_manifests(self):
        folder = self.tmp / "skills/tools/example"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(skill_md("example"), encoding="utf-8")
        jpocket.sync_packages(self.tmp)
        self.assert_lf_manifests(jpocket.MANIFEST_FILES)

    def test_tools_have_a_separate_package_in_both_catalogs(self):
        for name in ("git-workflow-template", "win-c-cleaner"):
            folder = self.tmp / "skills/tools" / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(skill_md(name), encoding="utf-8")
        (self.tmp / "skills/daily").mkdir()
        jpocket.sync_packages(self.tmp)
        self.assertEqual(jpocket.validate(self.tmp), [])
        for rel in jpocket.VERSION_FILES:
            self.assertIn("./skills/tools", self.catalog(self.tmp / rel)["skills"])
        for path in (self.claude, self.codex):
            plugins = {e["name"]: e for e in self.catalog(path)["plugins"]}
            self.assertEqual(set(plugins), {"jpocket", "jpocket-dev", "jpocket-tools"})
            tools = plugins["jpocket-tools"]
            source = tools["source"]
            self.assertEqual(source if path == self.claude else source["path"], "./skills/tools")
            self.assertEqual(tools["skills"], ["./git-workflow-template", "./win-c-cleaner"])
            self.assertIn("Git", tools["description"])
            self.assertIn("Windows", tools["description"])
            self.assertNotIn("./win-c-cleaner", plugins["jpocket-dev"]["skills"])

    def test_sync_preserves_full_install_and_partitions_skills_in_both_catalogs(self):
        paths = [self.claude, self.codex]
        for path in paths:
            data = self.catalog(path)
            data["plugins"] = data["plugins"][:1]
            write_json(path, data)
        originals = [self.catalog(path) for path in paths]
        self.assertEqual(run_main(["sync-packages"], root=self.tmp), 0)
        for path, original in zip(paths, originals):
            data = self.catalog(path)
            self.assertEqual({**data, "plugins": data["plugins"][:1]}, original)
            entries = data["plugins"][1:]
            self.assertEqual([e["name"] for e in entries], ["jpocket-dev"])
            entry = entries[0]
            self.assertEqual(entry["skills"], [
                "./audit/audit-check", "./chat/chat-ask", "./chat/chat-talk",
                "./mgr/mgr-save", "./rule/rule-first",
            ])
            self.assertNotIn("version", entry)
            if path == self.claude:
                self.assertEqual(entry["source"], "./skills/dev")
            else:
                self.assertEqual(entry["source"], {"source": "local", "path": "./skills/dev"})
                self.assertEqual(entry["policy"]["installation"], "AVAILABLE")
        self.assertEqual(jpocket.validate(self.tmp), [])
        before = [path.read_bytes() for path in paths]
        self.assertEqual(run_main(["sync-packages"], root=self.tmp), 0)
        self.assertEqual([path.read_bytes() for path in paths], before)

    def test_full_plugins_load_all_groups_and_sync_repairs_missing_paths(self):
        for rel in jpocket.VERSION_FILES:
            path = self.tmp / rel
            data = self.catalog(path)
            self.assertCountEqual(data["skills"], [
                "./skills/dev/chat", "./skills/dev/rule", "./skills/dev/audit", "./skills/dev/mgr",
            ])
            data["skills"].pop()
            write_json(path, data)
            self.assertTrue(any(rel in e for e in jpocket.validate(self.tmp)))
            jpocket.sync_packages(self.tmp)
            self.assertEqual(jpocket.validate(self.tmp), [])

    def test_domains_follow_files_and_skip_empty_folders(self):
        daily = self.tmp / "skills/daily"
        daily.mkdir()
        (daily / ".gitkeep").touch()
        plan = self.tmp / "skills/dev/plan"
        plan.mkdir()
        self.assertEqual(jpocket.validate(self.tmp), [])
        for path in (self.claude, self.codex):
            self.assertNotIn("jpocket-daily", [e["name"] for e in self.catalog(path)["plugins"]])

        tool = self.tmp / "skills/tools/git-workflow-template"
        for folder in [daily / "note", daily / "writing/shorten", plan / "break-down", tool]:
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(skill_md(folder.name), encoding="utf-8")
        jpocket.sync_packages(self.tmp)
        self.assertEqual(jpocket.validate(self.tmp), [])
        for path in (self.claude, self.codex):
            entries = {e["name"]: e for e in self.catalog(path)["plugins"]}
            self.assertEqual(entries["jpocket-daily"]["skills"], ["./note", "./writing/shorten"])
            self.assertIn("./plan/break-down", entries["jpocket-dev"]["skills"])
            self.assertNotIn("./note", entries["jpocket-dev"]["skills"])
            self.assertEqual(set(entries), {"jpocket", "jpocket-dev", "jpocket-daily", "jpocket-tools"})
            self.assertEqual(entries["jpocket-tools"]["skills"], ["./git-workflow-template"])
            self.assertEqual(entries["jpocket-tools"]["description"], jpocket.PACKAGE_INFO["tools"][1])
            self.assertNotIn("./git-workflow-template", entries["jpocket-dev"]["skills"])
            for group in ("daily", "tools"):
                source = entries[f"jpocket-{group}"]["source"]
                self.assertEqual(source if path == self.claude else source["path"], f"./skills/{group}")
        for rel in jpocket.VERSION_FILES:
            paths = self.catalog(self.tmp / rel)["skills"]
            self.assertEqual(len(paths), 8)
            self.assertIn("./skills/tools", paths)
            self.assertIn("./skills/daily/writing", paths)
            self.assertIn("./skills/daily", paths)
            self.assertIn("./skills/dev/plan", paths)

    def test_portable_manifest_would_shadow_codex_group_paths(self):
        write_json(self.tmp / "plugin.json", {"name": "jpocket", "version": "0.1.0"})
        self.assertTrue(any("plugin.json" in e for e in jpocket.validate(self.tmp)))

    def test_directory_alone_assigns_membership_and_empty_group_is_removed(self):
        (self.tmp / "skills/daily").mkdir()
        (self.tmp / "skills/dev/rule/rule-first").rename(self.tmp / "skills/daily/rule-first")
        self.write_skill("no-prefix", skill_md("no-prefix"))
        errors = jpocket.validate(self.tmp)
        for rel in jpocket.MANIFEST_FILES:
            self.assertTrue(any(rel in e and "sync-packages" in e for e in errors), errors)
        self.assertEqual(run_main(["sync-packages"], root=self.tmp), 0)
        self.assertEqual(jpocket.validate(self.tmp), [])
        for path in [self.claude, self.codex]:
            entries = {e["name"]: e for e in self.catalog(path)["plugins"]}
            self.assertEqual(entries["jpocket-daily"]["skills"], ["./rule-first"])
            self.assertNotIn("./rule/rule-first", entries["jpocket-dev"]["skills"])
            self.assertIn("./chat/no-prefix", entries["jpocket-dev"]["skills"])
        for rel in jpocket.VERSION_FILES:
            self.assertNotIn("./skills/dev/rule", self.catalog(self.tmp / rel)["skills"])

    def test_reject_unclassified_or_duplicate_skills_before_sync(self):
        for rel in ("chat-talk", "other/other-task", "daily/chat-talk", "dev/rule/rule-first/extra"):
            with self.subTest(rel=rel):
                skill = self.tmp / "skills" / rel
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text(skill_md(skill.name), encoding="utf-8")
                self.assertTrue(any(rel in e for e in jpocket.validate(self.tmp)))
                self.assertEqual(run_main(["sync-packages"], root=self.tmp), 1)
                (skill / "SKILL.md").unlink()
                skill.rmdir()
                if skill.parent.name == "other":
                    skill.parent.rmdir()

    def test_validate_rejects_broken_catalogs(self):
        self.assertEqual(run_main(["sync-packages"], root=self.tmp), 0)
        for path in [self.claude, self.codex]:
            original = self.catalog(path)
            for issue, change in {
                "missing full plugin": lambda entries: entries.pop(0),
                "missing package": lambda entries: entries.pop(),
                "duplicate": lambda entries: entries.append(entries[1]),
                "filtered full plugin": lambda entries: entries[0].update(skills=["./chat-ask"]),
                "wrong root": lambda entries: entries[1].update(source="./"),
                "outside domain": lambda entries: entries[1]["skills"].append("../daily/note"),
            }.items():
                with self.subTest(path=path, issue=issue):
                    data = self.catalog(path)
                    change(data["plugins"])
                    write_json(path, data)
                    self.assertTrue(any(path.name in e for e in jpocket.validate(self.tmp)))
                    write_json(path, original)

    def test_sync_does_not_partially_update_an_invalid_catalog_pair(self):
        self.write_skill("new-skill", skill_md("new-skill"))
        before = self.claude.read_bytes()
        self.codex.write_text("{", encoding="utf-8")
        self.assertEqual(run_main(["sync-packages"], root=self.tmp), 1)
        self.assertEqual(self.claude.read_bytes(), before)


class NewSkillTest(TempDirTestCase):
    def setUp(self) -> None:
        super().setUp()
        make_repo(self.tmp, {})
        (self.tmp / "templates").mkdir()
        shutil.copy(jpocket.REPO_ROOT / jpocket.TEMPLATE, self.tmp / jpocket.TEMPLATE)

    def test_new_skill_creates_from_template(self):
        path = jpocket.new_skill(self.tmp, "my-skill", group="chat")
        self.assertEqual(path, self.tmp / "skills" / "dev" / "chat" / "my-skill" / "SKILL.md")
        text = path.read_text(encoding="utf-8")
        self.assertEqual(jpocket.parse_frontmatter(text)["name"], "my-skill")
        self.assertIn("# my-skill", text)
        self.assertNotIn("{{name}}", text)
        errors = jpocket.check_skill(path.parent)
        self.assertEqual(len(errors), 1)
        self.assertIn("TODO", errors[0])

    def test_new_skill_writes_lf_from_crlf_template(self):
        (self.tmp / jpocket.TEMPLATE).write_bytes(b"# {{name}}\r\n\r\nBody\r\n")
        path = jpocket.new_skill(self.tmp, "my-skill", group="chat")
        self.assertEqual(path.read_bytes(), b"# my-skill\n\nBody\n")

    def test_explicit_group_wins_and_prefix_remains_a_creation_shortcut(self):
        self.assertEqual(jpocket.new_skill(self.tmp, "chat-test").parent.parent.name, "chat")
        self.assertEqual(jpocket.new_skill(self.tmp, "chat-test2", group="audit").parent.parent.name, "audit")
        with self.assertRaisesRegex(ValueError, "already exists"):
            jpocket.new_skill(self.tmp, "chat-test", group="mgr")
        for group in (None, "unknown", "../escape"):
            with self.assertRaisesRegex(ValueError, "group"):
                jpocket.new_skill(self.tmp, "plain", group=group)

    def test_new_accepts_domain_or_nested_group_without_escaping(self):
        for group in ("daily", "daily/writing", "dev/plan", "tools", "tools/windows"):
            name = group.split("/")[-1] + "-example"
            self.assertEqual(run_main(["new", name, "--group", group], root=self.tmp), 0)
            self.assertTrue((self.tmp / "skills" / group / name / "SKILL.md").is_file())
        for bad in ("dev/../outside", "daily//other", "dev/./group", "dev/.secret", "dev/plan/../../..",
                    "dev\\..\\escape", "daily/daily-example", "work/team"):
            with self.subTest(group=bad), self.assertRaises(ValueError):
                jpocket.new_skill(self.tmp, "example", group=bad)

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
            jpocket.new_skill(self.tmp, "foo", group="chat")
        self.assertEqual((existing / "SKILL.md").read_text(encoding="utf-8"), "original\n")


class BumpTest(TempDirTestCase):
    def setUp(self) -> None:
        super().setUp()
        make_repo(self.tmp, {"foo": skill_md("foo")})
        write_json(
            self.tmp / ".codex-plugin/plugin.json",
            {"name": "jpocket", "version": "0.1.0", "skills": ["./skills/dev/chat"], "description": "中文"},
        )
        self.marketplaces = {
            rel: (self.tmp / rel).read_bytes() for rel in jpocket.MANIFEST_FILES if rel not in jpocket.VERSION_FILES
        }

    def test_bump_writes_lf_manifests(self):
        jpocket.bump(self.tmp, "0.2.0")
        self.assert_lf_manifests(jpocket.VERSION_FILES)

    def test_bump_updates_both_versions(self):
        jpocket.bump(self.tmp, "0.2.0")
        for rel in jpocket.VERSION_FILES:
            expected = {"name": "jpocket", "version": "0.2.0", "skills": ["./skills/dev/chat"]}
            if rel == ".codex-plugin/plugin.json":
                expected["description"] = "中文"
            self.assertEqual(json.loads((self.tmp / rel).read_text(encoding="utf-8")), expected)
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
        (self.tmp / ".codex-plugin/plugin.json").write_text("{", encoding="utf-8")
        before = (self.tmp / ".claude-plugin/plugin.json").read_bytes()
        with self.assertRaises(ValueError):
            jpocket.bump(self.tmp, "0.2.0")
        self.assertEqual((self.tmp / ".claude-plugin/plugin.json").read_bytes(), before)


class MainNewBumpTest(TempDirTestCase):
    def test_main_new_and_bump(self):
        make_repo(self.tmp, {})
        (self.tmp / "templates").mkdir()
        shutil.copy(jpocket.REPO_ROOT / jpocket.TEMPLATE, self.tmp / jpocket.TEMPLATE)
        self.assertEqual(run_main(["new", "x-y", "--group", "mgr"], root=self.tmp), 0)
        self.assertTrue((self.tmp / "skills" / "dev" / "mgr" / "x-y" / "SKILL.md").is_file())
        self.assertEqual(run_main(["new", "x-y", "--group", "mgr"], root=self.tmp), 1)
        self.assertEqual(run_main(["bump", "9.9.9"], root=self.tmp), 0)
        manifest = json.loads((self.tmp / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "9.9.9")
        self.assertEqual(run_main(["bump", "bad"], root=self.tmp), 1)


class LinkTest(TempDirTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.root = self.tmp / "repo"
        self.root.mkdir()
        make_repo(self.root, {"dev/chat/foo": skill_md("foo"), "dev/rule/bar": skill_md("bar")})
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
            for group, name in (("chat", "foo"), ("rule", "bar")):
                dest = target / name
                self.assertTrue(dest.is_symlink(), dest)
                self.assertEqual(dest.resolve(), (self.root / "skills" / "dev" / group / name).resolve())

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
        os.symlink(os.path.relpath(self.root / "skills" / "dev" / "chat" / "foo", self.t1), rel_link)
        self.assertEqual(jpocket.unlink(self.root, [self.t1]), [rel_link])

    def test_main_link_uses_given_targets(self):
        self.assertEqual(run_main(["link"], root=self.root, targets=[self.t1]), 0)
        self.assertTrue((self.t1 / "foo").is_symlink())
        self.assertEqual(run_main(["unlink"], root=self.root, targets=[self.t1]), 0)
        self.assertEqual(list(self.t1.iterdir()), [])
        (self.t1 / "foo").mkdir()
        self.assertEqual(run_main(["link"], root=self.root, targets=[self.t1]), 1)


# Git runs isolated from the developer's own config (signing, hooks, identity).
GIT_ENV = dict(
    os.environ,
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM="1",
    GIT_AUTHOR_NAME="t",
    GIT_AUTHOR_EMAIL="t@example.invalid",
    GIT_COMMITTER_NAME="t",
    GIT_COMMITTER_EMAIL="t@example.invalid",
)


def git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True, env=GIT_ENV
    )
    return proc.stdout.strip()


class GitRepoTestCase(TempDirTestCase):
    """A git repo on `main` with one commit: manifests at 0.1.0 and skill `a`."""

    def setUp(self) -> None:
        super().setUp()
        self.root = make_repo(self.tmp, {"a": skill_md("a")})
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")

    def commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", message)


class GitHelpersTest(GitRepoTestCase):
    def test_version_at_reads_the_committed_manifest(self):
        jpocket.bump(self.root, "0.2.0")  # working tree only
        self.assertEqual(jpocket.version_at(self.root, "HEAD"), "0.1.0")

    def test_version_at_is_none_when_manifest_is_missing_at_ref(self):
        (self.root / ".claude-plugin/plugin.json").unlink()
        self.commit_all("drop manifest")
        self.assertIsNone(jpocket.version_at(self.root, "HEAD"))
        self.assertEqual(jpocket.version_at(self.root, "HEAD~1"), "0.1.0")

    def test_changed_files_since_merge_base(self):
        git(self.root, "checkout", "-q", "-b", "feature")
        (self.root / "skills/dev/chat/a/SKILL.md").write_text(skill_md("a", "Changed. Use when testing."), encoding="utf-8")
        self.commit_all("change a")
        git(self.root, "checkout", "-q", "main")
        (self.root / "README.md").write_text("main moved on\n", encoding="utf-8")
        self.commit_all("main only")
        git(self.root, "checkout", "-q", "feature")
        jpocket.bump(self.root, "0.2.0")  # uncommitted
        self.write_skill("b", skill_md("b"))  # untracked
        base = jpocket.merge_base(self.root, "main")
        self.assertEqual(
            jpocket.changed_files(self.root, base),
            [".claude-plugin/plugin.json", ".codex-plugin/plugin.json", "skills/dev/chat/a/SKILL.md", "skills/dev/chat/b/SKILL.md"],
        )

    def test_changed_files_lists_both_sides_of_a_rename(self):
        base = git(self.root, "rev-parse", "HEAD")
        git(self.root, "mv", "skills/dev/chat/a", "skills/dev/chat/c")
        self.commit_all("rename")
        self.assertEqual(jpocket.changed_files(self.root, base), ["skills/dev/chat/a/SKILL.md", "skills/dev/chat/c/SKILL.md"])

    def test_merge_base_rejects_unknown_ref(self):
        with self.assertRaises(ValueError):
            jpocket.merge_base(self.root, "no-such-branch")


class CheckBumpTest(GitRepoTestCase):
    """The plumbing around bump_problem; the rule itself is replaced by a mock here."""

    def setUp(self) -> None:
        super().setUp()
        git(self.root, "checkout", "-q", "-b", "feature")
        (self.root / "skills/dev/chat/a/SKILL.md").write_text(skill_md("a", "Changed. Use when testing."), encoding="utf-8")
        jpocket.bump(self.root, "0.2.0")
        self.commit_all("change a and bump")

    def test_check_bump_feeds_changes_and_versions_to_the_rule(self):
        with mock.patch.object(jpocket, "bump_problem", return_value=None) as rule:
            self.assertIsNone(jpocket.check_bump(self.root, "main"))
        rule.assert_called_once_with(
            [".claude-plugin/plugin.json", ".codex-plugin/plugin.json", "skills/dev/chat/a/SKILL.md"], "0.1.0", "0.2.0"
        )

    def test_main_check_bump_fails_with_the_rule_message(self):
        err = io.StringIO()
        with mock.patch.object(jpocket, "bump_problem", return_value="forgot to bump"):
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                code = jpocket.main(["check-bump", "main"], root=self.root)
        self.assertEqual(code, 1)
        self.assertIn("forgot to bump", err.getvalue())

    def test_main_check_bump_passes_when_rule_is_happy(self):
        with mock.patch.object(jpocket, "bump_problem", return_value=None):
            self.assertEqual(run_main(["check-bump", "main"], root=self.root), 0)

    def test_main_check_bump_skips_all_zero_base(self):
        # GitHub sends 40 zeros as github.event.before on a branch's first push.
        with mock.patch.object(jpocket, "bump_problem") as rule:
            self.assertEqual(run_main(["check-bump", "0" * 40], root=self.root), 0)
        rule.assert_not_called()

    def test_main_check_bump_end_to_end(self):
        self.assertEqual(run_main(["check-bump", "main"], root=self.root), 0)  # 0.1.0 → 0.2.0
        (self.root / "skills/dev/chat/a/SKILL.md").write_text(skill_md("a", "Again. Use when testing."), encoding="utf-8")
        self.assertEqual(run_main(["check-bump", "HEAD"], root=self.root), 1)  # still 0.2.0

    def test_main_check_bump_fails_on_unknown_base(self):
        self.assertEqual(run_main(["check-bump", "no-such-branch"], root=self.root), 1)


class BumpProblemTest(unittest.TestCase):
    """The rule you write in scripts/jpocket.py. Two cases everyone agrees on;
    add one test per decision you make (see the TODO in bump_problem)."""

    def test_skill_change_without_bump_is_a_problem(self):
        self.assertIsInstance(jpocket.bump_problem(["skills/dev/chat/a/SKILL.md"], "0.1.0", "0.1.0"), str)

    def test_unrelated_change_needs_no_bump(self):
        self.assertIsNone(jpocket.bump_problem(["README.md"], "0.1.0", "0.1.0"))

    # Decision 1: strict. Anything outside the dev-only list needs a bump.
    def test_unlisted_paths_need_a_bump_by_default(self):
        for path in ["hooks/hooks.json", ".claude-plugin/plugin.json", ".agents/plugins/marketplace.json"]:
            with self.subTest(path=path):
                self.assertIsInstance(jpocket.bump_problem([path], "0.1.0", "0.1.0"), str)

    def test_dev_only_paths_need_no_bump(self):
        dev_only = [
            ".github/workflows/validate-skills-and-version.yml", ".gitignore", "AGENTS.md", "CLAUDE.md", "LICENSE",
            "docs/superpowers/plans/p.md", "scripts/jpocket.py", "templates/SKILL.md.tmpl",
            "tests/test_jpocket.py",
        ]
        self.assertIsNone(jpocket.bump_problem(dev_only, "0.1.0", "0.1.0"))

    def test_dev_only_folders_match_whole_names_only(self):
        self.assertIsInstance(jpocket.bump_problem(["testsuite/x.md"], "0.1.0", "0.1.0"), str)

    # Decision 2: the version must go up, compared as numbers.
    def test_version_must_go_up(self):
        self.assertIsNone(jpocket.bump_problem(["skills/dev/chat/a/SKILL.md"], "0.1.0", "0.1.1"))
        self.assertIsInstance(jpocket.bump_problem(["skills/dev/chat/a/SKILL.md"], "0.2.0", "0.1.9"), str)

    def test_versions_compare_as_numbers(self):
        self.assertIsNone(jpocket.bump_problem(["skills/dev/chat/a/SKILL.md"], "0.9.0", "0.10.0"))

    def test_unparseable_new_version_is_a_problem(self):
        self.assertIsInstance(jpocket.bump_problem(["skills/dev/chat/a/SKILL.md"], "0.1.0", "abc"), str)

    # Decision 3: a base without a version is the first release; nothing to compare with.
    def test_first_release_has_nothing_to_compare(self):
        self.assertIsNone(jpocket.bump_problem(["skills/dev/chat/a/SKILL.md"], None, "0.1.0"))


if __name__ == "__main__":
    unittest.main()
