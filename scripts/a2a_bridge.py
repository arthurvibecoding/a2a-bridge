#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A2A Bridge 统一命令行入口（纯 Python 3 零依赖）。

子命令：
  check      检查通道与知识库同步配置状态
  send       发送标准 A2A 协议包（按 CHANNEL 自动走飞书卡片或纯粘贴文本）
  fetch      拉取通道内最近的 A2A 单子（支持按 --ticket-id 精准隔离上下文）
  parse      解析手动粘贴的协议单文本，提取单号与协议信息
  kb-status  查看共享知识库（system-map.md / glossary.md）状态
  kb-init    初始化脱敏知识库模板文件
  kb-pull    拉取最新知识库文件到本地
  kb-push    推送脱敏知识库文件到共享源（白名单硬锁防泄密）
"""

import argparse
import json
import sys
from pathlib import Path

# 确保从任意工作目录调用脚本都能正确导入同级模块
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from channels import get_channel  # noqa: E402
from config_loader import load_config  # noqa: E402
from kb import get_kb_provider  # noqa: E402
from protocol import normalize_envelope, parse_anchor  # noqa: E402


def setup_utf8_io() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


def dump_json(obj: object) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def cmd_check(args: argparse.Namespace) -> int:
    config, loaded_files = load_config()
    channel = get_channel(config, override=args.channel)
    kb = get_kb_provider(config, override=args.kb)
    dump_json(
        {
            "loaded_config_files": loaded_files,
            "default_role": config["DEFAULT_ROLE"] or "(未指定，由 AI 自动识别)",
            "sender_name": config["SENDER_NAME"] or "(未指定)",
            "channel": channel.check(),
            "kb": kb.status(),
        }
    )
    return 0


def cmd_send(args: argparse.Namespace) -> int:
    config, _ = load_config()
    if args.stdin:
        raw_text = sys.stdin.read()
    elif args.input:
        raw_text = Path(args.input).read_text(encoding="utf-8")
    else:
        raise ValueError("请指定 --input <payload.json> 或 --stdin")

    raw_data = json.loads(raw_text)
    envelope = normalize_envelope(raw_data, config)
    channel = get_channel(config, override=args.channel)
    result = channel.send(envelope, dry_run=args.dry_run)
    dump_json(result)
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    config, _ = load_config()
    channel = get_channel(config, override=args.channel)
    result = channel.fetch(
        limit=args.limit,
        ticket_id=args.ticket_id or "",
        msg_type=args.type or "",
        include_all=args.all,
    )
    dump_json(result)
    return 0


def cmd_parse(args: argparse.Namespace) -> int:
    if args.stdin:
        text = sys.stdin.read()
    elif args.input:
        text = Path(args.input).read_text(encoding="utf-8")
    else:
        raise ValueError("请指定 --input <file.txt> 或 --stdin")

    anchor = parse_anchor(text)
    dump_json(
        {
            "has_protocol_anchor": bool(anchor),
            "protocol": anchor,
            "char_count": len(text.strip()),
            "raw_text": text.strip(),
        }
    )
    return 0


def cmd_kb_status(args: argparse.Namespace) -> int:
    config, _ = load_config()
    kb = get_kb_provider(config, override=args.kb)
    dump_json(kb.status())
    return 0


def cmd_kb_init(args: argparse.Namespace) -> int:
    config, _ = load_config()
    kb = get_kb_provider(config, override=args.kb)
    dump_json(kb.init_templates(force=args.force))
    return 0


def cmd_kb_pull(args: argparse.Namespace) -> int:
    config, _ = load_config()
    kb = get_kb_provider(config, override=args.kb)
    dump_json(kb.pull())
    return 0


def cmd_kb_push(args: argparse.Namespace) -> int:
    config, _ = load_config()
    kb = get_kb_provider(config, override=args.kb)
    dump_json(kb.push(message=args.message or ""))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="A2A Bridge — 跨 AI 工具、跨平台的双方专业嘴替 CLI（零依赖 Python 3）"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="检查消息通道与知识库同步配置状态")
    p_check.add_argument("--channel", default="", help="临时指定通道（manual / feishu）")
    p_check.add_argument("--kb", default="", help="临时指定知识库模式（local / git）")

    p_send = sub.add_parser("send", help="发送标准 A2A 协议包")
    p_send.add_argument("--input", help="输入 JSON 文件路径")
    p_send.add_argument("--stdin", action="store_true", help="从标准输入读取 JSON")
    p_send.add_argument("--channel", default="", help="临时覆盖通道（manual / feishu）")
    p_send.add_argument("--dry-run", action="store_true", help="仅预览输出，不真正发外部请求")

    p_fetch = sub.add_parser("fetch", help="拉取通道内最近的 A2A 协议单子")
    p_fetch.add_argument("--channel", default="", help="临时覆盖通道（manual / feishu）")
    p_fetch.add_argument("--limit", type=int, default=20, help="最多扫描最近条数（默认 20）")
    p_fetch.add_argument("--ticket-id", default="", help="仅拉取指定单号的全部来回记录")
    p_fetch.add_argument("--type", default="", help="按类型过滤（BUG/REQ/CLARIFY/SUPPLEMENT/REPLY）")
    p_fetch.add_argument("--all", action="store_true", help="包含非 A2A 协议的普通消息")

    p_parse = sub.add_parser("parse", help="解析手动粘贴的协议单文本并提取单号")
    p_parse.add_argument("--input", help="粘贴文本文件路径")
    p_parse.add_argument("--stdin", action="store_true", help="从标准输入读取文本")

    p_kbs = sub.add_parser("kb-status", help="查看脱敏知识库（system-map / glossary）状态")
    p_kbs.add_argument("--kb", default="", help="临时覆盖知识库模式（local / git）")

    p_kbi = sub.add_parser("kb-init", help="从模板初始化 system-map.md 与 glossary.md")
    p_kbi.add_argument("--kb", default="", help="临时覆盖知识库模式（local / git）")
    p_kbi.add_argument("--force", action="store_true", help="覆盖已存在的文件")

    p_kbpull = sub.add_parser("kb-pull", help="拉取最新知识库到本地")
    p_kbpull.add_argument("--kb", default="", help="临时覆盖知识库模式（local / git）")

    p_kbpush = sub.add_parser("kb-push", help="推送脱敏知识库到共享源（白名单硬锁）")
    p_kbpush.add_argument("--kb", default="", help="临时覆盖知识库模式（local / git）")
    p_kbpush.add_argument("--message", default="", help="提交说明（git 模式下生效）")

    return parser


def main() -> int:
    setup_utf8_io()
    parser = build_parser()
    args = parser.parse_args()
    handlers = {
        "check": cmd_check,
        "send": cmd_send,
        "fetch": cmd_fetch,
        "parse": cmd_parse,
        "kb-status": cmd_kb_status,
        "kb-init": cmd_kb_init,
        "kb-pull": cmd_kb_pull,
        "kb-push": cmd_kb_push,
    }
    try:
        return handlers[args.command](args)
    except Exception as exc:
        print(
            json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
