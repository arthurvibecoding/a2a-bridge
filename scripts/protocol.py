#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A2A 平台无关交接协议（v1）：规范化、单号生成、锚点解析与通用文本渲染。"""

import datetime
import re
import secrets
from typing import Any, Dict, List, Optional


PROTOCOL_VERSION = "v1"

ANCHOR_PATTERN = re.compile(
    r"\[A2A-PROTOCOL\s+(?P<version>v\d+)\s*\|\s*ID:\s*(?P<ticket_id>[A-Za-z0-9_-]+)\s*\|\s*TYPE:\s*(?P<type>[A-Z]+)\s*\|\s*ROLE:\s*(?P<role>[A-Z]+)\]"
)

TYPE_META: Dict[str, Dict[str, str]] = {
    "BUG": {"label": "问题反馈", "template": "red"},
    "REQ": {"label": "需求提报", "template": "blue"},
    "CLARIFY": {"label": "待补充确认", "template": "orange"},
    "SUPPLEMENT": {"label": "现场补充", "template": "turquoise"},
    "REPLY": {"label": "研发结论", "template": "green"},
}


def generate_ticket_id() -> str:
    now = datetime.datetime.now()
    rand = secrets.token_hex(2).upper()
    return f"A2A-{now.strftime('%m%d')}-{rand}"


def build_anchor(ticket_id: str, msg_type: str, role: str) -> str:
    return f"[A2A-PROTOCOL {PROTOCOL_VERSION} | ID: {ticket_id} | TYPE: {msg_type} | ROLE: {role}]"


def parse_anchor(text: str) -> Optional[Dict[str, str]]:
    match = ANCHOR_PATTERN.search(text)
    if not match:
        return None
    return {
        "version": match.group("version"),
        "ticket_id": match.group("ticket_id"),
        "type": match.group("type"),
        "role": match.group("role"),
    }


def _to_str_list(val: Any) -> List[str]:
    if not val:
        return []
    if isinstance(val, str):
        return [val.strip()] if val.strip() else []
    return [str(x).strip() for x in val if str(x).strip()]


def normalize_envelope(raw: Dict[str, Any], config: Dict[str, str]) -> Dict[str, Any]:
    msg_type = str(raw.get("type", "REQ")).strip().upper()
    if msg_type not in TYPE_META:
        raise ValueError(
            f"不支持的消息类型 type={msg_type}，可选值：{', '.join(TYPE_META.keys())}"
        )

    ticket_id = str(raw.get("ticket_id", "")).strip() or generate_ticket_id()

    default_role = config.get("DEFAULT_ROLE", "").strip().upper()
    role = str(raw.get("sender_role", "")).strip().upper()
    if not role:
        if msg_type in ("CLARIFY", "REPLY"):
            role = "DEV"
        elif default_role in ("PM", "DEV"):
            role = default_role
        else:
            role = "PM"

    sender_name = str(raw.get("sender_name", "")).strip() or config.get("SENDER_NAME", "").strip()
    if not sender_name:
        sender_name = "现场产品" if role == "PM" else "研发团队"

    title = str(raw.get("title", "")).strip()
    if not title:
        raise ValueError("缺少必填字段 title（一句话标题）")

    return {
        "ticket_id": ticket_id,
        "type": msg_type,
        "sender_role": role,
        "sender_name": sender_name,
        "title": title,
        "priority": str(raw.get("priority", "")).strip(),
        "customer": str(raw.get("customer", "")).strip(),
        "summary": str(raw.get("summary", "")).strip(),
        "customer_quote": str(raw.get("customer_quote", "")).strip(),
        "details": _to_str_list(raw.get("details")),
        "suspected_modules": _to_str_list(raw.get("suspected_modules")),
        "questions": _to_str_list(raw.get("questions")),
        "action_items": _to_str_list(raw.get("action_items")),
        "reply_to_message_id": str(raw.get("reply_to_message_id", "")).strip(),
    }


def render_plain_markdown(envelope: Dict[str, Any]) -> str:
    """将标准 A2A 协议包渲染为跨平台通用可读文本（适用于纯粘贴模式或通用聊天软件）。"""
    meta = TYPE_META[envelope["type"]]
    lines: List[str] = [f"【{meta['label']}】{envelope['title']}"]

    meta_parts = [
        f"单号：{envelope['ticket_id']}",
        f"发起方：{envelope['sender_name']} ({envelope['sender_role']})",
    ]
    if envelope["customer"]:
        meta_parts.append(f"客户：{envelope['customer']}")
    if envelope["priority"]:
        meta_parts.append(f"优先级：{envelope['priority']}")
    lines.append(" | ".join(meta_parts))
    lines.append("-" * 40)

    if envelope["summary"]:
        lines.append(f"核心概述：\n{envelope['summary']}")

    if envelope["customer_quote"]:
        lines.append(f"客户原话：\n> {envelope['customer_quote']}")

    if envelope["details"]:
        title = "排查结论与要点：" if envelope["sender_role"] == "DEV" else "关键事实要点："
        body = "\n".join(f"- {item}" for item in envelope["details"])
        lines.append(f"{title}\n{body}")

    if envelope["suspected_modules"]:
        body = "\n".join(f"- {item}" for item in envelope["suspected_modules"])
        lines.append(f"涉及业务模块：\n{body}")

    if envelope["questions"]:
        body = "\n".join(
            f"{idx}. {q}" for idx, q in enumerate(envelope["questions"], start=1)
        )
        lines.append(f"待确认问题（请逐条回复）：\n{body}")

    if envelope["action_items"]:
        title = "建议操作步骤：" if envelope["sender_role"] == "DEV" else "期望协助事项："
        body = "\n".join(
            f"{idx}. {a}" for idx, a in enumerate(envelope["action_items"], start=1)
        )
        lines.append(f"{title}\n{body}")

    lines.append("-" * 40)
    lines.append(
        build_anchor(envelope["ticket_id"], envelope["type"], envelope["sender_role"])
    )
    return "\n\n".join(lines)
