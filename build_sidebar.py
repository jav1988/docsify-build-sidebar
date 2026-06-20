#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Docsify Build Sidebar (Python)

A cross-platform (Windows / Linux / macOS) reimplementation of
https://github.com/xxxxue/Docsify-Build-Sidebar

It scans a Docsify project directory and generates:
  - a `_sidebar.md` in the project root, and
  - a `_sidebar.md` inside every sub-directory (with a "back" link),
optionally mirroring each one into a `README.md`.

Two modes:
  --dry-run / -n   preview what would be generated (writes nothing)
  --build   / -b   actually generate the files

Run without arguments (or with -h / --help) to print this help.

If the `rich` library is installed the output is rendered with colours,
trees and tables; otherwise it falls back to plain text automatically.
"""

import argparse
import os
import re
import sys


# --------------------------------------------------------------------------- #
# Optional pretty output (rich)
# --------------------------------------------------------------------------- #
class Reporter:
    """Thin wrapper around `rich` that degrades gracefully to plain print()."""

    def __init__(self, use_rich=True):
        self.console = None
        if use_rich:
            try:
                from rich.console import Console
                self.console = Console()
            except ImportError:
                self.console = None
        self.rich = self.console is not None

    # -- generic helpers ------------------------------------------------- #
    def print(self, *args, **kwargs):
        if self.rich:
            self.console.print(*args, **kwargs)
        else:
            # strip rich markup like [bold]..[/bold] for the plain fallback
            text = " ".join(str(a) for a in args)
            text = re.sub(r"\[/?[a-zA-Z0-9 _#]+\]", "", text)
            print(text)

    def rule(self, title=""):
        if self.rich:
            self.console.rule(title)
        else:
            print("----- %s -----" % title if title else "-" * 29)

    def log(self, msg):
        self.print(msg)

    # -- run header ------------------------------------------------------ #
    def header(self, home_path, mode, readme, ignore_file, ignore_dir,
               ignore_dir_contain):
        mode_txt = "DRY-RUN (preview, no files written)" if mode == "dry" \
            else "BUILD (writing files)"
        if self.rich:
            from rich.panel import Panel
            from rich.table import Table
            t = Table.grid(padding=(0, 2))
            t.add_column(style="bold cyan", justify="right")
            t.add_column()
            t.add_row("HomePath", home_path)
            t.add_row("Mode", "[yellow]%s[/yellow]" % mode_txt
                      if mode == "dry" else "[green]%s[/green]" % mode_txt)
            t.add_row("README.md", "generate" if readme else "skip")
            t.add_row("IgnoreFile", ", ".join(ignore_file) or "-")
            t.add_row("IgnoreDir", ", ".join(ignore_dir) or "-")
            t.add_row("IgnoreDirNameContain",
                      ", ".join(ignore_dir_contain) or "-")
            self.console.print(
                Panel(t, title="[bold]Docsify Build Sidebar[/bold]",
                      border_style="cyan", expand=False))
        else:
            print("=== Docsify Build Sidebar ===")
            print("HomePath            : " + home_path)
            print("Mode                : " + mode_txt)
            print("README.md           : " + ("generate" if readme else "skip"))
            print("IgnoreFile          : " + (", ".join(ignore_file) or "-"))
            print("IgnoreDir           : " + (", ".join(ignore_dir) or "-"))
            print("IgnoreDirNameContain: " +
                  (", ".join(ignore_dir_contain) or "-"))
            print("-----------------------------")

    # -- sidebar structure tree ----------------------------------------- #
    def tree(self, markdown, home_path):
        if self.rich:
            from rich.tree import Tree
            root = Tree("[bold]%s[/bold]" % os.path.basename(
                os.path.normpath(home_path)) or home_path)
            stack = [(-1, root)]
            for name, _link, level in _parse_md(markdown):
                while stack and stack[-1][0] >= level:
                    stack.pop()
                node = stack[-1][1].add(name)
                stack.append((level, node))
            self.console.print(root)
        else:
            print(os.path.basename(os.path.normpath(home_path)) or home_path)
            for name, _link, level in _parse_md(markdown):
                print("  " * (level + 1) + "- " + name)

    # -- list of files that were / would be written --------------------- #
    def files(self, paths, mode):
        verb = "Would write" if mode == "dry" else "Wrote"
        if self.rich:
            from rich.table import Table
            tbl = Table(title="%s %d file group(s)" % (verb, len(paths)),
                        show_lines=False, header_style="bold magenta")
            tbl.add_column("#", justify="right", style="dim")
            tbl.add_column("Folder")
            for i, p in enumerate(paths, 1):
                tbl.add_row(str(i), p)
            self.console.print(tbl)
        else:
            print("%s %d file group(s):" % (verb, len(paths)))
            for p in paths:
                print("  " + p)

    # -- content preview (dry-run) -------------------------------------- #
    def content(self, title, markdown):
        if self.rich:
            from rich.panel import Panel
            from rich.syntax import Syntax
            self.console.print(
                Panel(Syntax(markdown or "(empty)", "markdown"),
                      title=title, border_style="green", expand=False))
        else:
            print("----- %s -----" % title)
            print(markdown or "(empty)")

    # -- warnings -------------------------------------------------------- #
    def warnings(self, warn_files):
        if not warn_files:
            return
        if self.rich:
            from rich.table import Table
            tbl = Table(title="Excluded files (not .md)",
                        header_style="bold yellow", border_style="yellow")
            tbl.add_column("Path")
            for f in warn_files:
                tbl.add_row(f)
            self.console.print(tbl)
        else:
            print("-----------------------------")
            print("Excluded files (not .md):")
            for f in warn_files:
                print("  " + f)


def _parse_md(markdown):
    """Yield (name, link, level) for each `- [name](link)` bullet."""
    pat = re.compile(r"^(\s*)- \[(.*?)\]\((.*?)\)")
    for line in markdown.splitlines():
        m = pat.match(line)
        if not m:
            continue
        level = len(m.group(1)) // 2
        yield m.group(2), m.group(3), level


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def strip_json_comments(text):
    """Remove // line comments and /* */ block comments, ignoring those that
    appear inside string literals (so the JSON parser can read the result)."""
    out = []
    i, n = 0, len(text)
    in_string = False
    while i < n:
        c = text[i]
        if in_string:
            out.append(c)
            if c == "\\" and i + 1 < n:        # keep escaped char as-is
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_string = False
            i += 1
            continue
        if c == '"':
            in_string = True
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":     # line comment
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":     # block comment
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def load_config(path):
    import json
    with open(path, "r", encoding="utf-8-sig") as f:
        raw = f.read()
    return json.loads(strip_json_comments(raw))


def space(level):
    """Indentation: 2 spaces per level (matches the original)."""
    return "  " * level


def replace_space(data):
    """Replace every whitespace char with %20 (URL-safe links)."""
    return re.sub(r"\s", "%20", data)


def norm(path):
    """Normalised, comparable absolute path (case-insensitive on Windows)."""
    return os.path.normcase(os.path.abspath(path))


# --------------------------------------------------------------------------- #
# Core
# --------------------------------------------------------------------------- #
class SidebarBuilder:
    SIDEBAR_NAME = "_sidebar.md"
    README_NAME = "README.md"

    def __init__(self, home_path, ignore_file, ignore_dir,
                 ignore_dir_contain, disable_readme, reporter, verbose=False):
        self.home_path = os.path.abspath(home_path)
        self.home_norm = norm(home_path)

        # rule: exact name match
        self.ignore_file = [self.SIDEBAR_NAME, self.README_NAME] + list(ignore_file)
        self.ignore_dir = list(ignore_dir)
        # rule: name contains
        self.ignore_dir_contain = list(ignore_dir_contain)
        self.disable_readme = disable_readme
        self.reporter = reporter
        self.verbose = verbose

        self.level = 0
        self.include_dirs = []   # every dir found during the home pass
        self.warn_files = []     # non-.md files (reported at the end)

    # -- relative-path helpers (always forward-slashed, relative to home) -- #
    def _file_rel(self, path):
        return os.path.relpath(path, self.home_path).replace(os.sep, "/")

    def _dir_rel(self, path):
        rel = os.path.relpath(path, self.home_path).replace(os.sep, "/")
        if rel and rel != "." and not rel.endswith("/"):
            rel += "/"
        return rel

    # ------------------------------------------------------------------ #
    def entry(self, root_path, is_home=False):
        sidebar = ""

        if norm(root_path) == self.home_norm:
            sidebar = ""
            self.level = 0
        else:
            name = os.path.basename(os.path.normpath(root_path))
            sidebar += "%s- [%s](%s)\n" % (
                space(self.level), name,
                replace_space(self._dir_rel(root_path)))
            self.level += 1

        # list entries: directories first, then files (each sorted by name)
        try:
            items = list(os.scandir(root_path))
        except OSError as e:
            self.reporter.print("[yellow]WARN[/yellow]: cannot read %s (%s)"
                                % (root_path, e))
            return sidebar

        dirs = sorted((e.path for e in items if e.is_dir()),
                      key=lambda p: os.path.basename(p).lower())
        files = sorted((e.path for e in items if e.is_file()),
                       key=lambda p: os.path.basename(p).lower())

        for item in dirs + files:
            if os.path.isfile(item):
                name = os.path.basename(item)
                stem, ext = os.path.splitext(name)
                if ext != ".md":
                    self.warn_files.append(item)
                    continue
                if name in self.ignore_file:
                    continue
                sidebar += "%s- [%s](%s)\n" % (
                    space(self.level), stem,
                    replace_space(self._file_rel(item)))
            else:
                name = os.path.basename(item)
                ignored = (name in self.ignore_dir or
                           any(s in name for s in self.ignore_dir_contain))
                if not ignored:
                    if is_home:
                        # record dir so we generate a sidebar inside it too
                        self.include_dirs.append(os.path.abspath(item))
                    sidebar += self.entry(item, is_home)
                    if self.verbose:
                        self.reporter.log("[dim]LOG:[%s] --- Done![/dim]" % name)
                    self.level -= 1
        return sidebar

    # -- generation (no side effects) ----------------------------------- #
    def generate(self):
        """Build every sidebar in memory and return a list of (folder, data)."""
        results = []

        home_data = self.entry(self.home_path, is_home=True)
        results.append((self.home_path, home_data))

        for item in self.include_dirs:
            self.level = 0
            data = self.entry(item, is_home=False)

            parent = os.path.dirname(os.path.normpath(item))
            if norm(parent) == self.home_norm:
                data = "- [返回首页](/)\n" + data
            else:
                pname = os.path.basename(parent)
                data = "- [返回上一级 [%s]](%s)\n" % (
                    pname, self._dir_rel(parent)) + data
            results.append((item, data))
        return results

    # -- write to disk --------------------------------------------------- #
    def write_files(self, folder, data):
        with open(os.path.join(folder, self.SIDEBAR_NAME), "w",
                  encoding="utf-8", newline="\n") as f:
            f.write(data)
        if not self.disable_readme:
            with open(os.path.join(folder, self.README_NAME), "w",
                      encoding="utf-8", newline="\n") as f:
                f.write(data)


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
class _ZhHelpFormatter(argparse.RawDescriptionHelpFormatter):
    """RawDescription formatter with a Chinese 'usage' prefix."""

    def add_usage(self, usage, actions, groups, prefix=None):
        if prefix is None:
            prefix = "用法: "
        return super().add_usage(usage, actions, groups, prefix)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="build_sidebar.py",
        add_help=False,
        formatter_class=_ZhHelpFormatter,
        description="为 Docsify 文档项目生成 _sidebar.md 侧边栏（跨平台）。",
        epilog="""\
运行模式（运行时必须选择其一）：
  -n, --dry-run   预览将要生成的侧边栏，不写入任何文件。建议先用它确认结果。
  -b, --build     真正在磁盘上生成 _sidebar.md（以及 README.md）。

示例：
  build_sidebar.py                                显示本帮助
  build_sidebar.py --dry-run                      用 ./config.json 预览
  build_sidebar.py --build                        用 ./config.json 生成
  build_sidebar.py my_config.json -n              用自定义配置文件预览
  build_sidebar.py --home ./docs -b               不用配置文件，直接生成
  build_sidebar.py --home ./docs -b --no-readme   生成但不写 README.md
  build_sidebar.py -b --no-rich                   用纯文本输出生成

不带任何参数，或使用 -h / --help，均显示本帮助信息。
""")
    parser.add_argument("-h", "--help", action="help",
                        default=argparse.SUPPRESS,
                        help="显示本帮助信息并退出")
    parser.add_argument("config", nargs="?", default="config.json",
                        help="配置文件路径（默认：./config.json）")
    parser.add_argument("--home", help="直接指定文档根目录，无需配置文件")
    parser.add_argument("--no-readme", action="store_true",
                        help="不生成 README.md 文件")
    parser.add_argument("--no-rich", action="store_true",
                        help="关闭 rich 美化，使用纯文本输出")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="每访问一个目录打印一条日志")

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("-n", "--dry-run", action="store_true",
                      help="预览模式：展示将要生成的内容，不写文件")
    mode.add_argument("-b", "--build", action="store_true",
                      help="生成模式：真正写入文件")

    parser._positionals.title = "位置参数"
    parser._optionals.title = "可选参数"
    return parser


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    parser = build_parser()

    # No arguments at all -> show help (same as -h / --help).
    if not argv:
        parser.print_help()
        return 0

    args = parser.parse_args(argv)

    # A mode is required once the user actually asks to run something.
    if not args.dry_run and not args.build:
        parser.error("请选择模式：-b/--build 真生成，或 -n/--dry-run 预览 "
                     "(不带任何参数则显示帮助)")
    mode = "dry" if args.dry_run else "build"

    reporter = Reporter(use_rich=not args.no_rich)

    # ----- resolve configuration ----- #
    cfg = {}
    if args.home:
        cfg["HomePath"] = args.home
    else:
        if not os.path.isfile(args.config):
            parser.error("config file not found: %s "
                         "(or pass --home <dir>)" % args.config)
        cfg = load_config(args.config)

    home = cfg.get("HomePath", "")
    if not home or not str(home).strip():
        parser.error("HomePath is empty in config")
    if not os.path.isdir(home):
        parser.error("HomePath is not a directory: %s" % home)

    disable_readme = args.no_readme or bool(
        cfg.get("DisableGenerateReadmeFile", False))
    ignore_file = cfg.get("IgnoreFile", [])
    ignore_dir = cfg.get("IgnoreDir", [])
    ignore_dir_contain = cfg.get("IgnoreDirNameContain", [])

    builder = SidebarBuilder(
        home_path=home,
        ignore_file=ignore_file,
        ignore_dir=ignore_dir,
        ignore_dir_contain=ignore_dir_contain,
        disable_readme=disable_readme,
        reporter=reporter,
        verbose=args.verbose,
    )

    # ----- run ----- #
    reporter.header(builder.home_path, mode, not disable_readme,
                    ignore_file, ignore_dir, ignore_dir_contain)

    results = builder.generate()
    home_data = results[0][1]

    reporter.rule("Sidebar structure")
    reporter.tree(home_data, builder.home_path)

    folders = [f for f, _ in results]
    reporter.rule("Files")
    reporter.files(folders, mode)

    if mode == "dry":
        reporter.content("root/_sidebar.md (preview)", home_data)
        reporter.warnings(builder.warn_files)
        reporter.rule("Done")
        reporter.print("[yellow]Dry-run finished — no files were written.[/yellow] "
                       "Re-run with [bold]-b/--build[/bold] to generate them.")
    else:
        for folder, data in results:
            builder.write_files(folder, data)
        reporter.warnings(builder.warn_files)
        reporter.rule("Done")
        reporter.print("[green]○ %s ->>> Done![/green]" % builder.home_path)

    return 0


if __name__ == "__main__":
    sys.exit(main())
