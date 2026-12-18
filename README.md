# A2A Bridge

> **跨 AI 工具、跨聊天平台的“双方专业嘴替”技能包（Agent-to-Agent Communication Skill）**
>
> 把客户现场的大白话翻译成代码上下文，把代码里的技术限制翻译成客户听得懂的业务方案。

---

## 核心理念：做双方的嘴替，而不是冷冰冰的传话筒

- **产品 / 现场侧嘴替**：手握研发同步过来的脱敏《系统业务地图》与《黑话词典》，把客户碎片化诉求先在本地预审洗干净，再打包成不到 1000 字的标准单子发出，直接消灭 80% 的无效拉扯。
- **研发 / 系统侧嘴替**：按需读取单子，先查本地真实代码库并**私下向研发打报告**（问题翻译 + 代码位置 + 坑点 + 具体操作步骤）；确认后再把反问或结论翻译成不含技术黑话的大白话体面发回。
- **一核两插槽（彻底解耦）**：
  - **跨 AI 工具通用**：遵循主流 `SKILL.md` 规范，Codex / Antigravity / Claude Code / Cursor 拷贝即用。
  - **通道可插拔（Channel Adapter）**：内置 `manual`（纯粘贴零配置，微信/钉钉/企微/Slack 随便贴）与 `feishu`（飞书卡片，支持 30 秒 Webhook 与进阶自建应用拉单），可轻松扩展更多聊天软件。
  - **知识库可插拔（KB Provider）**：研发侧从代码自动蒸馏脱敏业务地图，通过 `local` 或独立私有 `git` 文档仓同步给产品侧，告别手写过期文档。
- **纯 Python 3 零依赖**：所有脚本仅使用 Python 3 标准库，Windows / macOS / Linux 拷过去直接跑，无需 `pip install`。

---

## 一、快速安装（30 秒装进任意 AI 工具）

将整个 `a2a-bridge` 文件夹复制到对应 AI 工具的 skills 目录即可：

- **Codex**：`~/.codex/skills/a2a-bridge` 或项目目录 `.agents/skills/a2a-bridge`
- **Antigravity**：`~/.agents/skills/a2a-bridge` 或工作区 `.agents/skills/a2a-bridge`
- **Claude Code**：`~/.claude/skills/a2a-bridge` 或项目目录 `.claude/skills/a2a-bridge`
- **Cursor**：`.cursor/skills/a2a-bridge` 或 `.agents/skills/a2a-bridge`

---

## 二、快速配置

复制 [config.example.env](config.example.env) 为同目录下的 `config.env`（或放到用户家目录 `~/.a2a-bridge.env`，全局项目共用）：

### 场景 1：零配置立刻体验（纯粘贴模式）
什么密钥都不用填，默认就是 `CHANNEL=manual`，直接就能整理出标准单子和解析粘贴文本！

### 场景 2：30 秒接入飞书群（Webhook 极简模式）
在飞书群 → 设置 → 群机器人 → 添加自定义机器人，复制 Webhook 填入 `config.env`：
```env
DEFAULT_ROLE=pm            # 产品电脑填 pm，研发电脑填 dev
SENDER_NAME=深圳现场-小王   # 显示在卡片头部
CHANNEL=feishu
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/你的webhook
FEISHU_WEBHOOK_SECRET=     # 若开启了签名校验则填写，未开启留空
```
> 如需研发侧“自动拉取飞书群消息 + 话题回复”，再按需补齐 `FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_CHAT_ID` 即可。

### 场景 3：开启两边知识库自动同步（推荐）
新建一个**只放两个脱敏 Markdown 的独立私有 Git 仓库**（不含任何公司源码），在双方 `config.env` 中配置：
```env
KB_PROVIDER=git
KB_GIT_REPO_URL=https://github.com/你的组织/你的私有词典仓.git
```
研发蒸馏或沉淀黑话后一键 `kb-push`，产品发单前自动 `kb-pull` 秒级拿到最新系统认知。

### 验证配置
```bash
python scripts/a2a_bridge.py check
```

---

## 三、日常怎么用？（直接对你的 AI 说人话）

1. **研发首次冷启动（蒸馏系统地图）**：
   > “帮我用 a2a-bridge 从当前代码库蒸馏一份脱敏的系统业务地图，同步给产品侧。”
2. **产品在客户现场提问题 / 提需求**：
   > “帮我整理个问题发群里：客户说刚审核完的出库单想改单价，系统报错不让改，月底对账很急。”
3. **研发收到单子排查并回复**：
   > “分析一下这个单子（粘贴卡片，或直接说：拉取飞书群里最新的单子并查代码）。”
   AI 会先私下给你看代码定位和操作指引，你确认后再生成大白话回发群里。

---

## 四、如何扩展新的聊天通道？

只需在 `scripts/channels/` 下新建一个文件（例如 `dingtalk.py`），继承 `BaseChannel` 实现 `check` / `send` / `fetch` 并在 `scripts/channels/__init__.py` 注册即可，核心协议和工作流零改动。

详细设计参见 [docs/DESIGN.md](docs/DESIGN.md)。
