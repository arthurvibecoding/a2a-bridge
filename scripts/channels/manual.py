#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""纯粘贴零配置通道适配器（manual）：不绑定任何聊天软件，微信/钉钉/企微/飞书/Slack 通用。"""

from typing import Any, Dict

from channels.base import BaseChannel
from protocol import build_anchor, render_plain_markdown


class ManualChannel(BaseChannel):
    name = "manual"

    def check(self) -> Dict[str, Any]:
        return {
            "channel": self.name,
            "ready": True,
            "capabilities": {
                "send": True,
                "auto_fetch": False,
                "thread_reply": False,
            },
            "tips": "当前为纯粘贴零配置模式（manual）：发送时会生成排版清晰的标准协议文本块，直接复制到任意聊天软件即可；接收侧直接粘贴消息给 AI 分析。",
        }

    def send(self, envelope: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
        rendered = render_plain_markdown(envelope)
        anchor = build_anchor(
            envelope["ticket_id"], envelope["type"], envelope["sender_role"]
        )
        return {
            "ok": True,
            "channel": self.name,
            "dry_run": dry_run,
            "ticket_id": envelope["ticket_id"],
            "anchor": anchor,
            "rendered_text": rendered,
            "tips": "请将上方 rendered_text 复制发送到任意沟通群（飞书/钉钉/企微/微信/Slack 均可）。",
        }

    def fetch(
        self,
        limit: int = 20,
        ticket_id: str = "",
        msg_type: str = "",
        include_all: bool = False,
    ) -> Dict[str, Any]:
        return {
            "ok": False,
            "channel": self.name,
            "reason": "MANUAL_MODE_NO_AUTO_FETCH",
            "message": "当前为纯粘贴零配置模式（manual），不支持自动拉群消息。请直接从聊天软件复制对方发来的单子文本粘贴给 AI 即可立即分析。",
        }
