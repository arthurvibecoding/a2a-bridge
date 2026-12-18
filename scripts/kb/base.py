#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可插拔轻量知识库同步抽象基类（仅托管脱敏 system-map.md 与 glossary.md）。"""

import datetime
import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict

from config_loader import get_skill_root


ALLOWED_KB_FILES = ("system-map.md", "glossary.md")


class BaseKBProvider(ABC):
    name: str = "base"

    def __init__(self, config: Dict[str, str]) -> None:
        self.config = config

    @abstractmethod
    def kb_dir(self) -> Path:
        """返回本地知识库目录路径。"""

    def file_paths(self) -> Dict[str, Path]:
        base = self.kb_dir()
        return {
            "system_map": base / "system-map.md",
            "glossary": base / "glossary.md",
        }

    def _inspect_file(self, path: Path) -> Dict[str, Any]:
        if not path.is_file():
            return {"exists": False, "path": str(path), "chars": 0, "updated_at": ""}
        content = path.read_text(encoding="utf-8", errors="replace")
        mtime = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        return {
            "exists": True,
            "path": str(path),
            "chars": len(content),
            "updated_at": mtime,
        }

    def init_templates(self, force: bool = False) -> Dict[str, Any]:
        target_dir = self.kb_dir()
        target_dir.mkdir(parents=True, exist_ok=True)
        refs = get_skill_root() / "references"
        mapping = {
            "system-map.md": refs / "system-map.example.md",
            "glossary.md": refs / "glossary.example.md",
        }
        created = []
        skipped = []
        for dst_name, src_path in mapping.items():
            dst_path = target_dir / dst_name
            if dst_path.exists() and not force:
                skipped.append(str(dst_path))
            elif src_path.is_file():
                shutil.copyfile(src_path, dst_path)
                created.append(str(dst_path))
        return {
            "ok": True,
            "provider": self.name,
            "kb_dir": str(target_dir),
            "created": created,
            "skipped": skipped,
        }

    @abstractmethod
    def status(self) -> Dict[str, Any]:
        """返回知识库配置与文件状态。"""

    @abstractmethod
    def pull(self) -> Dict[str, Any]:
        """拉取最新知识库文件到本地并返回路径与状态。"""

    @abstractmethod
    def push(self, message: str = "") -> Dict[str, Any]:
        """推送更新后的脱敏知识库文件到共享源。"""
