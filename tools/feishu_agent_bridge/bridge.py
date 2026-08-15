#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书 → DeepSeek Harness Agent 桥接守护进程
============================================
手机飞书发消息 → 本脚本把消息交给本地 dsh agent 执行 → 把回复发回飞书。

数据流：
    手机飞书 → 飞书服务器 → WebSocket 长连接 → lark-cli event +subscribe
        → bridge.py（过滤 → 调 dsh --profile headless "<消息>"）
        → lark-cli im +messages-reply → 手机飞书

依赖：python3（仅标准库）、lark-cli、dsh。无第三方 pip 依赖。

用法：
    python3 bridge.py            # 前台运行（推荐用 run.sh 或 systemd）
    python3 bridge.py --check    # 环境自检（不常驻）
    python3 bridge.py --version
"""

from __future__ import annotations

import json
import logging
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# 默认配置（config.json 可覆盖任意字段；深合并）
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    # 只有这些 open_id 的消息会被执行（open_id 形如 ou_xxx）
    "owner_open_ids": ["ou_2cc027cdeb9da18c1bdb5bd45e2e4930"],
    # 只处理这些会话（oc_xxx）；空列表 = 不限（但仍受 owner 限制）
    "allowed_chat_ids": [],
    "lark_cli": "lark-cli",
    "dsh": "dsh",
    "dsh_profile": "headless",
    # 传给 dsh 的附加 --patch 文件（相对本目录或绝对路径）；不需要 MCP 时置 []
    "dsh_extra_patches": ["headless.patch.yml"],
    # dsh 的工作目录（Agent 的 workspace 根）
    "workdir": "/home/zxx/worldQuant",
    # 单条指令的 Agent 执行超时
    "dsh_timeout_sec": 900,
    # 传给 dsh 进程的附加环境变量。
    # DSH_PERMISSION_MODE=workspace-write：Agent 只能写工作区，危险操作需审批（远程无
    # 人审批会失败关闭，这是安全默认）。要放开限制可改 danger-full-access（慎用）。
    "dsh_env": {"DSH_PERMISSION_MODE": "workspace-write"},
    # 收到消息后先回一条"已收到"占位，避免用户以为没触发
    "ack_enabled": True,
    "ack_text": "⏳ 收到，Agent 正在执行，请稍候…",
    "busy_text": "⏳ 正在处理上一条指令，请稍候再发。",
    "busy_cooldown_sec": 5,
    # 单条回复最大字符数，超长自动拆分
    "max_reply_len": 3000,
    "reply_delay_sec": 0.6,
    # 关闭系统代理（本机 7897 代理会断 SSL，项目规则），走直连
    "no_proxy": True,
    "log_file": "bridge.log",
    "log_level": "INFO",
    # 订阅进程异常退出后的重启间隔
    "subscriber_restart_delay_sec": 5,
}

BOT_SENDER_TYPES = {"app", "bot"}
TEXT_MSG_TYPES = {"text", "post", ""}

HELP_TEXT = (
    "🤖 DSH Agent 桥接已就绪\n\n"
    "直接发文字，我会交给本地 Agent 执行并回复结果。\n\n"
    "内置命令：\n"
    "  /ping   连通性测试\n"
    "  /status 桥接与 Agent 状态\n"
    "  /help   本帮助\n\n"
    "例如：\n"
    "  · 查看当前回测进度\n"
    "  · 运行 python worldquant_brain/scripts/brain_data_scope.py star sentiment23\n"
    "  · 汇总最近 3 条知识沉淀"
)


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def _strip_ansi(s: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", s)


def deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config() -> dict:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))  # deep copy
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            user = json.load(f)
        cfg = deep_merge(cfg, user)
    cfg["log_file"] = str(Path(cfg["log_file"]) if Path(cfg["log_file"]).is_absolute()
                          else BASE_DIR / cfg["log_file"])
    return cfg


def setup_logging(cfg: dict) -> logging.Logger:
    logger = logging.getLogger("feishu-bridge")
    logger.setLevel(getattr(logging, cfg["log_level"].upper(), logging.INFO))
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    fh = logging.FileHandler(cfg["log_file"], encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stderr)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def lark_env(cfg: dict) -> dict:
    env = os.environ.copy()
    if cfg.get("no_proxy"):
        env["LARK_CLI_NO_PROXY"] = "1"
        # 双保险：去掉可能干扰直连的代理变量（仅对 lark-cli 子进程生效）
        for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
            env.pop(k, None)
    return env


def run_capture(cmd: list, cfg: dict, timeout: int | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    """安全执行命令（参数数组，不经 shell）。"""
    return subprocess.run(
        cmd,
        cwd=cfg["workdir"],
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env or os.environ.copy(),
    )


def lark_reply(cfg: dict, logger: logging.Logger, message_id: str, text: str) -> bool:
    """把一段文本以回复形式发到飞书（自动拆分超长文本）。"""
    if not message_id:
        return False
    chunks = split_text(text, cfg["max_reply_len"])
    ok = True
    for i, chunk in enumerate(chunks):
        try:
            proc = run_capture(
                [cfg["lark_cli"], "im", "+messages-reply", "--as", "bot",
                 "--message-id", message_id, "--text", chunk],
                cfg, timeout=60, env=lark_env(cfg),
            )
            if proc.returncode != 0:
                logger.error("reply failed: %s", proc.stderr.strip()[-500:])
                ok = False
                break
        except Exception as e:  # noqa: BLE001
            logger.error("reply exception: %s", e)
            ok = False
            break
        if i < len(chunks) - 1:
            time.sleep(cfg["reply_delay_sec"])
    return ok


def split_text(text: str, limit: int) -> list[str]:
    text = text.strip()
    if len(text) <= limit:
        return [text] if text else ["（Agent 未返回内容）"]
    # 优先按行切，尽量保持可读
    lines = text.split("\n")
    chunks, cur = [], ""
    for line in lines:
        if len(line) > limit:
            if cur:
                chunks.append(cur)
                cur = ""
            while line:
                chunks.append(line[:limit])
                line = line[limit:]
            continue
        if cur and len(cur) + len(line) + 1 > limit:
            chunks.append(cur)
            cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur:
        chunks.append(cur)
    return chunks


def extract_event_fields(data: dict) -> dict:
    """从（新旧版本）lark-cli 事件里容错提取公共字段。"""
    # 兼容可能的外层信封：{"schema":"2.0","event":{...}} / {"event":{...}}
    if "message_id" not in data and "sender_id" not in data and "chat_id" not in data:
        inner = data.get("event")
        if isinstance(inner, dict):
            data = inner

    def ev(*keys, default=None):
        for k in keys:
            if isinstance(data, dict) and data.get(k) not in (None, ""):
                return data[k]
        return default

    sender = ev("sender_id", "sender", "open_id")
    if isinstance(sender, dict):
        sender = sender.get("open_id") or sender.get("user_id")
    content = ev("content", "text")
    if isinstance(content, dict):
        content = content.get("text") or content.get("title") or json.dumps(content, ensure_ascii=False)
    elif isinstance(content, str) and content.startswith("{"):
        try:
            obj = json.loads(content)
            content = obj.get("text") or obj.get("title") or content
        except Exception:  # noqa: BLE001
            pass
    return {
        "event_type": ev("event_type", "type"),
        "message_id": ev("message_id", "id"),
        "chat_id": ev("chat_id"),
        "chat_type": ev("chat_type"),
        "sender_id": str(sender) if sender else "",
        "sender_type": ev("sender_type", "senderType"),
        "message_type": ev("message_type", "msg_type", "msgType"),
        "content": str(content or ""),
        "create_time": ev("create_time", "ts"),
    }


def spawn_subscriber(cfg: dict, logger: logging.Logger) -> subprocess.Popen:
    """启动 lark-cli 事件订阅子进程，返回 Popen。"""
    cmd = [
        cfg["lark_cli"], "event", "+subscribe",
        "--event-types", "im.message.receive_v1",
        "--as", "bot",
        "--compact",
        "--force",  # 绕过 1.0.14 的空锁文件问题（单消费者场景安全）
    ]
    logger.info("spawn subscriber: %s", " ".join(cmd))
    return subprocess.Popen(
        cmd,
        cwd=cfg["workdir"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=lark_env(cfg),
        bufsize=1,
        start_new_session=True,  # 独立进程组，便于整组优雅退出（含 node 包装进程）
    )


def stop_subscriber(proc: subprocess.Popen | None, wait_sec: float = 5) -> None:
    """SIGTERM 整个订阅进程组并等待退出（不要 kill -9，避免服务端订阅泄漏）。"""
    if proc is None or proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except ProcessLookupError:
        return
    except Exception:  # noqa: BLE001
        try:
            proc.terminate()
        except Exception:  # noqa: BLE001
            pass
    try:
        proc.wait(timeout=wait_sec)
    except Exception:  # noqa: BLE001
        logger.warning("subscriber did not exit in %.0fs", wait_sec)


def drain_stderr(proc: subprocess.Popen, logger: logging.Logger, lines: list[str]) -> None:
    """非阻塞读取订阅进程 stderr 到日志（含 ANSI 状态行）。"""
    try:
        os.set_blocking(proc.stderr.fileno(), False)
    except Exception:  # noqa: BLE001
        pass
    while True:
        try:
            line = proc.stderr.readline()
        except (BlockingIOError, ValueError):
            break
        if not line:
            break
        clean = _strip_ansi(line).strip()
        if clean:
            lines.append(clean)
            if len(lines) > 200:
                lines.pop(0)
            logger.debug("subscriber> %s", clean)


# ---------------------------------------------------------------------------
# 内置命令（本地快速响应，不走 Agent）
# ---------------------------------------------------------------------------

def handle_builtin(cmd: str, cfg: dict, logger: logging.Logger) -> str | None:
    c = cmd.strip().lower()
    if c == "/ping":
        return "pong 🏓"
    if c == "/help":
        return HELP_TEXT
    if c == "/status":
        lines = [
            "📊 桥接状态",
            f"  版本: {VERSION}",
            f"  运行时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(proc_start))}",
            f"  订阅进程: {'运行中' if subscriber and subscriber.poll() is None else '已停止'}",
            f"  累计事件: {event_count}",
            f"  Agent 调用: {agent_calls} 次 (成功 {agent_ok})",
        ]
        try:
            p = run_capture([cfg["dsh"], "--version"], cfg, timeout=30)
            lines.append(f"  dsh: {p.stdout.strip() or p.stderr.strip()}")
        except Exception as e:  # noqa: BLE001
            lines.append(f"  dsh: 不可用 ({e})")
        return "\n".join(lines)
    return None


# ---------------------------------------------------------------------------
# 全局状态（供内置命令读取）
# ---------------------------------------------------------------------------

subscriber: subprocess.Popen | None = None
proc_start = time.time()
event_count = 0
agent_calls = 0
agent_ok = 0
_last_busy_ts = 0.0
_shutdown = False


def handle_signal(signum, frame):  # noqa: ARG001
    global _shutdown
    logger.info("signal %s received, shutting down...", signum)
    _shutdown = True
    stop_subscriber(subscriber)


def run_agent(cfg: dict, logger: logging.Logger, task: str) -> str:
    """调用 dsh headless 执行任务，返回最终回复文本。"""
    cmd = [cfg["dsh"], "--profile", cfg["dsh_profile"]]
    for p in cfg.get("dsh_extra_patches", []):
        path = Path(p) if os.path.isabs(p) else BASE_DIR / p
        cmd += ["--patch", str(path)]
    cmd.append(task)

    env = os.environ.copy()
    env.update(cfg.get("dsh_env", {}))
    logger.info("agent call: %s ...", " ".join(cmd[:6]))

    started = time.time()
    try:
        proc = subprocess.run(
            cmd, cwd=cfg["workdir"], capture_output=True, text=True,
            timeout=cfg["dsh_timeout_sec"], env=env,
        )
        elapsed = time.time() - started
        if proc.returncode != 0:
            tail = _strip_ansi(proc.stderr or "").strip().splitlines()[-5:]
            logger.error("agent failed rc=%s: %s", proc.returncode, tail)
            return f"❌ Agent 执行失败（rc={proc.returncode}）\n{chr(10).join(tail) or '无错误输出'}"
        out = _strip_ansi(proc.stdout or "").strip()
        logger.info("agent ok in %.1fs, reply %d chars", elapsed, len(out))
        return out or "（Agent 未返回内容）"
    except subprocess.TimeoutExpired:
        logger.error("agent timeout after %ss", cfg["dsh_timeout_sec"])
        return f"⏱️ Agent 执行超时（{cfg['dsh_timeout_sec']}s）。可在服务器上查看日志确认是否仍在跑。"
    except Exception as e:  # noqa: BLE001
        logger.error("agent exception: %s", e)
        return f"❌ 调用 Agent 失败: {e}"


def handle_event(cfg: dict, logger: logging.Logger, raw: dict) -> None:
    global event_count, agent_calls, agent_ok, _last_busy_ts, _agent_busy

    ev = extract_event_fields(raw)
    event_count += 1

    # 1) 只处理消息接收事件
    if ev["event_type"] not in (None, "", "im.message.receive_v1"):
        return
    # 2) 忽略机器人自己发出的消息（防回环）
    if not ev["sender_id"] or (ev["sender_type"] or "").lower() in BOT_SENDER_TYPES:
        logger.info("skip bot-self message (sender=%s type=%s)", ev["sender_id"], ev["sender_type"])
        return
    # 3) 只处理主人
    if ev["sender_id"] not in cfg["owner_open_ids"]:
        logger.info("ignore non-owner %s", ev["sender_id"])
        return
    # 4) 会话白名单
    if cfg.get("allowed_chat_ids") and ev["chat_id"] not in cfg["allowed_chat_ids"]:
        logger.info("ignore chat %s", ev["chat_id"])
        return
    # 5) 只处理文本类消息
    if ev["message_type"] not in TEXT_MSG_TYPES:
        logger.info("ignore message_type=%s", ev["message_type"])
        return

    text = ev["content"].strip()
    if not text:
        return
    mid = ev["message_id"]
    logger.info(">>> from=%s chat=%s type=%s: %s", ev["sender_id"], ev["chat_id"], ev["message_type"], text[:200])

    # 内置命令
    builtin = handle_builtin(text, cfg, logger)
    if builtin is not None:
        lark_reply(cfg, logger, mid, builtin)
        return

    # Agent 忙碌保护
    if _agent_busy:
        now = time.time()
        if now - _last_busy_ts > cfg["busy_cooldown_sec"]:
            _last_busy_ts = now
            lark_reply(cfg, logger, mid, cfg["busy_text"])
        return

    _agent_busy = True
    try:
        if cfg["ack_enabled"]:
            lark_reply(cfg, logger, mid, cfg["ack_text"])
        agent_calls += 1
        result = run_agent(cfg, logger, text)
        if not result.startswith("❌") and not result.startswith("⏱"):
            agent_ok += 1
        lark_reply(cfg, logger, mid, result)
    finally:
        _agent_busy = False


_agent_busy = False
logger: logging.Logger | None = None


def main() -> int:
    global logger
    cfg = load_config()
    logger = setup_logging(cfg)
    logger.info("=== feishu-bridge v%s starting (pid=%s) ===", VERSION, os.getpid())

    args = sys.argv[1:]
    if "--version" in args:
        print(f"feishu-bridge {VERSION}")
        return 0
    if "--check" in args:
        return self_check(cfg, logger)

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    global subscriber
    while not _shutdown:
        if subscriber is None or subscriber.poll() is not None:
            if subscriber is not None:
                logger.warning("subscriber exited rc=%s, restart in %ss",
                               subscriber.returncode, cfg["subscriber_restart_delay_sec"])
            time.sleep(cfg["subscriber_restart_delay_sec"])
            try:
                subscriber = spawn_subscriber(cfg, logger)
            except Exception as e:  # noqa: BLE001
                logger.error("cannot spawn subscriber: %s", e)
                subscriber = None
                continue

        drain_stderr(subscriber, logger, [])
        line = subscriber.stdout.readline()
        if not line:
            time.sleep(0.5)
            continue
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            # 非 JSON 行：格式可能与预期不同，记 WARNING 便于排查
            logger.warning("non-json subscriber line: %s", line[:300])
            continue
        logger.info("event raw: %s", json.dumps(data, ensure_ascii=False)[:500])
        try:
            handle_event(cfg, logger, data)
        except Exception as e:  # noqa: BLE001
            logger.exception("handle_event error: %s", e)

    stop_subscriber(subscriber)
    logger.info("bridge stopped")
    return 0


def self_check(cfg: dict, logger: logging.Logger) -> int:
    """环境自检：lark-cli / dsh / 订阅连通性 / 配置。"""
    ok = True
    print(f"config file: {CONFIG_PATH}")
    print(f"owner open_ids: {cfg['owner_open_ids']}")
    print(f"workdir: {cfg['workdir']}")
    print(f"dsh profile: {cfg['dsh_profile']}  extra_patches: {cfg.get('dsh_extra_patches')}")
    print(f"dsh env: {cfg.get('dsh_env')}")
    print()

    for name, cmd in (("lark-cli", [cfg["lark_cli"], "--version"]),
                      ("dsh", [cfg["dsh"], "--version"])):
        try:
            p = run_capture(cmd, cfg, timeout=30, env=lark_env(cfg) if name == "lark-cli" else os.environ.copy())
            out = (p.stdout or p.stderr or "").strip()
            print(f"[{'OK' if p.returncode == 0 else 'FAIL'}] {name}: {out[:80]}")
            ok = ok and p.returncode == 0
        except Exception as e:  # noqa: BLE001
            print(f"[FAIL] {name}: {e}")
            ok = False

    # 订阅连通性（最多等 8 秒）
    print("\n[..] testing lark event subscription (8s)...")
    try:
        proc = spawn_subscriber(cfg, logger)
        time.sleep(8)
        stop_subscriber(proc)
        if proc.poll() is None:
            print("[OK] 事件订阅长连接已建立（如果手机发消息没反应，多半是控制台事件未开通，见 README）")
        else:
            print(f"[FAIL] subscriber exited rc={proc.returncode}")
            ok = False
    except Exception as e:  # noqa: BLE001
        print(f"[FAIL] subscriber: {e}")
        ok = False

    print()
    print("self-check " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
