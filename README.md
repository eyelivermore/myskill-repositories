# 我的 Skill 仓库

存放自建的豆包 / Doubao Skill。每个技能一个子目录，目录名即技能名，子目录下自带独立的 `README.md`。

## 技能列表

| 技能 | 说明 |
|---|---|
| [new-english2](./new-english2) | 英语课文 生成HTML网页,A4 横向可打印学习单，更节省Token
| [new-english-to-poster](./new-english-to-poster) | 英语课文精读图：3200×1800 彩色知识点海报，四色高亮 + 逐条解析（思路源自抖音「谷sir说英语」） |
| [douyin-to-obsidian](./douyin-to-obsidian) | 抖音分享链接 / 纯文字归档到 Obsidian：云端 ASR 出带时间戳逐字稿，纯文字原样入库 |
| [readchaibao](./readchaibao) | 财报与会计实务知识库：三表逐项、现金流形态、杜邦分析、做账报税与审计应对，23 章结构化笔记（源自《一本书读懂财报》《一本书掌握会计实务》《财务报表一本通》） |

## 目录规范

```
<仓库根>/
├── README.md          # 本文件：技能索引
└── <技能名>/
    ├── README.md      # 该技能的说明、安装与用法（每个技能必备）
    ├── SKILL.md       # 技能主文件，给 agent 读的执行说明
    ├── assets/        # 模板、样式等静态资源（可选）
    └── scripts/       # 校验、生成等脚本（可选）
```

新增技能时的约定：

1. 目录名 = 技能名，与 `SKILL.md` 里 `name:` 字段保持一致。
2. 每个目录必须有 `README.md`，写清干什么、怎么装、怎么触发。
3. 只放必要文件，不提交本地路径、账号信息、密钥。

## 安装

把某个技能目录整体复制到豆包的用户技能目录（`%USERPROFILE%\.doubao\agent_mode\workspace\.user_skills\<技能名>\`），重启会话后生效。

## License

MIT
