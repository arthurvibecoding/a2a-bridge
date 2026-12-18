#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立私有 Git 文档仓知识库提供者（git）：白名单硬锁，仅同步 system-map.md 与 glossary.md。"""

import subprocess
from pathlib import Path
from typing import Any, Dict, List

from kb.base import ALLOWED_KB_FILES, BaseKBProvider


class GitRepoKBProvider(BaseKBProvider):
    name = "git"

    def kb_dir(self) -> Path:
        custom = self.config.get("KB_GIT_LOCAL_DIR", "").strip()
        if custom:
            return Path(custom).expanduser()
        return Path.home() / ".a2a-bridge-kb-git"

    @property
    def repo_url(self) -> str:
        return self.config.get("KB_GIT_REPO_URL", "").strip()

    @property
    def branch(self) -> str:
        return self.config.get("KB_GIT_BRANCH", "main").strip() or "main"

    def _run_git(self, args: List[str], cwd: Path) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return proc

    def status(self) -> Dict[str, Any]:
        target = self.kb_dir()
        paths = self.file_paths()
        is_cloned = (target / ".git").exists()
        ready = bool(self.repo_url)
        return {
            "ok": True,
            "provider": self.name,
            "ready": ready,
            "repo_url": self.repo_url,
            "branch": self.branch,
            "kb_dir": str(target),
            "cloned": is_cloned,
            "allowed_files": list(ALLOWED_KB_FILES),
            "system_map": self._inspect_file(paths["system_map"]),
            "glossary": self._inspect_file(paths["glossary"]),
            "tips": (
                "独立私有 Git 知识仓配置就绪（安全白名单仅允许同步 system-map.md 与 glossary.md）。"
                if ready
                else "未配置 KB_GIT_REPO_URL，请在 config.env 中填写独立私有文档仓地址。"
            ),
        }

    def pull(self) -> Dict[str, Any]:
        if not self.repo_url:
            raise RuntimeError("未配置 KB_GIT_REPO_URL，无法执行 git 知识库同步。")

        target = self.kb_dir()
        if not (target / ".git").exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            proc = self._run_git(
                ["clone", "-b", self.branch, self.repo_url, str(target)],
                cwd=target.parent,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"克隆知识库仓失败: {(proc.stderr or proc.stdout).strip()}"
                )
            action = "cloned"
        else:
            proc = self._run_git(["pull", "--ff-only", "origin", self.branch], cwd=target)
            if proc.returncode != 0:
                raise RuntimeError(
                    f"拉取最新知识库失败: {(proc.stderr or proc.stdout).strip()}"
                )
            action = "pulled"

        st = self.status()
        st["synced"] = True
        st["action"] = action
        return st

    def push(self, message: str = "") -> Dict[str, Any]:
        if not self.repo_url:
            raise RuntimeError("未配置 KB_GIT_REPO_URL，无法推送知识库。")

        target = self.kb_dir()
        if not (target / ".git").exists():
            raise RuntimeError(
                f"本地知识库仓尚未初始化：{target}，请先运行 kb-pull 拉取仓库。"
            )

        # 安全硬锁：只允许 add 白名单中的脱敏文档，绝不提交任何源码或 .env
        to_add = [fname for fname in ALLOWED_KB_FILES if (target / fname).is_file()]
        if not to_add:
            raise RuntimeError(
                f"在 {target} 中未找到可同步的文件（允许列表：{', '.join(ALLOWED_KB_FILES)}），请先运行 kb-init 或生成地图。"
            )

        add_proc = self._run_git(["add", "--", *to_add], cwd=target)
        if add_proc.returncode != 0:
            raise RuntimeError(f"git add 失败: {(add_proc.stderr or add_proc.stdout).strip()}")

        diff_proc = self._run_git(["diff", "--cached", "--name-only"], cwd=target)
        staged = [line.strip() for line in diff_proc.stdout.splitlines() if line.strip()]
        if not staged:
            st = self.status()
            st["pushed"] = False
            st["message"] = "白名单知识文档无变动，无需推送。"
            return st

        commit_msg = message.strip() or "docs(kb): sync sanitized system-map and glossary"
        commit_proc = self._run_git(["commit", "-m", commit_msg], cwd=target)
        if commit_proc.returncode != 0:
            raise RuntimeError(
                f"git commit 失败: {(commit_proc.stderr or commit_proc.stdout).strip()}"
            )

        push_proc = self._run_git(["push", "origin", self.branch], cwd=target)
        if push_proc.returncode != 0:
            raise RuntimeError(
                f"git push 失败: {(push_proc.stderr or push_proc.stdout).strip()}"
            )

        st = self.status()
        st["pushed"] = True
        st["committed_files"] = staged
        st["commit_message"] = commit_msg
        return st
