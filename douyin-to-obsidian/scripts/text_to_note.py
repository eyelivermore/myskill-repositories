#!/usr/bin/env python3
"""Save plain text (not a video) into an Obsidian note, verbatim.

Used by the douyin-to-obsidian skill's text branch: no download, no transcription,
no rewriting. Only filename sanitising, duplicate check, and the note template.

Local paths are read from the skill-root ``config.json`` (see config.example.json);
CLI ``--target-dir`` overrides the configured root for a one-off run.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ILLEGAL = set('/\\:*?"<>|')
TITLE_LIMIT = 20
TRIM = " .。，,、：:;；"
CONFIG_NAME = "config.json"


def load_config() -> dict:
    """Read skill-root config.json; missing/invalid config yields an empty dict."""
    cfg_path = Path(__file__).resolve().parent.parent / CONFIG_NAME
    cfg: dict = {}
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            cfg = {}
    return cfg


def resolve_root(args_target_dir: str, cfg: dict) -> Path | None:
    """Resolve the Obsidian vault root: CLI flag wins, then config; None if unset."""
    raw = (args_target_dir or cfg.get("target_dir", "") or "").strip()
    return Path(raw) if raw else None


def sanitize_title(raw: str, limit: int = TITLE_LIMIT) -> str:
    t = re.sub(r"\s+", " ", raw.strip())
    t = "".join(ch for ch in t if ch not in ILLEGAL)
    t = re.split(r"[。！？!?\n]", t)[0].strip(TRIM)
    if len(t) > limit:
        t = t[:limit].rstrip(TRIM) + "…"
    return t or "未命名文本"


def sanitize_category(raw: str, limit: int = 20) -> str:
    """Normalise the optional category word into a safe folder name; '' means no folder."""
    t = raw.strip().strip("#").strip()
    t = "".join(ch for ch in t if ch not in ILLEGAL and ch not in '.:')
    t = re.sub(r"\s+", "", t).strip(TRIM)
    if t in {"无", "不分类", "不用分类", "默认", "none", "None"}:
        return ""
    return t[:limit].rstrip(TRIM)


def find_duplicate(target_dir: Path, probe: str) -> Path | None:
    if not target_dir.is_dir():
        return None
    # 递归扫描整个知识库（含分类子文件夹）
    for md in target_dir.rglob("*.md"):
        try:
            content = re.sub(r"\s", "", md.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
        if probe and probe in content:
            return md
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-file", default="-", help="utf-8 文本文件路径，'-' 表示从 stdin 读取")
    ap.add_argument("--title", default="", help="标题；留空则取正文首句")
    ap.add_argument("--date", required=True)
    ap.add_argument("--target-dir", default="", help="覆盖 config.json 中的知识库根目录（一次性生效）")
    ap.add_argument("--category", default="", help="分类子文件夹名；留空则平铺在知识库根目录")
    ap.add_argument("--source", default="手动粘贴")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_config()
    out_root = resolve_root(args.target_dir, cfg)
    if out_root is None:
        print("未配置知识库路径：请先按技能说明完成首次配置，在技能目录 config.json 的 "
              "target_dir 填入你的 Obsidian 知识库根目录，或本次用 --target-dir 临时指定。")
        return 3

    raw = sys.stdin.read() if args.text_file == "-" else Path(args.text_file).read_text(encoding="utf-8")
    body = raw.strip()
    if not body:
        print("正文为空，未写文件")
        return 1

    first_line = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
    title = sanitize_title(args.title.strip() or first_line)

    probe = re.sub(r"\s", "", body)[:60]
    dup = find_duplicate(out_root, probe)
    if dup:
        print(f"已存在：{dup}")
        return 2

    category = sanitize_category(args.category)
    out_dir = out_root / category if category else out_root
    out = Path(args.out) if args.out else out_dir / f"{args.date} {title}.md"
    if out.exists():
        print(f"已存在：{out}")
        return 2

    parts = [
        "---",
        f"title: {title}",
        f"source: {args.source}",
        f"date: {args.date}",
        "---",
        "",
        f"# {title}",
        "",
        body,
        "",
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    chars = len(re.sub(r"\s", "", body))
    print(f"已存入：{out.resolve()} ｜ 正文 {chars} 字")
    return 0


if __name__ == "__main__":
    sys.exit(main())
