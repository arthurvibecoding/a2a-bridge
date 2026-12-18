#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""飞书通道适配器（feishu）：支持 30 秒 Webhook 发卡片 + 进阶自建应用自动拉单与话题回复。"""

import base64
import datetime
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from channels.base import BaseChannel
from protocol import TYPE_META, build_anchor, parse_anchor


def _compute_webhook_sign(timestamp: str, secret: str) -> str:
    string_to_sign = f"{timestamp}\n{secret}"
    hmac_code = hmac.new(
        string_to_sign.encode("utf-8"), digestmod=hashlib.sha256
    ).digest()
    return base64.b64encode(hmac_code).decode("utf-8")


def _http_json_request(
    url: str,
    method: str = "GET",
    payload: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 20,
) -> Dict[str, Any]:
    req_headers = {"Content-Type": "application/json; charset=utf-8"}
    if headers:
        req_headers.update(headers)
    body = (
        json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if payload is not None
        else None
    )
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"飞书接口 HTTP {exc.code}: {err_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"飞书网络请求失败: {exc.reason}") from exc


def _extract_text_from_feishu_content(msg_type: str, content_str: str) -> str:
    try:
        obj = json.loads(content_str)
    except Exception:
        return content_str

    if msg_type == "text":
        return str(obj.get("text", ""))

    collected: List[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key in ("title", "text", "content"):
                val = node.get(key)
                if isinstance(val, str) and val.strip():
                    collected.append(val.strip())
            for key, val in node.items():
                if key not in ("title", "text", "content") or not isinstance(val, str):
                    walk(val)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(obj)
    deduped: List[str] = []
    for line in collected:
        if not deduped or deduped[-1] != line:
            deduped.append(line)
    return "\n".join(deduped)


class FeishuChannel(BaseChannel):
    name = "feishu"

    @property
    def _has_webhook(self) -> bool:
        return bool(self.config.get("FEISHU_WEBHOOK_URL"))

    @property
    def _has_app(self) -> bool:
        return bool(
            self.config.get("FEISHU_APP_ID")
            and self.config.get("FEISHU_APP_SECRET")
            and self.config.get("FEISHU_CHAT_ID")
        )

    def _get_tenant_token(self) -> str:
        url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
        resp = _http_json_request(
            url,
            method="POST",
            payload={
                "app_id": self.config["FEISHU_APP_ID"],
                "app_secret": self.config["FEISHU_APP_SECRET"],
            },
        )
        if resp.get("code") != 0 or not resp.get("tenant_access_token"):
            raise RuntimeError(
                f"获取飞书 tenant_access_token 失败: {json.dumps(resp, ensure_ascii=False)}"
            )
        return resp["tenant_access_token"]

    def _build_card(self, envelope: Dict[str, Any]) -> Dict[str, Any]:
        meta = TYPE_META[envelope["type"]]
        header_title = f"【{meta['label']}】{envelope['title']}"

        meta_parts = [
            f"**单号**：`{envelope['ticket_id']}`",
            f"**发起方**：{envelope['sender_name']} ({envelope['sender_role']})",
        ]
        if envelope["customer"]:
            meta_parts.append(f"**客户**：{envelope['customer']}")
        if envelope["priority"]:
            meta_parts.append(f"**优先级**：{envelope['priority']}")

        elements: List[Dict[str, Any]] = [
            {"tag": "markdown", "content": "  |  ".join(meta_parts)},
            {"tag": "hr"},
        ]

        if envelope["summary"]:
            elements.append(
                {"tag": "markdown", "content": f"**核心概述**\n{envelope['summary']}"}
            )

        if envelope["customer_quote"]:
            elements.append(
                {
                    "tag": "markdown",
                    "content": f"**客户原话**\n> {envelope['customer_quote']}",
                }
            )

        if envelope["details"]:
            label = "核查结论与要点" if envelope["sender_role"] == "DEV" else "关键事实要点"
            lines = "\n".join(f"- {item}" for item in envelope["details"])
            elements.append({"tag": "markdown", "content": f"**{label}**\n{lines}"})

        if envelope["suspected_modules"]:
            lines = "\n".join(f"- `{item}`" for item in envelope["suspected_modules"])
            elements.append(
                {"tag": "markdown", "content": f"**涉及业务模块**\n{lines}"}
            )

        if envelope["questions"]:
            lines = "\n".join(
                f"{idx}. {q}" for idx, q in enumerate(envelope["questions"], start=1)
            )
            elements.append(
                {"tag": "markdown", "content": f"**待确认问题（请逐条回复）**\n{lines}"}
            )

        if envelope["action_items"]:
            label = "建议操作步骤" if envelope["sender_role"] == "DEV" else "期望协助事项"
            lines = "\n".join(
                f"{idx}. {a}" for idx, a in enumerate(envelope["action_items"], start=1)
            )
            elements.append({"tag": "markdown", "content": f"**{label}**\n{lines}"})

        anchor = build_anchor(
            envelope["ticket_id"], envelope["type"], envelope["sender_role"]
        )
        elements.append({"tag": "hr"})
        elements.append(
            {
                "tag": "note",
                "elements": [{"tag": "plain_text", "content": anchor}],
            }
        )

        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": header_title},
                "template": meta["template"],
            },
            "elements": elements,
        }

    def check(self) -> Dict[str, Any]:
        ready = self._has_webhook or self._has_app
        return {
            "channel": self.name,
            "ready": ready,
            "webhook_ready": self._has_webhook,
            "webhook_signed": bool(self.config.get("FEISHU_WEBHOOK_SECRET")),
            "app_mode_ready": self._has_app,
            "capabilities": {
                "send": ready,
                "auto_fetch": self._has_app,
                "thread_reply": self._has_app,
            },
            "tips": (
                "飞书通道就绪！"
                if ready
                else "未检测到飞书配置：请在 config.env 中填入 FEISHU_WEBHOOK_URL（30秒搞定），或临时改用 CHANNEL=manual 纯粘贴模式。"
            ),
        }

    def send(self, envelope: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
        card = self._build_card(envelope)
        anchor = build_anchor(
            envelope["ticket_id"], envelope["type"], envelope["sender_role"]
        )
        if dry_run:
            return {
                "ok": True,
                "channel": self.name,
                "dry_run": True,
                "ticket_id": envelope["ticket_id"],
                "anchor": anchor,
                "card": card,
            }

        reply_id = envelope.get("reply_to_message_id", "")
        if reply_id and self._has_app:
            mode = "app"
        elif self._has_webhook:
            mode = "webhook"
        elif self._has_app:
            mode = "app"
        else:
            raise RuntimeError(
                "飞书通道未配置！请先填入 FEISHU_WEBHOOK_URL，或把 CHANNEL 设为 manual 使用纯粘贴模式。"
            )

        if mode == "webhook":
            body: Dict[str, Any] = {"msg_type": "interactive", "card": card}
            secret = self.config.get("FEISHU_WEBHOOK_SECRET", "")
            if secret:
                ts = str(int(time.time()))
                body["timestamp"] = ts
                body["sign"] = _compute_webhook_sign(ts, secret)
            resp = _http_json_request(
                self.config["FEISHU_WEBHOOK_URL"], method="POST", payload=body
            )
            code = resp.get("code", resp.get("StatusCode", 0))
            if code != 0:
                raise RuntimeError(
                    f"飞书 Webhook 发送失败: {json.dumps(resp, ensure_ascii=False)}"
                )
            message_id = ""
        else:
            token = self._get_tenant_token()
            headers = {"Authorization": f"Bearer {token}"}
            card_str = json.dumps(card, ensure_ascii=False)
            if reply_id:
                url = f"https://open.feishu.cn/open-apis/im/v1/messages/{urllib.parse.quote(reply_id)}/reply"
                body = {"msg_type": "interactive", "content": card_str}
            else:
                url = "https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=chat_id"
                body = {
                    "receive_id": self.config["FEISHU_CHAT_ID"],
                    "msg_type": "interactive",
                    "content": card_str,
                }
            resp = _http_json_request(url, method="POST", payload=body, headers=headers)
            if resp.get("code") != 0:
                raise RuntimeError(
                    f"飞书自建应用发送失败: {json.dumps(resp, ensure_ascii=False)}"
                )
            message_id = resp.get("data", {}).get("message_id", "")

        return {
            "ok": True,
            "channel": self.name,
            "mode": mode,
            "ticket_id": envelope["ticket_id"],
            "message_id": message_id,
            "anchor": anchor,
        }

    def fetch(
        self,
        limit: int = 20,
        ticket_id: str = "",
        msg_type: str = "",
        include_all: bool = False,
    ) -> Dict[str, Any]:
        if not self._has_app:
            return {
                "ok": False,
                "channel": self.name,
                "reason": "APP_NOT_CONFIGURED",
                "message": "当前飞书通道为 Webhook 极简模式，暂未配置自建应用拉取权限。直接从飞书群复制卡片文字粘贴给 AI 即可立即分析；如需自动拉取，请在 config.env 中补齐 FEISHU_APP_ID、FEISHU_APP_SECRET、FEISHU_CHAT_ID。",
            }

        token = self._get_tenant_token()
        page_size = max(1, min(limit, 50))
        query = urllib.parse.urlencode(
            {
                "container_id_type": "chat",
                "container_id": self.config["FEISHU_CHAT_ID"],
                "sort_type": "ByCreateTimeDesc",
                "page_size": str(page_size),
            }
        )
        url = f"https://open.feishu.cn/open-apis/im/v1/messages?{query}"
        resp = _http_json_request(
            url, method="GET", headers={"Authorization": f"Bearer {token}"}
        )
        if resp.get("code") != 0:
            raise RuntimeError(
                f"拉取飞书群消息失败: {json.dumps(resp, ensure_ascii=False)}"
            )

        items = resp.get("data", {}).get("items", [])
        records: List[Dict[str, Any]] = []
        for item in items:
            mtype = item.get("msg_type", "")
            content_str = item.get("body", {}).get("content", "")
            text = _extract_text_from_feishu_content(mtype, content_str)
            anchor = parse_anchor(text)

            if not include_all and not anchor:
                continue
            if ticket_id and (not anchor or anchor["ticket_id"] != ticket_id):
                continue
            if msg_type and (not anchor or anchor["type"] != msg_type.upper()):
                continue

            create_ms = int(item.get("create_time", "0") or "0")
            create_dt = (
                datetime.datetime.fromtimestamp(create_ms / 1000.0).strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
                if create_ms
                else ""
            )
            records.append(
                {
                    "message_id": item.get("message_id", ""),
                    "parent_id": item.get("parent_id", ""),
                    "create_time": create_dt,
                    "protocol": anchor,
                    "text": text,
                }
            )

        if ticket_id:
            records.reverse()

        return {
            "ok": True,
            "channel": self.name,
            "count": len(records),
            "ticket_id_filter": ticket_id,
            "records": records,
        }
