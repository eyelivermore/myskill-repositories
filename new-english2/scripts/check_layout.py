#!/usr/bin/env python3
"""校验 new-english2 生成的单页学习单 HTML 是否满足硬性规范。

用法: python check_layout.py <file.html>

静态结构检查（不需要浏览器）：@page 设置、单页容器、无图片/外部资源、
分类配色（蓝=语法/时态/语态、橙=词汇/短语/搭配、紫=从句/句型、绿=篇章结构 + 16 时态细分）、
徽章与解析条目一一对应、课文区无中文、左右栏布局（右栏 ≤40%）、底部三卡齐全。
"""
import re
import sys
from pathlib import Path

OK, BAD = "[OK]  ", "[FAIL]"
BASE = ["o", "g", "b", "p"]
TENSE = [f"t{i}" for i in range(1, 17)]
ALL = BASE + TENSE


def main() -> int:
    if len(sys.argv) != 2:
        print("用法: python check_layout.py <file.html>")
        return 2

    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"{BAD} 文件不存在: {path}")
        return 2

    html = path.read_text(encoding="utf-8")
    errors = []

    def need(cond, msg):
        print((OK if cond else BAD), msg)
        if not cond:
            errors.append(msg)

    # 1. 页面设置
    need(re.search(r"@page\s*\{[^}]*size\s*:\s*A4\s+landscape", html, re.I) is not None,
         "@page 声明 size: A4 landscape")
    need(re.search(r"@page\s*\{[^}]*margin\s*:\s*12mm", html, re.I) is not None,
         "@page 页边距 12mm")
    need("print-color-adjust" in html, "print-color-adjust: exact（保证彩色底打印出来）")
    need(re.search(r"273mm", html) is not None and re.search(r"186mm", html) is not None,
         "单页容器尺寸 273mm x 186mm")

    # 2. 禁止项
    need(re.search(r"<img\b", html, re.I) is None, "无 <img> 插图")
    need(re.search(r"url\(", html, re.I) is None, "无 url() 背景图/外链资源")
    need(re.search(r"<script\b", html, re.I) is None, "无 <script>")
    need(re.search(r"<link\b", html, re.I) is None, "无外部 <link> 样式")

    # 3. 课文荧光标记：分类 / 时态类
    hl_classes = re.findall(r'class="hl hl-([a-z0-9]+)"', html)
    hl_used = sorted(set(hl_classes))
    need(len(hl_classes) >= 8, f"课文荧光标记 {len(hl_classes)} 处（应 ≥8）")
    bad_hl = [c for c in hl_used if c not in ALL]
    need(not bad_hl, f"荧光类均为合法分类/时态（非法: {bad_hl or '无'}）")
    for c in hl_used:
        need(re.search(rf"\.hl-{c}\s*\{{[^}}]*background", html) is not None,
             f"高亮 .hl-{c} 已定义底色")

    # 4. 解析条目 + 课文徽章：数量、编号、颜色逐条对应
    notes = re.findall(r'<li class="note (n-[a-z0-9]+)">(.*?)</li>', html, re.S)
    need(8 <= len(notes) <= 15, f"解析条目数量 {len(notes)} 条（应在 8-15）")
    no_example = [i + 1 for i, (_, b) in enumerate(notes) if 'class="note-eg"' not in b]
    need(not no_example, f"每条解析都带例句（缺失: {no_example or '无'}）")
    no_mean = [i + 1 for i, (_, b) in enumerate(notes) if 'class="note-mean"' not in b]
    need(not no_mean, f"每条解析都带中文解释（缺失: {no_mean or '无'}）")

    para_match = re.search(r'<article class="passage"[^>]*>(.*?)</article>', html, re.S)
    passage = para_match.group(1) if para_match else ""
    badges = re.findall(r'<sup class="mk mk-([a-z0-9]+)">(\d+)</sup>', passage)
    need(len(badges) == len(notes),
         f"课文编号徽章 {len(badges)} 个，与解析条目 {len(notes)} 条一一对应")

    mismatches = []
    for i, ((n_cls, body), (b_cls, b_num)) in enumerate(zip(notes, badges), start=1):
        if n_cls != f"n-{b_cls}":
            mismatches.append(f"第{i}条 条目{n_cls} ≠ 徽章mk-{b_cls}")
        if int(b_num) != i:
            mismatches.append(f"第{i}条 徽章编号应为{i}，实为{b_num}")
    need(not mismatches, f"徽章编号与颜色和解析逐条对应（问题: {mismatches or '无'}）")

    # 徽章必须是实心圆底；徽章类必须在课文高亮类中出现
    badge_classes = sorted({c for c, _ in badges})
    for c in badge_classes:
        need(re.search(rf"\.mk-{c}\s*\{{[^}}]*background", html) is not None,
             f"徽章 .mk-{c} 为同色实心圆底")
        need(c in hl_used, f"徽章 mk-{c} 对应高亮 hl-{c} 已出现")

    # 5. 课文区不得有中文
    if not para_match:
        need(False, '存在 class="passage" 的课文区')
    else:
        body = re.sub(r"<[^>]+>", " ", passage)
        cjk = re.findall(r"[\u4e00-\u9fff]", body)
        need(not cjk, f"课文区纯英文（检出中文 {len(cjk)} 处）")

    # 6. 左右栏布局：左栏含课文+三卡，右栏解析 ≤40%
    need('class="left"' in html, "存在左栏 .left（课文 + 三卡）")
    need('class="cards"' in html, "三卡位于左栏下部")
    notes_rule = re.search(r"\.notes\s*\{([^}]*)\}", html)
    need(notes_rule is not None and "max-width:40%" in notes_rule.group(1),
         "右栏重点解析 max-width:40%（不超过 40%）")

    # 7. 结构完整性
    need("First listen and then answer the question" in html, "听力导入句完整")
    need("重点解析" in html, "右侧【重点解析】区")
    for kw in ["核心语法", "重点短语", "课文结构"]:
        need(kw in html, f"底部三卡之「{kw}」")

    # 7.1 三卡条目数量与结构写法
    def card_items(cls):
        m = re.search(rf'<section class="card {cls}">(.*?)</section>', html, re.S)
        return re.findall(r"<li>(.*?)</li>", m.group(1), re.S) if m else []

    b_items = card_items("card-purple")
    o_items = card_items("card-orange")
    g_items = card_items("card-green")
    need(4 <= len(b_items) <= 6, f"核心语法 {len(b_items)} 条（应 4-6）")
    need(5 <= len(o_items) <= 8, f"重点短语 {len(o_items)} 条（应 5-8）")
    need(len(g_items) >= 2, f"课文结构 {len(g_items)} 层（应 ≥2）")
    need(any("→" in x for x in g_items), "课文结构用中文 + 箭头（→）串联，不用行数编号")

    # 8. 体量预警（一页装得下的软上限）
    words = len(re.findall(r"[A-Za-z']+", re.sub(r"<[^>]+>", " ", passage)))
    if words > 165:
        print("[WARN]", f"课文 {words} 词，建议压缩到 165 词以内以保一页")

    print()
    if errors:
        print(f"{BAD} 共 {len(errors)} 项未通过，请修正后重跑。")
        return 1
    print(f"{OK} 全部通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
