#!/usr/bin/env python3
"""JPocket repo helper: validate skills and plugin manifests.

Standard library only; runs on Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_NAME = 64
MAX_DESC = 1024
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")

VERSION_FILES = (".claude-plugin/plugin.json", ".codex-plugin/plugin.json")
CLAUDE_MARKETPLACE = ".claude-plugin/marketplace.json"
CODEX_MARKETPLACE = ".agents/plugins/marketplace.json"
MARKETPLACE_FILES = (CLAUDE_MARKETPLACE, CODEX_MARKETPLACE)
MANIFEST_FILES = VERSION_FILES + MARKETPLACE_FILES
# Only top-level domains are installable. Subfolders organize the same package.
PACKAGE_INFO = {
    "dev": ("开发工作", "开发中的对话协作、工程设计、项目审核和知识维护。"),
    "daily": ("日常使用", "日常事务处理和个人信息整理。"),
    "tools": ("实用工具", "实用工具，包括 Git 工作流模板和 Windows C 盘空间分析与清理。"),
}
DEV_SHORTCUTS = ("rule", "chat", "audit", "mgr", "plan")
# Not named SKILL.md, so installers that scan the repo never mistake it for a skill.
TEMPLATE = Path("templates") / "SKILL.md.tmpl"

_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):(.*)$")
# Block scalar headers: > or |, optional chomping (+/-) and indentation digit, in either order.
_BLOCK_RE = re.compile(r"^[>|](?:[+-]?[1-9]?|[1-9][+-])$")
# Characters a plain (unquoted) YAML scalar may not start with.
_PLAIN_BAD_START = tuple(",[]{}#&*!|>%@`") + ("- ", "? ")
# An indented line that opens a nested mapping or list rather than continuing a value.
_NESTED_RE = re.compile(r"^(?:[-?](?:\s|$)|[^\s'\"#][^:]*:(?:\s|$))")
_ESCAPES = {"n": "\n", "t": "\t"}

QUOTE_HINT = 'wrap the whole value in double quotes (write inner " as \\")'


def _write_lf(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def _unquote(key: str, value: str, has_more_lines: bool) -> str:
    """Strictly decode a single- or double-quoted scalar that must fit on one line."""
    if has_more_lines:
        raise ValueError(f"the quoted value of '{key}' continues on the next line; keep it on one line")
    if value[0] == "'":
        inner = value[1:-1] if len(value) >= 2 and value.endswith("'") else None
        if inner is None or "'" in inner.replace("''", ""):
            raise ValueError(
                f"the value of '{key}' has an unbalanced ' quote; inside single quotes write ' as '', "
                f"or {QUOTE_HINT}"
            )
        return inner.replace("''", "'")
    match = re.fullmatch(r'"((?:[^"\\]|\\.)*)"', value)
    if not match:
        raise ValueError(f"the value of '{key}' has an unbalanced \" quote; {QUOTE_HINT}")
    return re.sub(r"\\(.)", lambda m: _ESCAPES.get(m.group(1), m.group(1)), match.group(1))


def _check_plain(key: str, parts: list[str]) -> None:
    """Reject plain-scalar text that strict YAML parsers refuse or silently truncate."""
    if parts and parts[0].startswith(_PLAIN_BAD_START):
        raise ValueError(f"the value of '{key}' starts with {parts[0][0]!r}; {QUOTE_HINT}")
    for part in parts:
        if ": " in part or part.endswith(":"):
            raise ValueError(f"the value of '{key}' contains ': '; {QUOTE_HINT}")
        if " #" in part or part.startswith("#"):
            raise ValueError(f"the value of '{key}' contains ' #', which YAML reads as a comment; {QUOTE_HINT}")


# --- SKILL.md frontmatter ----------------------------------------------------

def parse_frontmatter(text: str) -> dict[str, str]:
    """Return the top-level scalar `key: value` pairs of a SKILL.md frontmatter block.

    Accepts only YAML forms that strict parsers read the same way: plain scalars
    (optionally folded over indented lines), one-line quoted scalars and block
    scalars. Nested mappings and lists are skipped. Raises ValueError for a
    missing or unclosed frontmatter and for values that strict YAML parsers
    reject or silently truncate.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    if lines[0].rstrip() != "---":
        raise ValueError("missing frontmatter: the file must start with a '---' line")
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
    if end is None:
        raise ValueError("unclosed frontmatter: no closing '---' line")

    body = lines[1:end]
    result: dict[str, str] = {}
    i = 0
    while i < len(body):
        match = _KEY_RE.match(body[i])
        i += 1
        if not match:
            continue  # comment or blank line at the top level
        key, value = match.group(1), match.group(2).strip()

        more: list[str] = []  # indented lines that belong to this key
        while i < len(body) and (body[i][:1] in (" ", "\t") or not body[i].strip()):
            if body[i].strip():
                more.append(body[i].strip())
            i += 1

        if _BLOCK_RE.match(value):
            joiner = " " if value.startswith(">") else "\n"
            result[key] = joiner.join(more).strip()
        elif value[:1] in ("'", '"'):
            result[key] = _unquote(key, value, has_more_lines=bool(more))
        elif not value and more and _NESTED_RE.match(more[0]):
            continue  # nested mapping or list: not a scalar we check
        else:
            parts = ([value] if value else []) + more
            _check_plain(key, parts)
            result[key] = " ".join(parts)
    return result


def _subdirs(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.is_dir() and not p.name.startswith("."))


def skill_dirs(root: Path) -> list[Path]:
    """Find skill folders in registered domains, leaving empty categories unpublished."""
    dirs = []
    for domain in PACKAGE_INFO:
        base = root / "skills" / domain
        for path in base.rglob("SKILL.md"):
            parts = path.relative_to(base).parts
            if len(parts) > 1 and not any(p.startswith(".") for p in parts) and path.is_file():
                dirs.append(path.parent)
    return sorted(dirs, key=lambda d: d.as_posix())


def _layout_errors(root: Path, dirs: list[Path]) -> list[str]:
    errors = []
    if (root / "plugin.json").exists():
        errors.append("plugin.json would override the grouped skills in .codex-plugin/plugin.json")
    for group in _subdirs(root / "skills"):
        if group.name not in PACKAGE_INFO:
            errors.append(f"skills/{group.name}: expected a domain from {', '.join(PACKAGE_INFO)}")
    seen = {}
    folders = set(dirs)
    for d in dirs:
        label = d.relative_to(root).as_posix()
        if any(parent in folders for parent in d.parents):
            errors.append(f"{label}: skills cannot be nested inside another skill")
        if d.name in seen:
            errors.append(f"{label}: duplicate skill name, also in {seen[d.name]}")
        seen[d.name] = label
    expected = {d / "SKILL.md" for d in dirs}
    for path in (root / "skills").rglob("SKILL.md"):
        if path not in expected:
            errors.append(f"{path.relative_to(root).as_posix()}: expected skills/<domain>/.../<name>/SKILL.md")
    return errors


def check_skill(skill_dir: Path) -> list[str]:
    label = skill_dir.as_posix()
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{label}: missing SKILL.md"]
    try:
        fm = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"{label}/SKILL.md: {exc}"]

    errors: list[str] = []
    name = fm.get("name", "")
    if not name:
        errors.append(f"{label}/SKILL.md: missing name")
    else:
        if name != skill_dir.name:
            errors.append(f"{label}/SKILL.md: name '{name}' does not match folder '{skill_dir.name}'")
        if not NAME_RE.match(name) or len(name) > MAX_NAME:
            errors.append(
                f"{label}/SKILL.md: name '{name}' must be lowercase letters, digits and single "
                f"hyphens, at most {MAX_NAME} characters"
            )

    description = fm.get("description", "").strip()
    if not description:
        errors.append(f"{label}/SKILL.md: missing description")
    elif description.startswith("TODO"):
        errors.append(f"{label}/SKILL.md: description still has the template TODO text")
    elif len(description) > MAX_DESC:
        errors.append(
            f"{label}/SKILL.md: description is {len(description)} characters (max {MAX_DESC})"
        )
    return errors


# --- plugin manifests --------------------------------------------------------

def _package_entries(dirs: list[Path], rel: str) -> list[dict]:
    """Each entry lists the skills below its source, relative to that source."""
    entries = []
    for group, (label, description) in PACKAGE_INFO.items():
        paths = [f"./{d.relative_to(group).as_posix()}" for d in dirs if d.parts[0] == group]
        if not paths:
            continue
        source = f"./skills/{group}"
        entry = {
            "name": f"jpocket-{group}",
            "source": source,
            "displayName": f"JPocket {group.title()} · {label}",
            "description": description,
            "skills": paths,
        }
        if rel == CODEX_MARKETPLACE:
            entry.update(
                source={"source": "local", "path": source},
                policy={"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                category="Productivity",
            )
        entries.append(entry)
    return entries


def _load_manifests(root: Path) -> tuple[dict[str, dict], list[str]]:
    loaded: dict[str, dict] = {}
    errors: list[str] = []
    for rel in MANIFEST_FILES:
        path = root / rel
        if not path.is_file():
            errors.append(f"{rel}: missing")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            errors.append(f"{rel}: invalid JSON ({exc})")
            continue
        if not isinstance(data, dict):
            errors.append(f"{rel}: top level must be a JSON object")
            continue
        loaded[rel] = data
    return loaded, errors


def _catalog_error(rel: str, data: dict) -> str | None:
    plugins = data.get("plugins")
    if not isinstance(plugins, list) or not plugins or not isinstance(plugins[0], dict):
        return f"{rel}: 'plugins' must start with the full jpocket plugin"
    full = plugins[0]
    source = "./" if rel == CLAUDE_MARKETPLACE else {"source": "url", "url": "./"}
    if data.get("name") != "jpocket" or full.get("name") != "jpocket":
        return f"{rel}: expected jpocket marketplace with jpocket as its first plugin"
    if full.get("source") != source or "skills" in full:
        return f"{rel}: jpocket must load all skills from the repository root"
    return None


def _package_updates(root: Path, dirs: list[Path]) -> tuple[dict, dict, list[str]]:
    """Derive full and individual plugin paths together, without changing files."""
    loaded, errors = _load_manifests(root)
    errors.extend(_layout_errors(root, dirs))
    relative = [d.relative_to(root / "skills") for d in dirs]
    updates: dict[str, dict] = {}
    # The full plugin scans the containing directories. Individual skill paths
    # belong to the domain entries so the skills CLI groups them by domain.
    paths = sorted({f"./skills/{d.parent.as_posix()}" for d in relative})
    for rel in VERSION_FILES:
        if rel not in loaded:
            continue
        data = loaded[rel]
        if data.get("name") != "jpocket":
            errors.append(f"{rel}: expected plugin name 'jpocket'")
        if data.get("skills") != paths:
            updates[rel] = {**data, "skills": paths}
    for rel in MARKETPLACE_FILES:
        if rel not in loaded:
            continue
        data = loaded[rel]
        if error := _catalog_error(rel, data):
            errors.append(error)
            continue
        entries = _package_entries(relative, rel)
        if data["plugins"][1:] != entries:
            updates[rel] = {**data, "plugins": [data["plugins"][0], *entries]}
    return loaded, updates, errors


def _write_manifest(path: Path, data: dict) -> None:
    _write_lf(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def sync_packages(root: Path) -> None:
    _, updates, errors = _package_updates(root, skill_dirs(root))
    if errors:
        raise ValueError("\n".join(errors))
    for rel, data in updates.items():
        _write_manifest(root / rel, data)


def check_manifests(root: Path) -> list[str]:
    loaded, updates, errors = _package_updates(root, skill_dirs(root))
    for rel in updates:
        errors.append(f"{rel}: packages out of date (run `python3 scripts/jpocket.py sync-packages`)")

    versions = [(rel, loaded[rel].get("version")) for rel in VERSION_FILES if rel in loaded]
    bad = [(rel, v) for rel, v in versions if not isinstance(v, str) or not SEMVER_RE.match(v)]
    for rel, v in bad:
        errors.append(f"{rel}: version {v!r} must look like 1.2.3")
    if not bad and len({v for _, v in versions}) > 1:
        listed = ", ".join(f"{rel} has {v}" for rel, v in versions)
        errors.append(f"versions differ: {listed} (use `jpocket.py bump`)")
    return errors


def validate(root: Path) -> list[str]:
    dirs = skill_dirs(root)
    errors: list[str] = [] if dirs else ["no skills found in skills/"]
    for d in dirs:
        errors.extend(check_skill(d))
    errors.extend(check_manifests(root))
    return errors


# --- new / bump --------------------------------------------------------------

def new_skill(root: Path, name: str, group: str | None = None) -> Path:
    """Create a skill in the requested group, defaulting to a known name prefix."""
    if not NAME_RE.match(name) or len(name) > MAX_NAME:
        raise ValueError(
            f"invalid skill name {name!r}: use lowercase letters, digits and single hyphens, "
            f"at most {MAX_NAME} characters"
        )
    if group is None:
        group = name.partition("-")[0]
    if group in DEV_SHORTCUTS:
        group = f"dev/{group}"
    parts = group.split("/")
    if parts[0] not in PACKAGE_INFO or not all(NAME_RE.fullmatch(part) for part in parts):
        raise ValueError(f"specify --group from {', '.join(PACKAGE_INFO)}, optionally with subfolders such as dev/plan")
    parent = root / "skills"
    for part in parts:
        parent = parent / part
        if parent.is_symlink() or (parent / "SKILL.md").exists():
            raise ValueError(f"invalid group directory: {parent}")
    for existing in skill_dirs(root):
        if existing.name == name:
            raise ValueError(f"{existing.relative_to(root).as_posix()} already exists")
    skill_dir = parent / name
    if skill_dir.exists() or skill_dir.is_symlink():
        raise ValueError(f"skills/{group}/{name} already exists")
    template = (root / TEMPLATE).read_text(encoding="utf-8")
    skill_dir.mkdir(parents=True)
    path = skill_dir / "SKILL.md"
    _write_lf(path, template.replace("{{name}}", name))
    return path


def bump(root: Path, version: str) -> None:
    """Set `version` in every VERSION_FILES manifest; writes nothing unless all can be updated."""
    if not SEMVER_RE.match(version):
        raise ValueError(f"version {version!r} must look like 1.2.3")
    updated: dict[Path, dict] = {}
    for rel in VERSION_FILES:
        path = root / rel
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(f"{rel}: cannot read ({exc})") from exc
        if not isinstance(data, dict):
            raise ValueError(f"{rel}: top level must be a JSON object")
        data["version"] = version
        updated[path] = data
    for path, data in updated.items():
        _write_manifest(path, data)


# --- version bump check --------------------------------------------------------

# Changes here never reach installed users, so they need no version bump.
# Everything else does (strict by default, so new plugin parts are covered).
# A trailing "/" means the whole folder.
NO_BUMP_PATHS = (
    ".github/", "docs/", "scripts/", "templates/", "tests/",
    ".gitignore", "AGENTS.md", "CLAUDE.md", "LICENSE", "README.md",
)

def _git(root: Path, *args: str) -> str:
    """Run git in `root` and return its stdout; raise ValueError with git's message on failure."""
    try:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    except OSError as exc:
        raise ValueError(f"cannot run git ({exc})") from exc
    if proc.returncode != 0:
        raise ValueError(f"git {' '.join(args)}: {proc.stderr.strip() or 'failed'}")
    return proc.stdout


def _version_from_json(text: str) -> str | None:
    try:
        data = json.loads(text)
    except ValueError:
        return None
    version = data.get("version") if isinstance(data, dict) else None
    return version if isinstance(version, str) else None


def merge_base(root: Path, base: str) -> str:
    """The commit where HEAD's history split from `base` (a branch, tag or commit)."""
    return _git(root, "merge-base", base, "HEAD").strip()


def version_at(root: Path, ref: str) -> str | None:
    """The plugin version committed at `ref`, or None if that commit has no usable manifest."""
    path = VERSION_FILES[0]
    if not _git(root, "ls-tree", "--name-only", ref, "--", path).strip():
        return None
    return _version_from_json(_git(root, "show", f"{ref}:{path}"))


def changed_files(root: Path, since: str) -> list[str]:
    """Repo-relative paths that differ from commit `since`, sorted.

    Includes uncommitted and untracked files, so it can run before you commit;
    a rename lists both the old and the new path.
    """
    tracked = _git(root, "diff", "--name-only", "--no-renames", "-z", since).split("\0")
    untracked = _git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return sorted({p for p in tracked + untracked if p})


def bump_problem(changed: list[str], old_version: str | None, new_version: str | None) -> str | None:
    """Decide whether this set of changes needed a version bump that did not happen.

    changed:     repo-relative paths (sorted, "/"-separated) that differ from the base.
    old_version: the plugin version at the base, or None if the base had none.
    new_version: the plugin version now, or None if it is missing.
    Returns None when all is well, otherwise a one-line message telling the
    person what to do (for example, to run `python3 scripts/jpocket.py bump`).
    """
    # Strict: every path counts unless it is on the dev-only list.
    relevant = [p for p in changed if not any(p == x or (x.endswith("/") and p.startswith(x)) for x in NO_BUMP_PATHS)]
    if not relevant or old_version is None:  # nothing users see changed, or first release
        return None
    if not (new_version and SEMVER_RE.fullmatch(new_version) and SEMVER_RE.fullmatch(old_version)):
        return f"cannot compare versions {old_version!r} and {new_version!r}; both must look like 1.2.3"
    if tuple(map(int, new_version.split("."))) > tuple(map(int, old_version.split("."))):
        return None
    more = f" and {len(relevant) - 1} more" if len(relevant) > 1 else ""
    return (f"{relevant[0]}{more} changed but the version did not go up ({old_version} → {new_version}); "
            "run: python3 scripts/jpocket.py bump <higher version>")


def check_bump(root: Path, base: str) -> str | None:
    """Compare the working tree with where HEAD split from `base`, and return bump_problem's verdict."""
    since = merge_base(root, base)
    try:
        current = (root / VERSION_FILES[0]).read_text(encoding="utf-8")
    except OSError:
        current = ""
    return bump_problem(changed_files(root, since), version_at(root, since), _version_from_json(current))


# --- link / unlink -----------------------------------------------------------

DEFAULT_TARGETS = [Path.home() / ".claude" / "skills", Path.home() / ".agents" / "skills"]


def _link_destination(link_path: Path) -> Path:
    """Where a symlink points, made absolute and normalized, without requiring it to exist."""
    target = Path(os.readlink(link_path))
    if not target.is_absolute():
        target = link_path.parent / target
    return Path(os.path.normpath(target))


def _skills_bases(root: Path) -> set[Path]:
    # Both spellings: on macOS /var/... and its resolved /private/var/... name the same folder.
    return {Path(os.path.abspath(root)) / "skills", root.resolve() / "skills"}


def link(root: Path, targets: list[Path]) -> list[tuple[str, Path]]:
    """Symlink every skill folder into each target; never replace an existing entry."""
    report: list[tuple[str, Path]] = []
    for target in targets:
        target.mkdir(parents=True, exist_ok=True)
        for skill in skill_dirs(root):
            dest = target / skill.name
            source = skill.resolve()
            if dest.is_symlink():
                pointed = _link_destination(dest)
                same = pointed in (source, Path(os.path.abspath(skill)))
                report.append(("unchanged" if same else "conflict", dest))
            elif dest.exists():
                report.append(("conflict", dest))
            else:
                os.symlink(source, dest, target_is_directory=True)
                report.append(("linked", dest))
    return report


def unlink(root: Path, targets: list[Path]) -> list[Path]:
    """Remove symlinks in the targets that point into root/skills, including dangling ones."""
    bases = _skills_bases(root)
    removed: list[Path] = []
    for target in targets:
        if not target.is_dir():
            continue
        for entry in sorted(target.iterdir()):
            if entry.is_symlink() and any(_link_destination(entry).is_relative_to(b) for b in bases):
                entry.unlink()
                removed.append(entry)
    return removed


# --- command line ------------------------------------------------------------

def _cmd_validate(root: Path, use_claude: bool) -> int:
    errors = validate(root)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    if errors:
        return 1
    if use_claude and shutil.which("claude"):
        proc = subprocess.run(
            ["claude", "plugin", "validate", str(root)], capture_output=True, encoding="utf-8"
        )
        if proc.returncode != 0:
            sys.stderr.write(proc.stdout + proc.stderr)
            print("error: `claude plugin validate` failed", file=sys.stderr)
            return 1
    version = json.loads((root / VERSION_FILES[0]).read_text(encoding="utf-8"))["version"]
    print(f"ok: {len(skill_dirs(root))} skills, manifests consistent (version {version})")
    return 0


def main(argv: list[str] | None = None, root: Path = REPO_ROOT, targets: list[Path] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jpocket.py", description="Manage the JPocket skills repo.")
    sub = parser.add_subparsers(dest="command", required=True)
    p_validate = sub.add_parser("validate", help="check every skill and the plugin manifests")
    p_validate.add_argument("--no-claude", action="store_true", help="skip `claude plugin validate`")
    p_new = sub.add_parser("new", help="create skills/GROUP/NAME/SKILL.md from the template")
    p_new.add_argument("name")
    p_new.add_argument("--group", help=f"directory under skills/ ({', '.join(PACKAGE_INFO)}), e.g. dev/plan")
    sub.add_parser("sync-packages", help="refresh plugin manifests and marketplaces from skills/")
    p_bump = sub.add_parser("bump", help="set the plugin version in every manifest")
    p_bump.add_argument("version")
    p_check = sub.add_parser("check-bump", help="fail if this branch changed skills without bumping the version")
    p_check.add_argument("base", nargs="?", default="main", help="branch, tag or commit to compare with (default: main)")
    sub.add_parser("link", help="symlink every skill into ~/.claude/skills and ~/.agents/skills")
    sub.add_parser("unlink", help="remove symlinks that point into this repo's skills/")
    args = parser.parse_args(argv)
    targets = DEFAULT_TARGETS if targets is None else targets

    if args.command == "link":
        report = link(root, targets)
        for status, path in report:
            print(f"{status:<9} {path}")
        if any(status == "conflict" for status, _ in report):
            print("error: some entries already exist; remove or rename the existing entry, then re-run",
                  file=sys.stderr)
            return 1
        return 0
    if args.command == "unlink":
        removed = unlink(root, targets)
        for path in removed:
            print(f"removed   {path}")
        if not removed:
            print("nothing to remove")
        return 0

    try:
        if args.command == "validate":
            return _cmd_validate(root, use_claude=not args.no_claude)
        if args.command == "new":
            path = new_skill(root, args.name, args.group)
            print(f"created {path}")
            print("next: edit the description, then run jpocket.py sync-packages and jpocket.py validate")
            return 0
        if args.command == "sync-packages":
            sync_packages(root)
            print("ok: marketplace packages match skills/")
            return 0
        if args.command == "bump":
            bump(root, args.version)
            print(f"version set to {args.version} in {', '.join(VERSION_FILES)}")
            return 0
        if args.command == "check-bump":
            # GitHub passes 40 zeros as the "before" commit on a branch's first push.
            if re.fullmatch(r"0+", args.base):
                print("skip: no earlier commit to compare with")
                return 0
            problem = check_bump(root, args.base)
            if problem:
                print(f"error: {problem}", file=sys.stderr)
                return 1
            print(f"ok: version check passed against {args.base}")
            return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    parser.error(f"unknown command {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
