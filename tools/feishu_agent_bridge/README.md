# 飞书远程控制本地 DeepSeek Harness Agent

用手机飞书发消息，控制本机（`/home/zxx/worldQuant`）的 DSH Agent 执行任务并把结果回发到飞书。

## 架构

```
┌─────────────┐   im.message.receive_v1   ┌─────────────────────┐
│  手机飞书    │ ─────────────────────────▶ │ 飞书服务器(长连接推送) │
└─────────────┘                            └──────────┬──────────┘
                                                     │ WebSocket (ws://msg-frontier.feishu.cn)
                                                     ▼
                                    ┌──────────────────────────────────┐
                                    │ lark-cli event +subscribe        │  ← 订阅子进程
                                    │   --as bot --compact --force     │
                                    └───────────────┬──────────────────┘
                                                    │ NDJSON (stdout)
                                                    ▼
                                    ┌──────────────────────────────────┐
                                    │ bridge.py (本目录, 守护进程)       │
                                    │  ① 过滤：仅 owner open_id + 文本   │
                                    │  ② dsh --profile headless "<指令>"│
                                    │  ③ im +messages-reply 回发结果    │
                                    └──────────────────────────────────┘
                                                    │
                                                    ▼
                                    ┌──────────────────────────────────┐
                                    │ 本地 DSH Agent                    │
                                    │ (工作目录 /home/zxx/worldQuant,   │
                                    │  带 CLAUDE.md/PLAYBOOK.md 指令    │
                                    │  和 worldquant-brain MCP 工具)    │
                                    └──────────────────────────────────┘
```

## 本机已具备的条件（已实测验证 ✅）

| 环节 | 状态 |
|------|------|
| `lark-cli` v1.0.14 已安装并配置（appId `cli_a9684da5bcb8dcb6`，品牌 feishu） | ✅ |
| 飞书应用长连接事件订阅（WebSocket 直连飞书） | ✅ 可连接 |
| 机器人发消息（`im:message:send_as_bot`） | ✅ 已实测发信成功 |
| `dsh --profile headless` 一键任务执行 | ✅ 已实测输出正常 |
| 带 MCP（worldquant-brain / wq-forum-rag）+ 遥控 persona 的 headless | ✅ 已实测 |
| 测试群「DSH Agent 测试群」已建好（含你和机器人） | ✅ `oc_e6fea3389ff1a45b23442f2ef0c2df80` |

## 一次性准备：飞书开放平台控制台（需要你在网页上确认/开通）

打开 <https://open.feishu.cn> → 开发者后台 → 你的应用（appId `cli_a9684da5bcb8dcb6`）：

1. **应用能力**：确认已启用「机器人」。
2. **权限管理**：确认已添加以下 scope：
   - `im:message`（接收消息）
   - `im:message:send_as_bot`（以应用身份发消息）
3. **事件订阅**：
   - 接收方式选 **「使用长连接接收事件」**（本机无公网 IP，不能用 webhook）。
   - 「添加事件」→ 勾选 **`im.message.receive_v1`（接收消息）**。
4. **发布版本**：如果应用处于未发布状态，创建并发布版本，或把「可用范围」设为包含你的账号，否则手机端找不到/不能给机器人发消息。

> 判断是否已开通的最快方法：直接往下启动桥接，用手机给机器人发一条消息；
> 若 `bridge.log` 里出现 `>>> from=...` 就说明事件已送达。

## 启动

```bash
cd /home/zxx/worldQuant/tools/feishu_agent_bridge
python3 bridge.py --check   # 环境自检（可选）
./run.sh                    # 前台启动（Ctrl+C 退出）
```

开机自启（可选）：

```bash
sudo cp feishu-bridge.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now feishu-bridge
journalctl -u feishu-bridge -f
```

## 手机使用

1. 手机飞书搜索应用名（机器人）→ 直接发消息；或进入已建好的 **「DSH Agent 测试群」**。
2. 发任意文字指令，机器人先回「⏳ 收到，Agent 正在执行…」，执行完回发结果。

示例指令（Agent 会按 CLAUDE.md 的量化研究流程工作）：

- `查看当前研究进度`（读 `worldquant_brain/knowledge_base/memory/CURRENT_STATE.md`）
- `运行 brain_data_scope star sentiment23`
- `回测这个表达式：rank(ts_delta(close,5))`
- `总结最近一次回测结果`

## 内置命令（本地快速响应，不消耗模型）

| 命令 | 作用 |
|------|------|
| `/ping` | 连通性测试 |
| `/status` | 桥接状态：版本、运行时长、订阅进程、累计事件/Agent 调用数 |
| `/help` | 帮助 |

## 配置（`config.json`）

| 字段 | 说明 |
|------|------|
| `owner_open_ids` | 白名单 open_id（默认只有张潇潇），其他任何人发消息都会被忽略 |
| `allowed_chat_ids` | 会话白名单（`oc_xxx`），空 = 不限会话但限人 |
| `dsh_extra_patches` | 传给 headless 的附加补丁；不想挂 MCP 就置 `[]` |
| `dsh_env.DSH_PERMISSION_MODE` | `workspace-write`（默认，Agent 只能写工作区）；`danger-full-access` 会放开全部权限，**远程无人值守下极危险，不建议** |
| `dsh_timeout_sec` | 单条指令超时（默认 900s） |
| `max_reply_len` | 单条回复最大长度，超长自动拆分 |

## 故障排查

| 现象 | 处理 |
|------|------|
| 手机发消息，机器人无任何反应，`bridge.log` 无 `>>>` | 控制台未开通 `im.message.receive_v1` 事件，或应用未发布/可用范围不含你 → 按上文「一次性准备」补齐 |
| `bridge.log` 有 `>>>` 但无回复 | Agent 执行超时或失败，看 `bridge.log` 的 `agent ...` 行与 `dsh_timeout_sec` |
| 订阅报 `another event +subscribe instance is already running` | 这是 v1.0.14 的空锁文件问题，桥接已用 `--force` 绕过；不要同时开第二个订阅 |
| 回复内容被截断 | 自动按 3000 字符拆分多段发送，属正常 |
| 想验证收到的消息字段 | 手动跑：`LARK_CLI_NO_PROXY=1 lark-cli event +subscribe --event-types im.message.receive_v1 --as bot --compact --force` |

## 安全说明

- 只处理 `owner_open_ids` 白名单内的人，其他人发消息一律忽略（日志可见）。
- Agent 默认运行在 `workspace-write` 沙箱：只能读写 `/home/zxx/worldQuant`，需要审批的操作在远程无人值守时会失败关闭，不会擅自执行危险动作。
- 不要在远程场景开 `danger-full-access`。
- 桥接不暴露任何公网端口，全部走飞书 WebSocket 出站连接。

## 其他

- `lark-cli` 有新版（1.0.14 → 1.0.30）。升级命令：
  `npm update -g @larksuite/cli && npx skills add larksuite/cli -g -y`
  升级后命令名可能变为 `event consume`（带 `--jq`/schema），bridge.py 的解析已兼容两种字段形状，但命令拼写需按新版本调整。
- 每次飞书指令都会**冷启动**一个独立 Agent（无会话上下文记忆），跨指令的"记忆"靠工作区文件（`worldquant_brain/state/`、`knowledge_base/`）延续 —— 这正好符合本项目"AI 大脑 + 文件状态"的架构。
