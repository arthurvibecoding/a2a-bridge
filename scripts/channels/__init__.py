#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可插拔消息通道注册工厂。新增钉钉/企微/Slack 只需在此注册适配器类。"""

from typing import Dict, Type

from channels.base import BaseChannel
from channels.feishu import FeishuChannel
from channels.manual import ManualChannel


CHANNEL_REGISTRY: Dict[str, Type[BaseChannel]] = {
    "manual": ManualChannel,
    "feishu": FeishuChannel,
}


def get_channel(config: Dict[str, str], override: str = "") -> BaseChannel:
    name = (override or config.get("CHANNEL") or "manual").strip().lower()
    cls = CHANNEL_REGISTRY.get(name)
    if not cls:
        supported = ", ".join(sorted(CHANNEL_REGISTRY.keys()))
        raise ValueError(f"不支持的通道 CHANNEL={name}，当前已内置：{supported}")
    return cls(config)
