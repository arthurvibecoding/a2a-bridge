#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可插拔消息通道适配器抽象基类。"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseChannel(ABC):
    name: str = "base"

    def __init__(self, config: Dict[str, str]) -> None:
        self.config = config

    @abstractmethod
    def check(self) -> Dict[str, Any]:
        """检查当前通道的配置状态与支持的能力。"""

    @abstractmethod
    def send(self, envelope: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
        """将标准 A2A 协议包渲染并发送到目标通道。"""

    @abstractmethod
    def fetch(
        self,
        limit: int = 20,
        ticket_id: str = "",
        msg_type: str = "",
        include_all: bool = False,
    ) -> Dict[str, Any]:
        """从目标通道拉取并过滤 A2A 协议包。"""
