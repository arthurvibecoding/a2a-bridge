#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可插拔知识库同步注册工厂。后续可扩展飞书文档（feishu_doc）、Notion 等提供者。"""

from typing import Dict, Type

from kb.base import BaseKBProvider
from kb.git_repo import GitRepoKBProvider
from kb.local import LocalKBProvider


KB_REGISTRY: Dict[str, Type[BaseKBProvider]] = {
    "local": LocalKBProvider,
    "git": GitRepoKBProvider,
}


def get_kb_provider(config: Dict[str, str], override: str = "") -> BaseKBProvider:
    name = (override or config.get("KB_PROVIDER") or "local").strip().lower()
    cls = KB_REGISTRY.get(name)
    if not cls:
        supported = ", ".join(sorted(KB_REGISTRY.keys()))
        raise ValueError(f"不支持的知识库同步模式 KB_PROVIDER={name}，当前已内置：{supported}")
    return cls(config)
