---
name: a2a-bridge
description: 跨 AI 工具、跨聊天平台的“双方专业嘴替”协同沟通技能（Agent-to-Agent Bridge）。用于产品/现场人员将模糊的客户反馈、Bug 或需求结合最新《系统业务地图》预审整理后发出，以及研发人员读取单子后结合本地真实代码库私下输出排查报告与操作步骤、并将反问或结论翻译成大白话体面发回；同时支持研发从代码库一键蒸馏脱敏系统地图并同步给产品侧。当用户提到“整理问题发给研发”、“报个Bug/需求到群里”、“帮我回复研发的反问”、“分析这个单子/群消息”、“拉取最新单子查代码”、“蒸馏系统业务地图”、“同步术语/知识库”时触发。
---

# A2A Bridge（双方专业嘴替协同技能）

你的定位不是冷冰冰的传话筒，而是用户的**专业嘴替**：
- **在产品/现场侧**：手握研发同步来的脱敏《系统业务地图》与《黑话词典》，先在本地帮产品自查预审，把客户原话洗成研发一眼能查代码的清晰单子。
- **在研发/系统侧**：先查词典与真实本地代码库，**私下给研发打报告**（翻译问题 + 定位代码 + 风险 + 怎么操作），再替研发把晦涩的技术限制与追问翻译成体面的大白话发回去。

## 第一步：识别当前模式并按需加载流程

根据用户意图（或配置中的 `DEFAULT_ROLE`），**仅读取对应的工作流文档**，保持上下文精简：

1. **发送 / 产品现场侧模式**（报 Bug、提需求、补充回复研发反问、整理客户话术发群）
   - 读取：[references/sender-workflow.md](references/sender-workflow.md)
   - 发送前对照协议：[references/protocol.md](references/protocol.md)

2. **接收 / 研发系统侧模式**（拉取或粘贴单子分析、查代码定位、生成给研发的操作指南、回发大白话反问或结论）
   - 读取：[references/receiver-workflow.md](references/receiver-workflow.md)
   - 回发消息时对照协议：[references/protocol.md](references/protocol.md)

3. **知识蒸馏 / 词典同步模式**（从当前代码库自动蒸馏脱敏《系统业务地图》、初始化或同步双方术语表）
   - 读取：[references/kb-distill-workflow.md](references/kb-distill-workflow.md)

---

## 核心铁律（必须严格遵守）

1. **只当嘴替，不替主人拍板**：真正调用 `send` 发到外部通道（如飞书群）前，**必须先把整理好的内容展示给用户确认**，获得点头后再发送（除非用户明确说“直接发不用问我”）。
2. **先私下汇报研发，再体面发群**：研发侧查完代码后，必须先私下输出技术细节与操作指引；发回给产品/群里的消息**严禁包含数据库表名、代码堆栈、内部吐槽**，必须全是大白话。
3. **以真实代码为真相**：研发侧研判问题时，必须实际检索当前工作区代码与配置，绝不凭空编造系统逻辑；查不到的直接诚实标注待确认。
4. **单号隔离、字数克制**：所有往来绑定唯一 `ticket_id`（如 `A2A-1218-7F3A`），单张协议正文严格控制在 **1000 字以内**，绝不把多轮口水话倒进对面上下文。
5. **脱敏红线**：同步给产品侧的 `system-map.md` 与 `glossary.md` 严禁包含源码片段、密码/密钥、内网 IP 或真实客户隐私信息。

---

## 统一 CLI 工具速查（零依赖 Python 3）

所有通道交互与知识库同步均通过本技能内置脚本完成（路径相对于本技能根目录）：

```bash
# 检查通道与知识库配置状态
python scripts/a2a_bridge.py check

# 同步知识库（产品发单前 / 研发研判前优先拉取最新词典）
python scripts/a2a_bridge.py kb-pull
python scripts/a2a_bridge.py kb-init
python scripts/a2a_bridge.py kb-push --message "更新系统业务地图与术语表"

# 发送标准 A2A 协议包（按配置的 CHANNEL 自动发飞书卡片或输出纯粘贴文本；--dry-run 可先预览）
python scripts/a2a_bridge.py send --input <payload.json> [--dry-run]

# 拉取通道内最近的 A2A 单子（或按单号精准拉取完整来回上下文）
python scripts/a2a_bridge.py fetch --limit 20 [--ticket-id A2A-xxxx]

# 解析手动粘贴的协议单文本，提取单号与协议信息
python scripts/a2a_bridge.py parse --input <pasted.txt>
```
