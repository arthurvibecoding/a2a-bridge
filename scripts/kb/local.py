#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地目录知识库提供者（local）：零配置默认模式。"""

from pathlib import Path
from typing import Any, Dict

from kb.base import BaseKBProvider


class LocalKBProvider(BaseKBProvider):
    name = "local"

    def kb_dir(self) -> Path:
        custom = self.config.get("KB_LOCAL_DIR", "").strip()
        if custom:
            return Path(custom).expanduser()
        return Path.home() / ".a2a-bridge-kb"

    def status(self) -> Dict[str, Any]:
        paths = self.file_paths()
        return {
            "ok": True,
            "provider": self.name,
            "kb_dir": str(self.kb_dir()),
            "system_map": self._inspect_file(paths["system_map"]),
            "glossary": self._inspect_file(paths["glossary"]),
            "tips": "当前为本地知识库模式（local）。如需在研发与产品电脑间自动同步，可将 KB_PROVIDER 改为 git 并配置独立私有文档仓 KB_GIT_REPO_URL。",
        }

    def pull(self) -> Dict[str, Any]:
        st = self.status()
        st["synced"] = False
        st["message"] = "本地模式无需远程拉取，已直接定位本地知识库文件。"
        return st

    def push(self, message: str = "") -> Dict[str, Any]:
        st = self.status()
        st["pushed"] = False
        st["message"] = "当前为本地知识库模式（local），改动已保存在本地目录；如需自动推送给产品侧，请配置 KB_PROVIDER=git。"
        return st
