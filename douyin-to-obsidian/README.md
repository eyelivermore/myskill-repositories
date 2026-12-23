# douyin-to-obsidian — 抖音转 Obsidian 笔记

把抖音分享链接自动归档成 Obsidian 笔记：解析短链 → 取流 → 抽音轨 → 云端 ASR 出带时间戳逐字稿 → 写入「要点 + 逐字稿」笔记 → 清理临时文件。纯文字输入则原样入库，不转写、不改写。

## 适用场景

- 发来 `v.douyin.com` 分享链接或抖音视频，要求存档到知识库
- 贴一段文字并说「存到 Obsidian」「归档」「记到知识库」
- 整理抖音里的知识点、金句、资料

## 安装

把本目录整体复制到豆包的用户技能目录下，重启会话后生效。用户技能目录的位置以你本机环境为准（不要照抄别人机器上的路径）。

## 首次配置

在技能根目录（与 `SKILL.md`、`scripts/` 同级）复制 `config.example.json` 为 `config.json`，填入你自己的本地路径：

```json
{
  "target_dir": "你的 Obsidian 知识库根目录绝对路径",
  "ffmpeg_dir": ""
}
```

- `target_dir`（必填）：笔记归档到的知识库根目录。
- `ffmpeg_dir`（可选）：`ffmpeg` / `ffprobe` 所在目录；已加入系统 PATH 则留空。
- `config.json` 是本机私有配置，已被 `.gitignore` 排除，不要提交到仓库。

## 依赖

- Python 3
- `ffmpeg` / `ffprobe`（在 PATH 上，或通过 `ffmpeg_dir` 指定）
- 云端转写 CLI（`mediakit-cli`）

## 用法

- 发一条抖音链接并说「存到 Obsidian」即可；一次处理一条。
- 贴纯文字时会原样保存，保留原有分段、列表与空行。
- 归档完成后自动删除下载的视频、音频与中间临时文件。

## 文件清单

- `SKILL.md` — 技能工作流说明
- `scripts/asr_to_note.py` — 视频归档脚本（要点 + 逐字稿）
- `scripts/text_to_note.py` — 纯文字归档脚本
- `config.example.json` — 本地配置模板
