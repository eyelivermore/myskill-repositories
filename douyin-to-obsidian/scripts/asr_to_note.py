#!/usr/bin/env python3
"""Build an Obsidian note from a Douyin ASR result JSON.

Handles the deterministic parts of the archive workflow: filename sanitising,
duplicate check by source URL, note template, transcript formatting, char count.

Local paths are read from the skill-root ``config.json`` (see config.example.json);
CLI ``--target-dir`` overrides the configured root for a one-off run.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ILLEGAL = set('/\\:*?"<>|')
TITLE_LIMIT = 30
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
    t = raw.strip()
    # Drop the trailing hashtag block that Douyin titles carry.
    t = re.split(r"\s*#", t, maxsplit=1)[0].strip()
    t = "".join(ch for ch in t if ch not in ILLEGAL)
    t = re.sub(r"\s+", " ", t).strip(TRIM)
    if len(t) > limit:
        # 优先在标点处断开，避免把词切成半截
        cut = max((t.rfind(p, 0, limit + 1) for p in "，、；：,;"), default=-1)
        t = t[:cut] if cut >= int(limit * 0.6) else t[:limit]
    return t.rstrip(TRIM) or "未命名视频"


def fmt_ts(seconds: float) -> str:
    s = int(seconds)
    return f"[{s // 60:02d}:{s % 60:02d}]"


def load_transcript(asr_json: Path):
    data = json.loads(asr_json.read_text(encoding="utf-8"))
    subs = data.get("subtitles") or []
    if not subs:
        raise SystemExit("ASR 结果里没有 subtitles，无法生成逐字稿")
    lines = [f"{fmt_ts(s['start_time'])} {str(s['subtitle_text']).strip()}" for s in subs]
    chars = sum(len(re.sub(r"\s", "", str(s["subtitle_text"]))) for s in subs)
    return lines, chars, data.get("duration")


def sanitize_category(raw: str, limit: int = 20) -> str:
    """Normalise the optional category word into a safe folder name; '' means no folder."""
    t = raw.strip().strip("#").strip()
    t = "".join(ch for ch in t if ch not in ILLEGAL and ch not in '.:')
    t = re.sub(r"\s+", "", t).strip(TRIM)
    if t in {"无", "不分类", "不用分类", "默认", "none", "None"}:
        return ""
    return t[:limit].rstrip(TRIM)


def find_duplicate(target_dir: Path, source: str) -> Path | None:
    if not target_dir or not target_dir.is_dir():
        return None
    # 递归扫描整个知识库（含分类子文件夹），避免同一视频在不同分类里重复入库
    for md in target_dir.rglob("*.md"):
        try:
            if source and source in md.read_text(encoding="utf-8", errors="ignore"):
                return md
        except OSError:
            continue
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--asr-json", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--author", default="")
    ap.add_argument("--publish", default="")
    ap.add_argument("--duration", default="")
    ap.add_argument("--points", default="", help="临时 md，内含以 '- ' 开头的要点行")
    ap.add_argument("--target-dir", default="", help="覆盖 config.json 中的知识库根目录（一次性生效）")
    ap.add_argument("--category", default="", help="分类子文件夹名；留空则平铺在知识库根目录")
    ap.add_argument("--out", default="")
    ap.add_argument("--title-limit", type=int, default=TITLE_LIMIT)
    args = ap.parse_args()

    cfg = load_config()
    out_root = resolve_root(args.target_dir, cfg)
    if out_root is None:
        print("未配置知识库路径：请先按技能说明完成首次配置，在技能目录 config.json 的 "
              "target_dir 填入你的 Obsidian 知识库根目录，或本次用 --target-dir 临时指定。")
        return 3

    asr_json = Path(args.asr_json)
    title = sanitize_title(args.title, args.title_limit)
    lines, chars, _ = load_transcript(asr_json)

    dup = find_duplicate(out_root, args.source)
    if dup:
        print(f"已存在：{dup}")
        return 2

    points = []
    if args.points:
        raw = Path(args.points).read_text(encoding="utf-8")
        for ln in raw.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            points.append(ln if ln.startswith("- ") else "- " + ln)

    category = sanitize_category(args.category)
    out_dir = out_root / category if category else out_root
    out = Path(args.out) if args.out else out_dir / f"{args.date} {title}.md"
    if out.exists():
        print(f"已存在：{out}")
        return 2

    meta = " ｜ ".join(
        p for p in (
            f"作者：{args.author}" if args.author else "",
            f"发布：{args.publish}" if args.publish else "",
            f"时长：{args.duration}" if args.duration else "",
        ) if p
    )

    parts = [
        "---",
        f"title: {title}",
        f"source: {args.source}",
        f"date: {args.date}",
        "---",
        "",
        f"# {title}",
        "",
    ]
    if meta:
        parts += [f"> {meta}", ""]
    if points:
        parts += ["## 要点", *points, ""]
    parts += ["## 逐字稿", *lines, ""]

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"已存入：{out.resolve()} ｜ 逐字稿 {chars} 字")
    return 0


if __name__ == "__main__":
    sys.exit(main())
