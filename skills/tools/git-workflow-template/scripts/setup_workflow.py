"""Preview or add a Git workflow guide and its AGENTS.md entry. No Git operations."""
import argparse
import difflib
import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote


ASSETS = Path(__file__).resolve().parents[1] / "assets"
WORKFLOWS = {"simple": "simple-workflow.md", "pr": "development-workflow.md"}
PROJECT_DOCS = {
    "CONTRIBUTING.md": "贡献指南",
    "TESTING.md": "验收步骤",
    "CHANGELOG.md": "更新记录",
    ".github/pull_request_template.md": "PR 模板",
}


def ref_name(value):
    # Branch and remote names appear in Markdown code spans.
    for part in value.split("/"):
        if (not re.fullmatch(r"\w[\w.-]*", part) or ".." in part
                or part.endswith((".", ".lock")) or part == "HEAD"):
            raise argparse.ArgumentTypeError(f"请使用常规分支名或远端名，收到 {value!r}")
    return value


def guide_path(root, value):
    path = Path(value.replace("\\", "/"))
    if (path.anchor or path.suffix.lower() != ".md"
            or path.parts[0].lower() == "agents.md"
            or any(not re.fullmatch(r"[\w.-][\w .-]*", p) or p.endswith((" ", "."))
                   or p.lower() == ".git" for p in path.parts)):
        raise ValueError("--doc 应为项目内的相对 Markdown 路径，不能与 AGENTS.md 冲突")
    return root / path


def read_file(path):
    if path.is_symlink() or path.resolve() != path:
        raise ValueError(f"请直接指定项目内的文件，路径含链接或重定向 {path}")
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"目标不是普通文件 {path}")
    return path.read_bytes().decode("utf-8")


def project_links(root, guide):
    """Link from the guide to existing project files, including for a nested --doc."""
    links = []
    for name, label in PROJECT_DOCS.items():
        path = root / name
        if path != guide and path.is_file() and path.resolve() == path:
            relative = Path(os.path.relpath(path, guide.parent)).as_posix()
            links.append(f"[{label}]({relative})")
    return links


def render(name, values):
    template = (ASSETS / name).read_text(encoding="utf-8")

    def replace(match):
        key = match[1]
        if key not in values:
            raise ValueError(f"{name} 含未知变量 {key}")
        return values[key]

    return re.sub(r"{{([^{}]+)}}", replace, template)


def update_entry(text, values):
    newline = "\r\n" if "\r\n" in text else "\n"
    entry = render("agents-entry.md", values).replace("\n", newline)
    title = entry.splitlines()[0]
    # Mask examples and comments without changing offsets into the original text.
    visible = re.sub(r"(?ms)^ {0,3}(`{3,}|~{3,}).*?^ {0,3}\1[ \t]*\r?$|<!--.*?-->",
                     lambda m: re.sub(r"[^\r\n]", " ", m[0]), text)
    headings = list(re.finditer(r"(?m)^ {0,3}#{1,2}[ \t]+[^\r\n]*", visible))
    sections = [i for i, h in enumerate(headings) if h[0].strip().casefold() == title.casefold()]
    if len(sections) > 1:
        raise ValueError(f"AGENTS.md 含多个 {title} 小节，请先核对")
    if sections:
        i = sections[0]
        heading = headings[i]
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        body = text[heading.end():end].strip()
        if body:
            link = re.fullmatch(r"\[[^\n\]]+\]\(([^)\n]+)\)", body)
            if link and Path(unquote(link[1].strip("<>"))) == Path(unquote(values["doc"])):
                return text
            raise ValueError(f"AGENTS.md 的 {title} 小节已有其他内容，请核对后保留一个索引链接")
        return text[:heading.start()] + entry + (newline + text[end:] if end < len(text) else "")

    # Only replace a complete, unedited paragraph from the previous template.
    old = (f"**[开发流程与分支规范]({values['doc']})**　开始或继续任务前，"
           "查看 `git status -sb`，保留已有改动。按指南确认任务类型、工作分支、合并目标和验证步骤。")
    match = re.search(r"^" + re.escape(old) + r"(?=\r?$)", visible, re.M)
    if match:
        end = next((h.start() for h in headings if h.start() > match.end()), len(text))
        if not text[match.end():end].strip():
            return text[:match.start()] + entry.rstrip("\r\n") + text[match.end():]
        # Keep subsequent project notes in their original section.
        text = text[:match.start()] + text[match.end():].lstrip("\r\n")

    separator = ""
    if text.strip() and not text.endswith(newline * 2):
        separator = newline if text.endswith(newline) else newline * 2
    return text + separator + entry


def plan(root, args):
    guide = guide_path(root, args.doc)
    index = root / "AGENTS.md"
    existing = read_file(guide)
    original = read_file(index)
    doc = guide.relative_to(root)
    values = dict(dev=args.dev, main=args.main, doc=doc.as_posix().replace(" ", "%20"))
    changes = []
    if existing is None:
        content = render(WORKFLOWS[args.workflow], values)
        references = project_links(root, guide)
        if args.remote != "origin":
            references.insert(0, f"上游 `{args.remote}`")
        if references:
            intro, heading, sections = content.partition("\n## ")
            content = intro + "\n" + " · ".join(references) + "\n" + heading + sections
        changes.append((guide, None, content))
    elif not existing.lstrip("\ufeff").strip():
        raise ValueError(f"已有指南为空，请先核对内容 {doc}")
    else:
        print(f"保留已有指南 {doc}，流程、分支和远端参数只用于新建指南。")

    text = (original or "").removeprefix("\ufeff")
    updated = update_entry(text, values)
    if updated != text:
        if original is not None and index.stat().st_nlink > 1:
            raise ValueError("AGENTS.md 有多个硬链接，请核对目标")
        bom = "\ufeff" if (original or "").startswith("\ufeff") else ""
        changes.append((index, original, bom + updated))
    return changes


def main():
    parser = argparse.ArgumentParser(description="预览 Git 工作流文档和 AGENTS.md 入口的增量改动。")
    parser.add_argument("project", type=Path, help="已有项目根目录")
    parser.add_argument("--workflow", choices=WORKFLOWS, default="simple",
                        help="新指南使用双分支骨架（默认 simple）或 PR 发布流程（pr）")
    parser.add_argument("--dev", type=ref_name, default="dev", help="开发分支名")
    parser.add_argument("--main", type=ref_name, default="main", help="稳定分支名")
    parser.add_argument("--remote", type=ref_name, default="origin", help="上游远端名")
    parser.add_argument("--doc", default="docs/development-workflow.md", help="指南的项目相对路径")
    parser.add_argument("--apply", action="store_true", help="写入缺失内容，保留已有指南")
    args = parser.parse_args()
    root = args.project.expanduser().resolve()
    if not root.is_dir() or args.dev == args.main:
        parser.error("请提供已有项目根目录和两个不同的长期分支名")

    changes = plan(root, args)
    if not changes:
        print("已有指南和入口，无需写入。")
    for path, before, after in changes:
        name = path.relative_to(root).as_posix()
        if not args.apply:
            diff = difflib.unified_diff((before or "").splitlines(), after.splitlines(),
                                        f"a/{name}", f"b/{name}", lineterm="")
            print("\n".join(diff))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if before is None:
            with path.open("xb") as file:
                file.write(after.encode("utf-8"))
        else:
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                replacement = Path(tmp) / path.name
                replacement.write_bytes(after.encode("utf-8"))
                if read_file(path) != before:
                    raise ValueError(f"文件已变化，请核对 {name}")
                replacement.chmod(path.stat().st_mode)
                replacement.replace(path)
        print(f"已写入 {name}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"无法接入工作流，{error}")
