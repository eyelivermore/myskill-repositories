---
name: douyin-to-obsidian
description: 把抖音分享链接转成 Obsidian 笔记：解析短链、平台拦截时改走浏览器取流、抽音轨、云端 ASR 生成带时间戳逐字稿、写入「要点+逐字稿」笔记、清理临时文件；输入是纯文字而不是链接时，原样存入同一知识库，不转写不改写。当用户发来 v.douyin.com 分享链接或抖音视频，或贴一段文字说存到 Obsidian、归档、记到知识库、整理成笔记时使用。
---

# 抖音链接 / 纯文字 → Obsidian 归档

## 首次使用配置（先做一次）

本技能的本地路径不写死在代码里，首次使用前先在**技能根目录**（与 `SKILL.md`、`scripts/` 同级）创建 `config.json`，结构照搬 `config.example.json`：

```json
{
  "target_dir": "",
  "ffmpeg_dir": ""
}
```

- `target_dir`（必填）：你自己的 Obsidian 知识库根目录绝对路径，笔记就存到这里。
- `ffmpeg_dir`（可选）：`ffmpeg` / `ffprobe` 所在目录；已经加进系统 PATH 就留空字符串。

执行归档前先检查：`config.json` 是否存在、`target_dir` 是否非空。

- 缺失或为空 → 先问用户要 Obsidian 知识库根目录（可选再问 ffmpeg/ffprobe 安装目录），按上面结构写入 `config.json`，然后再继续。
- 已配置 → 直接复用，不要重复询问；用户给出新路径时，顺手更新 `target_dir`。
- `config.json` 是本机私有配置，已被 `.gitignore` 排除，不要随分享包携带。

依赖：本机已安装 Python 3、`ffmpeg`/`ffprobe`，以及技能引用的云端转写 CLI（`mediakit-cli`）。

## 输入分流

先判断用户这轮给的是什么，再选分支：

- **视频链接**（含 `v.douyin.com` 或 `www.douyin.com/video/...`）→ 走下面「流程」的 1-8 步。
- **纯文字**（没有链接，是一段笔记、摘抄、想法、资料）→ 跳到文末「文字模式」，不下载、不转写、不做摘要。
- 两者都有：以链接为主做转写，文字内容作为用户补充说明处理，不要混进逐字稿。
- 文字只有一两句寒暄或指令（如「归档这个」「存一下」）→ 不是素材，先问用户要正文，不要凭空建笔记。

**分类词识别**（两种输入都适用）：链接或正文之后除了指令外还跟着一个名词性短语，就是分类词。
「存到知识库」「归档一下」「帮我记一下」都是指令，不算分类；「… 物业纠纷」「… 放法律常识」「… #AI工具」才算。
拿不准是不是分类词时，宁可平铺入库并在回报里说明一句，也不要建错文件夹。

## 固定参数

- 目标文件夹：取 `config.json` 里的 `target_dir`；本次临时换目录可用脚本的 `--target-dir` 覆盖，但不更新配置。
- 文件名：`YYYY-MM-DD 标题.md`，日期取入库当天本地日期；标题删 `/ \ : * ? " < > |`，去掉开头的 `#`（会破坏 Obsidian 双链），超 30 字截断，末尾不留空格和句点。
- frontmatter 只写三项：`title`、`source`、`date`。
- 分类子文件夹：用户**在链接后面或正文末尾追加了一个分类词**（如「… 物业纠纷」「… 分类：法律常识」「… #AI工具」）时，存到 `知识库\<分类词>\`；没给分类词就平铺在知识库根目录，不要自己猜分类、也不要建「未分类」文件夹。
  分类词去掉 `#`、`：`、空格和非法字符，超 20 字截断；用户说「不用分类 / 无」就按平铺处理。
- 一次只处理一条链接；用户发下一条或说「继续」才处理下一条。

## 流程

### 1. 解析短链

用 PowerShell 跟随跳转拿真实地址（抖音短链不带 UA 会返回壳页）：

```powershell
$ua='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
$r = Invoke-WebRequest -Uri '<短链>' -UserAgent $ua -MaximumRedirection 5 -TimeoutSec 20
$r.BaseResponse.RequestMessage.RequestUri.AbsoluteUri
```

同时试一次 `extract_video`（`need_asr=false`）。若返回「内容提供方设置不允许」这类 provider 限制，**不要重试第二次**，直接进入下一步：平台对第三方解析是系统性拒绝，重试只会空跑。

### 2. 浏览器取内容

读 `browser-operator` skill，按其中的浏览器自动化方式打开完整地址。

- 会话失效 / 没有可用标签页时，新开标签页重开，别放弃。
- 页面出现扫码、验证码、登录按钮挡在视频前面，**立刻**调登录接管交互（`interaction_request_action`，浏览器类），说明站点、卡在哪一步、登录完再交回；不要自己点登录，也不要只在正文问用户「要不要登录」。
- 登录后读取页面文本，拿到标题、作者账号、发布时间、时长。
- 用户已登录过时页面一般直接可读，没有登录墙就不要打扰用户。

### 3. 取音频

在浏览器网络请求里过滤 `douyinvod.com` 的音频流地址：

```python
reqs = <浏览器工具>.network_requests()
aud = [str(r['url']) for r in (reqs or []) if 'douyinvod.com' in str(r['url']).lower() and 'media-audio' in str(r['url']).lower()]
<浏览器工具>.download(aud[0], filename="douyin_<id>.m4a", timeout=90)
```

**关键坑**：抖音网页的 `video_mp4` 流经常是纯视频、不带音轨，直接拿它转写会报 `Output file does not contain any stream`。下载任何流之后先用 `ffprobe -show_entries stream=codec_type,codec_name` 确认；没有音频就去抓 `media-audio-und-mp4a` 那条。再用 `-show_entries format=duration` 核对音频时长与视频一致，避免只拿到一段。

### 4. 转码

若 `ffmpeg_dir` 在配置里填了目录，先把它加到本次命令的可执行路径；否则直接用 PATH 里的 `ffmpeg`：

```powershell
ffmpeg -y -i douyin_<id>.m4a -vn -ac 1 -ar 16000 -c:a libmp3lame -b:a 96k douyin_<id>.mp3
```

### 5. 云端转写

先读 `byted-mediakit-shared`、`byted-mediakit-video` 的 `reference/asr-subtitles.md`，再执行：

```powershell
mediakit-cli video asr-subtitles --audio-url "<本地 mp3 绝对路径>" --language cmn-Hans-CN
mediakit-cli shared query-task --task-id <task_id> --poll-complete > asr_<id>.json
```

音频可直接给本地路径，CLI 会自行上传。语种固定 `cmn-Hans-CN`。

### 6. 写笔记

先写要点到临时 md（每行一条 `- ` 开头的要点：第一句一句话说清这条视频讲什么，再列 3-8 条），再用脚本落盘：

```powershell
python "<skill目录>\scripts\asr_to_note.py" --asr-json asr_<id>.json --title "<标题>" --source "<原始分享链接>" --date <YYYY-MM-DD> --author "<作者>" --publish "<YYYY-MM-DD HH:MM>" --duration "<mm:ss>" --points points.md --category "<分类词>"
```

- 默认读写 `config.json` 的 `target_dir`；本次临时换目录可加 `--target-dir "<知识库根目录>"`。
- `--category` 在用户给了分类词时才加，没给就整条省略（不要传空串或「未分类」）。
- 脚本退出码：`0` 成功；`2` 查重命中、笔记已存在；`3` 未配置知识库路径（回到「首次使用配置」）。

脚本会：按规则清洗标题和文件名、查重（**递归扫描整个知识库，同一 `source` 已在任一分类里就打印「已存在」并以退出码 2 结束**）、按模板写文件、自动创建分类子文件夹、输出逐字稿字数。

要点规则：

- 只能来自逐字稿，不许补充视频里没有的信息。
- 听不清或语义断裂处写「（转写不清）」，不要猜。
- ASR 明显错但上下文能反推的（如「书正」应为「书证」），逐字稿保留原样，在要点末尾加一条「识别偏差提示」列出，**不要直接改写逐字稿**。
- 网页上「内容由AI生成」的章节要点不是逐字稿，不能直接抄成要点，只能拿来交叉核对。
- 逐字稿一律按 `[mm:ss] 原句` 逐段输出，不润色、不合并、不删口语词，包括重复说的话。

### 7. 清理

任务一结束（成功、跳过、失败都算）就删：`douyin_*` 的视频与音频、mp4/m4a/mp3，以及 `asr_*.json`、points 临时文件。删完用 `Get-ChildItem -Filter 'douyin_*'`、`asr_*` 确认计数为 0。删除失败要报文件名，不要静默跳过。

### 8. 回报

只回一行：`已存入：完整路径 ｜ 逐字稿 XXXX 字`。

## 文字模式（输入是纯文字，不是链接）

不做任何加工：不摘要、不润色、不纠正错别字、不补小标题，原文原样进库；保留用户原有的分段、列表、空行。

1. 把用户这轮的文字原封不动写进一个临时 txt（utf-8），**不要在 temp 里改动内容**。
2. 标题规则：用户这轮明确给了标题就用它；没给就取正文首句，超 20 字截断并以「…」结尾。
   不要在正文开头凭空加一句自己写的导语。
3. 落盘：

```powershell
python "<skill目录>\scripts\text_to_note.py" --text-file "<临时txt>" --date <YYYY-MM-DD>
```

默认读写 `config.json` 的 `target_dir`；本次临时换目录可加 `--target-dir "<知识库根目录>"`。

可选参数：`--title "<标题>"` 指定标题，`--source "<出处>"`（默认「手动粘贴」，用户说了来源就填来源，如「微信」「书摘」），`--category "<分类词>"`（用户正文末尾带分类词时才加，脚本会建子文件夹并按全库查重）。

脚本负责：标题清洗、按正文前 60 字查重（重复粘贴命中就打印「已存在」并退出码 2）、按三项 frontmatter 写文件、输出正文字数。

4. 清理临时 txt。
5. 回报一行：`已存入：完整路径 ｜ 正文 XXXX 字`。

文字模式的例外：用户明确要求「帮我总结 / 提炼要点 / 改写成…」时，那不是归档，按用户的新指令处理，并在笔记里保留原文、把整理内容另起一节，不要覆盖原文。

## 失败处理

- 链接失效、视频无语音、转写报错：不建任何文件，说明卡在哪一步和原因，等用户决定重试还是放弃。
- 用户本地已有视频文件时，跳过浏览器环节，直接从转码开始，其余流程一致。
- 全程不修改、不重命名、不移动目标文件夹里已有的其它笔记。
