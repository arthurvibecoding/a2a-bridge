#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一多级配置加载器（零依赖）。"""

import os
from pathlib import Path
from typing import Dict, List, Tuple


CONFIG_KEYS = [
    "DEFAULT_ROLE",
    "SENDER_NAME",
    "CHANNEL",
    "FEISHU_WEBHOOK_URL",
    "FEISHU_WEBHOOK_SECRET",
    "FEISHU_APP_ID",
    "FEISHU_APP_SECRET",
    "FEISHU_CHAT_ID",
    "KB_PROVIDER",
    "KB_LOCAL_DIR",
    "KB_GIT_REPO_URL",
    "KB_GIT_BRANCH",
    "KB_GIT_LOCAL_DIR",
]


def get_skill_root() -> Path:
    return Path(__file__).resolve().parent.parent


def parse_env_file(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    if not path.is_file():
        return data
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return data

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and (
            (value.startswith('"') and value.endswith('"'))
            or (value.startswith("'") and value.endswith("'"))
        ):
            value = value[1:-1]
        if key:
            data[key] = value
    return data


def load_config() -> Tuple[Dict[str, str], List[str]]:
    """
    配置加载优先级（后者覆盖前者）：
      1. 用户家目录 ~/.a2a-bridge.env
      2. 技能根目录 <skill_root>/config.env
      3. 当前工作目录 ./.a2a-bridge.env
      4. 系统环境变量（仅非空项覆盖）
    """
    skill_root = get_skill_root()
    candidates = [
        Path.home() / ".a2a-bridge.env",
        skill_root / "config.env",
        Path.cwd() / ".a2a-bridge.env",
    ]
    config: Dict[str, str] = {k: "" for k in CONFIG_KEYS}
    loaded_files: List[str] = []

    for candidate in candidates:
        if candidate.is_file():
            loaded_files.append(str(candidate))
            parsed = parse_env_file(candidate)
            for k in CONFIG_KEYS:
                if k in parsed and parsed[k] != "":
                    config[k] = parsed[k]

    for k in CONFIG_KEYS:
        env_val = os.environ.get(k, "").strip()
        if env_val:
            config[k] = env_val

    if not config["CHANNEL"]:
        # 若用户填了飞书配置但忘写 CHANNEL，自动切到 feishu；否则默认 manual 零配置可用
        if config["FEISHU_WEBHOOK_URL"] or (
            config["FEISHU_APP_ID"] and config["FEISHU_APP_SECRET"] and config["FEISHU_CHAT_ID"]
        ):
            config["CHANNEL"] = "feishu"
        else:
            config["CHANNEL"] = "manual"
    else:
        config["CHANNEL"] = config["CHANNEL"].lower()

    if not config["KB_PROVIDER"]:
        config["KB_PROVIDER"] = "git" if config["KB_GIT_REPO_URL"] else "local"
    else:
        config["KB_PROVIDER"] = config["KB_PROVIDER"].lower()

    if not config["KB_GIT_BRANCH"]:
        config["KB_GIT_BRANCH"] = "main"

    return config, loaded_files
