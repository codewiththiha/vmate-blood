#!/usr/bin/env python3
"""Style gates for vmate-blood: commit messages and Blood comments.

Rules enforced
--------------
COMMIT MESSAGE (`commit-msg`)
  * Every line of the message must be 50 characters or fewer.

COMMENTS in `.blood` files (`comments`)
  * `///` doc comments are the only documentation form.
  * The file's header doc block (a `///` block at the very top, before
    `namespace`) must exist and be at least 4 lines long.
  * Item-level `///` doc blocks must sit directly above a top-level item
    (namespace, fn, struct, enum, type, const, Package/Workspace) with no
    blank line in between; otherwise they are stray documentation.
  * Body comments use `//` and must be concise: at most one line in a row
    (no stacked `//` blocks) and at most 80 characters per line.
  * `/* ... */` block comments are rejected (Blood has none).

Usage
-----
  check_style.py comments [PATHS...]   # default: src/**/*.blood + package.blood
  check_style.py commit-msg FILE|-
  check_style.py install-hooks         # wires .git/hooks/{commit-msg,pre-commit}
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
COMMIT_LIMIT = 50
BODY_COMMENT_LIMIT = 80
HEADER_MIN_LINES = 4

ITEM_KEYWORDS = (
    "namespace ",
    "fn ",
    "struct ",
    "enum ",
    "type ",
    "const ",
    "Package",
    "Workspace",
    "impl ",
    "layer ",
    "service ",
    "test ",
)


def is_doc(line: str) -> bool:
    return line.lstrip().startswith("///")


def is_comment(line: str) -> bool:
    stripped = line.lstrip()
    return stripped.startswith("//") and not stripped.startswith("///")


def strip_strings(line: str) -> str:
    """`line` with double-quoted literal contents removed.

    Comment rules apply to code, not to text inside string literals, so base64
    blobs and URLs containing `//` or `/*` must not trip the checks.
    """
    out: list[str] = []
    in_string = False
    escaped = False
    for ch in line:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
                out.append(ch)
        else:
            if ch == '"':
                in_string = True
                out.append(ch)
            else:
                out.append(ch)
    return "".join(out)


def check_commit(message: str) -> list[str]:
    """Return violations for a commit message (subject + body)."""
    errors: list[str] = []
    lines = message.splitlines()
    if not lines or not lines[0].strip():
        return ["commit message subject line is empty"]
    for number, line in enumerate(lines, start=1):
        if len(line) > COMMIT_LIMIT:
            errors.append(
                f"line {number} is {len(line)} chars (limit {COMMIT_LIMIT}): {line[:40]}..."
            )
    return errors


def check_file(path: pathlib.Path) -> list[str]:
    """Return comment-rule violations for one .blood file."""
    errors: list[str] = []
    lines = path.read_text().splitlines()
    rel = path.relative_to(REPO) if path.is_relative_to(REPO) else path

    # 1. Block comments are not a Blood thing.
    for number, line in enumerate(lines, start=1):
        code = strip_strings(line)
        if "/*" in code or "*/" in code:
            errors.append(f"{rel}:{number}: block comments are not allowed")

    # 2. File header doc block: at the top, before the first code line.
    first_code = next(
        (i for i, l in enumerate(lines) if l.strip() and not is_doc(l)),
        len(lines),
    )
    header = [l for l in lines[:first_code] if is_doc(l)]
    if first_code == 0 or len(header) < HEADER_MIN_LINES:
        errors.append(
            f"{rel}:1: file header doc block needs {HEADER_MIN_LINES}+ lines of `///` at the top"
        )
    for i in range(first_code):
        if lines[i].strip() and not is_doc(lines[i]):
            errors.append(f"{rel}:{i + 1}: only `///` doc lines may precede the header item")
            break

    # 3. Doc blocks must sit directly above a top-level item.
    i = 0
    while i < len(lines):
        if not is_doc(lines[i]):
            i += 1
            continue
        start = i
        while i < len(lines) and is_doc(lines[i]):
            i += 1
        end = i  # exclusive
        if start == 0:
            continue  # file header, checked above
        if end >= len(lines):
            errors.append(f"{rel}:{start + 1}: doc block dangles at end of file")
            continue
        nxt = lines[end]
        # Attributes (`@derive(...)`, `@tag(...)`) may sit between doc and item.
        probe = end
        while probe < len(lines) and lines[probe].lstrip().startswith("@"):
            probe += 1
        if probe != end and probe < len(lines) and lines[probe].strip():
            nxt = lines[probe]
        if not nxt.strip():
            errors.append(
                f"{rel}:{end}: blank line between doc block and its item"
            )
            continue
        doc_indented = lines[start].startswith(" ")
        nxt_indented = nxt.startswith(" ")
        if doc_indented:
            # Indented docs document struct fields / enum variants.
            if not nxt_indented:
                errors.append(
                    f"{rel}:{start + 1}: indented doc block must document an indented field or variant"
                )
        elif nxt_indented or not any(k in nxt for k in ITEM_KEYWORDS):
            errors.append(
                f"{rel}:{start + 1}: doc block must document a top-level item"
            )

    # 4. Body comments: one line at a time, concise.
    prev_was_body = False
    for number, line in enumerate(lines, start=1):
        if is_comment(strip_strings(line)):
            if prev_was_body:
                errors.append(
                    f"{rel}:{number}: body comments may not stack (max 1 line)"
                )
            if len(line) > BODY_COMMENT_LIMIT:
                errors.append(
                    f"{rel}:{number}: body comment is {len(line)} chars "
                    f"(limit {BODY_COMMENT_LIMIT})"
                )
            prev_was_body = True
        else:
            prev_was_body = False
    return errors


def default_paths() -> list[pathlib.Path]:
    paths = sorted((REPO / "src").rglob("*.blood")) if (REPO / "src").exists() else []
    top = sorted(REPO.glob("*.blood"))
    return paths + top


def cmd_comments(args: list[str]) -> int:
    paths = [pathlib.Path(a) for a in args] if args else default_paths()
    errors: list[str] = []
    for p in paths:
        errors.extend(check_file(p.resolve()))
    if errors:
        print("\n".join(errors))
        print(f"comment check: {len(errors)} violation(s)")
        return 1
    print(f"comment check: ok ({len(paths)} files)")
    return 0


def cmd_commit_msg(args: list[str]) -> int:
    if not args:
        print("usage: check_style.py commit-msg FILE|-", file=sys.stderr)
        return 2
    source = args[0]
    if source == "-":
        message = sys.stdin.read()
    else:
        text = pathlib.Path(source).read_text()
        # Strip git's comment lines ("# ...") before checking.
        message = "\n".join(l for l in text.splitlines() if not l.startswith("#"))
    errors = check_commit(message)
    if errors:
        print("\n".join(errors))
        return 1
    return 0


def cmd_install_hooks(_args: list[str]) -> int:
    hooks = REPO / ".git" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    script = REPO / "scripts" / "check_style.py"
    commit_hook = hooks / "commit-msg"
    commit_hook.write_text(
        "#!/bin/sh\n"
        f'exec python3 "{script}" commit-msg "$1"\n'
    )
    pre_commit = hooks / "pre-commit"
    pre_commit.write_text(
        "#!/bin/sh\n"
        f'exec python3 "{script}" comments\n'
    )
    commit_hook.chmod(0o755)
    pre_commit.chmod(0o755)
    print(f"installed hooks in {hooks}")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    command, rest = argv[1], argv[2:]
    if command == "comments":
        return cmd_comments(rest)
    if command == "commit-msg":
        return cmd_commit_msg(rest)
    if command == "install-hooks":
        return cmd_install_hooks(rest)
    print(f"unknown command: {command}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
