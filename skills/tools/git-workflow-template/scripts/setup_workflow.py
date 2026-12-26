"""Preview or add a Git workflow guide and its AGENTS.md entry. No Git operations."""
import argparse
import difflib
import re
import sys
from pathlib import Path
from urllib.parse import unquote


ASSETS = Path(__file__).resolve().parents[1] / "assets"


def ref_name(value):
    # Names are interpolated into unquoted shell examples.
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


def render(name, values):
    template = (ASSETS / name).read_text(encoding="utf-8")

    def replace(match):
        key = match[1]
        if key not in values:
            raise ValueError(f"{name} 含未知变量 {key}")
        return values[key]

    return re.sub(r"{{([^{}]+)}}", replace, template)


def linked(text, doc):
    # Ignore examples and comments. Match by destination, independent of link text.
    text = re.sub(r"(?ms)^ {0,3}(`{3,}|~{3,}).*?^ {0,3}\1[ \t]*\r?$|<!--.*?-->", "", text)
    text = re.sub(r"`[^`\n]*`", "", text)
    links = re.finditer(r"(?:\]\(\s*|^ {0,3}\[[^\n]+?\]:\s*)(?:<([^>]+)>|([^\s)]+))", text, re.M)
    for link in links:
        target = re.split(r"[?#]", link[1] or link[2], maxsplit=1)[0]
        if Path(unquote(target)) == doc:
            return True
    return False


def plan(root, args):
    guide = guide_path(root, args.doc)
    index = root / "AGENTS.md"
    existing = read_file(guide)
    original = read_file(index)
    doc = guide.relative_to(root)
    values = dict(dev=args.dev, main=args.main, remote=args.remote,
                  doc=doc.as_posix().replace(" ", "%20"))
    changes = []
    if existing is None:
        changes.append((guide, None, render("development-workflow.md", values)))
    elif not existing.lstrip("\ufeff").strip():
        raise ValueError(f"已有指南为空，请先核对内容 {doc}")
    else:
        print(f"保留已有指南 {doc}，分支和远端参数只用于新建指南。")

    text = (original or "").removeprefix("\ufeff")
    if not linked(text, doc):
        if original is not None and index.stat().st_nlink > 1:
            raise ValueError("AGENTS.md 有多个硬链接，请核对目标")
        newline = "\r\n" if "\r\n" in text else "\n"
        if not text.strip():
            prefix = "# 项目约定\n\n"
        elif text.endswith(newline * 2):
            prefix = ""
        else:
            prefix = "\n" if text.endswith(newline) else "\n\n"
        entry = prefix + render("agents-entry.md", values)
        changes.append((index, original, (original or "") + entry.replace("\n", newline)))
    return changes


def main():
    parser = argparse.ArgumentParser(description="预览 Git 工作流文档和 AGENTS.md 入口的增量改动。")
    parser.add_argument("project", type=Path, help="已有项目根目录")
    parser.add_argument("--dev", type=ref_name, default="dev", help="开发分支名")
    parser.add_argument("--main", type=ref_name, default="main", help="正式分支名")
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
            if read_file(path) != before:
                raise ValueError(f"文件已变化，请核对 {name}")
            with path.open("ab") as file:
                file.write(after[len(before):].encode("utf-8"))
        print(f"已写入 {name}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"无法接入工作流，{error}")
