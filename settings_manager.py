#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
配置管理器模块
================

本模块实现配置文件的读取、写入和管理功能：
1. 读取 YAML 配置文件
2. 提供配置的增删改查接口
3. 支持配置热更新
4. 提供默认配置

作者：学生开发团队
版本：1.0.0
"""

import os
import yaml
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
from copy import deepcopy

logger = logging.getLogger(__name__)

# 默认配置文件路径
DEFAULT_CONFIG_PATH = "settings.yaml"


class SettingsManager:
    """
    配置管理器

    提供配置文件的读取、写入和管理功能。
    支持热更新和默认配置回退。
    """

    def __init__(self, config_path: str = DEFAULT_CONFIG_PATH):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self._config: Dict[str, Any] = {}
        self._default_config = self._get_default_config()
        self.load()

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "llm": {
                "provider": "siliconflow",
                "openai": {
                    "api_key": "",
                    "base_url": "https://api.openai.com/v1",
                    "model": "gpt-3.5-turbo",
                    "temperature": 0.7,
                    "max_tokens": 2000
                },
                "qwen": {
                    "api_key": "",
                    "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
                    "model": "qwen-turbo",
                    "temperature": 0.7,
                    "max_tokens": 2000
                },
                "ollama": {
                    "base_url": "http://localhost:11434",
                    "model": "qwen2:7b",
                    "temperature": 0.7
                },
                "zhipu": {
                    "api_key": "",
                    "base_url": "https://open.bigmodel.cn/api/paas/v4",
                    "model": "glm-4-flash",
                    "temperature": 0.7
                },
                "siliconflow": {
                    "api_key": "",
                    "base_url": "https://api.siliconflow.cn/v1",
                    "model": "Qwen/Qwen2.5-7B-Instruct",
                    "temperature": 0.7,
                    "max_tokens": 2000
                }
            },
            "translate": {
                "provider": "baidu",
                "baidu": {
                    "app_id": "",
                    "secret_key": "",
                    "api_url": "https://fanyi-api.baidu.com/api/trans/vip/translate"
                },
                "youdao": {
                    "app_key": "",
                    "app_secret": "",
                    "api_url": "https://openapi.youdao.com/api"
                },
                "llm": {
                    "enabled": True
                }
            },
            "paper_search": {
                "provider": "semantic_scholar",
                "semantic_scholar": {
                    "api_url": "https://api.semanticscholar.org/graph/v1",
                    "api_key": ""
                },
                "arxiv": {
                    "api_url": "http://export.arxiv.org/api/query"
                },
                "crossref": {
                    "api_url": "https://api.crossref.org/works",
                    "email": ""
                }
            },
            "repo": {
                "github": {
                    "token": ""
                },
                "gitee": {
                    "token": ""
                },
                "gitlab": {
                    "url": "https://gitlab.com",
                    "token": ""
                },
                "local": {
                    "work_dir": "repos",
                    "user_name": "",
                    "user_email": ""
                }
            },
            "code_analysis": {
                "complexity_threshold": 20,
                "max_function_lines": 100,
                "max_file_lines": 500,
                "exclude_dirs": [
                    "__pycache__", "node_modules", ".git",
                    "venv", "env", ".idea", ".vscode", "dist", "build"
                ]
            },
            "code_execution": {
                "timeout": 30,
                "max_output_length": 10000,
                "allowed_modules": [
                    "math", "random", "statistics", "datetime",
                    "json", "collections", "itertools", "functools",
                    "re", "string", "numpy", "pandas"
                ]
            },
            "file_processing": {
                "upload_dir": "uploads",
                "export_dir": "exports",
                "max_file_size_mb": 50,
                "allowed_extensions": [
                    "pdf", "xlsx", "xls", "csv", "docx", "doc",
                    "txt", "py", "js", "ts", "java", "go", "rs", "c", "cpp", "h"
                ]
            },
            "ui": {
                "page_title": "智能Agent平台 V4.0",
                "page_icon": "🤖",
                "theme": "light",
                "show_debug_info": False,
                "max_history_display": 20
            },
            "system": {
                "log_level": "INFO",
                "log_dir": "logs",
                "enable_cache": True,
                "cache_ttl_seconds": 3600
            }
        }

    def load(self) -> bool:
        """
        加载配置文件

        Returns:
            是否加载成功
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded_config = yaml.safe_load(f) or {}
                # 合并默认配置和加载的配置
                self._config = self._merge_config(self._default_config, loaded_config)
                logger.info(f"配置文件加载成功: {self.config_path}")
                return True
            else:
                logger.warning(f"配置文件不存在，使用默认配置: {self.config_path}")
                self._config = deepcopy(self._default_config)
                # 创建默认配置文件
                self.save()
                return True
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            self._config = deepcopy(self._default_config)
            return False

    def _merge_config(self, default: Dict, loaded: Dict) -> Dict:
        """
        递归合并配置，loaded 的值优先

        Args:
            default: 默认配置
            loaded: 加载的配置

        Returns:
            合并后的配置
        """
        result = deepcopy(default)
        for key, value in loaded.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result

    def save(self) -> bool:
        """
        保存配置到文件

        Returns:
            是否保存成功
        """
        try:
            # 确保目录存在
            config_dir = os.path.dirname(self.config_path)
            if config_dir:
                os.makedirs(config_dir, exist_ok=True)

            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(
                    self._config,
                    f,
                    default_flow_style=False,
                    allow_unicode=True,
                    sort_keys=False
                )
            logger.info(f"配置文件保存成功: {self.config_path}")
            return True
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值，支持点号分隔的路径

        Args:
            key: 配置键，如 "llm.provider" 或 "repo.github.token"
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split('.')
        value = self._config
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

    def set(self, key: str, value: Any) -> bool:
        """
        设置配置值，支持点号分隔的路径

        Args:
            key: 配置键
            value: 配置值

        Returns:
            是否设置成功
        """
        keys = key.split('.')
        config = self._config
        try:
            for k in keys[:-1]:
                if k not in config:
                    config[k] = {}
                config = config[k]
            config[keys[-1]] = value
            return True
        except Exception as e:
            logger.error(f"设置配置失败: {key} = {value}, 错误: {e}")
            return False

    def get_section(self, section: str) -> Dict[str, Any]:
        """
        获取配置的某个部分

        Args:
            section: 部分名称，如 "llm", "repo", "translate"

        Returns:
            该部分的配置字典
        """
        return deepcopy(self._config.get(section, {}))

    def set_section(self, section: str, config: Dict[str, Any]) -> bool:
        """
        设置配置的某个部分

        Args:
            section: 部分名称
            config: 配置字典

        Returns:
            是否设置成功
        """
        try:
            self._config[section] = config
            return True
        except Exception as e:
            logger.error(f"设置配置部分失败: {section}, 错误: {e}")
            return False

    def get_all(self) -> Dict[str, Any]:
        """
        获取所有配置

        Returns:
            完整配置字典
        """
        return deepcopy(self._config)

    def reset_to_default(self, section: str = None) -> bool:
        """
        重置配置为默认值

        Args:
            section: 要重置的部分，None 表示重置全部

        Returns:
            是否重置成功
        """
        try:
            if section:
                if section in self._default_config:
                    self._config[section] = deepcopy(self._default_config[section])
            else:
                self._config = deepcopy(self._default_config)
            return True
        except Exception as e:
            logger.error(f"重置配置失败: {e}")
            return False

    def reload(self) -> bool:
        """
        重新加载配置文件

        Returns:
            是否重新加载成功
        """
        return self.load()

    # ==================== 便捷访问方法 ====================

    def get_llm_config(self) -> Dict[str, Any]:
        """获取当前 LLM 配置"""
        provider = self.get("llm.provider", "siliconflow")
        return {
            "provider": provider,
            "config": self.get(f"llm.{provider}", {})
        }

    def get_repo_config(self, provider: str = None) -> Dict[str, Any]:
        """获取仓库配置"""
        if provider:
            return self.get(f"repo.{provider}", {})
        return self.get_section("repo")

    def get_translate_config(self) -> Dict[str, Any]:
        """获取翻译配置"""
        provider = self.get("translate.provider", "baidu")
        return {
            "provider": provider,
            "config": self.get(f"translate.{provider}", {})
        }

    def get_paper_search_config(self) -> Dict[str, Any]:
        """获取文献搜索配置"""
        provider = self.get("paper_search.provider", "semantic_scholar")
        return {
            "provider": provider,
            "config": self.get(f"paper_search.{provider}", {})
        }

    # ==================== 配置验证方法 ====================

    def validate_llm_config(self) -> Dict[str, Any]:
        """
        验证 LLM 配置是否完整

        Returns:
            验证结果
        """
        provider = self.get("llm.provider", "siliconflow")
        config = self.get(f"llm.{provider}", {})

        issues = []

        if provider in ["openai", "qwen", "zhipu", "siliconflow"]:
            if not config.get("api_key"):
                issues.append(f"{provider} API Key 未配置")

        if provider == "ollama":
            if not config.get("base_url"):
                issues.append("Ollama base_url 未配置")

        return {
            "valid": len(issues) == 0,
            "provider": provider,
            "issues": issues
        }

    def validate_repo_config(self, provider: str) -> Dict[str, Any]:
        """
        验证仓库配置是否完整

        Args:
            provider: 仓库提供商

        Returns:
            验证结果
        """
        config = self.get(f"repo.{provider}", {})
        issues = []

        if provider in ["github", "gitee", "gitlab"]:
            if not config.get("token"):
                issues.append(f"{provider} Token 未配置")

        if provider == "gitlab":
            if not config.get("url"):
                issues.append("GitLab URL 未配置")

        return {
            "valid": len(issues) == 0,
            "provider": provider,
            "issues": issues
        }

    def get_config_status(self) -> Dict[str, Any]:
        """
        获取所有配置的状态摘要

        Returns:
            配置状态摘要
        """
        llm_validation = self.validate_llm_config()
        github_validation = self.validate_repo_config("github")
        gitee_validation = self.validate_repo_config("gitee")
        gitlab_validation = self.validate_repo_config("gitlab")

        return {
            "llm": {
                "provider": llm_validation["provider"],
                "configured": llm_validation["valid"],
                "issues": llm_validation["issues"]
            },
            "repo": {
                "github": {
                    "configured": github_validation["valid"],
                    "issues": github_validation["issues"]
                },
                "gitee": {
                    "configured": gitee_validation["valid"],
                    "issues": gitee_validation["issues"]
                },
                "gitlab": {
                    "configured": gitlab_validation["valid"],
                    "issues": gitlab_validation["issues"]
                }
            },
            "translate": {
                "provider": self.get("translate.provider", "baidu")
            },
            "paper_search": {
                "provider": self.get("paper_search.provider", "semantic_scholar")
            }
        }


# ==================== 全局实例 ====================

_settings_manager: Optional[SettingsManager] = None


def get_settings_manager(config_path: str = DEFAULT_CONFIG_PATH) -> SettingsManager:
    """
    获取全局配置管理器实例

    Args:
        config_path: 配置文件路径

    Returns:
        配置管理器实例
    """
    global _settings_manager
    if _settings_manager is None:
        _settings_manager = SettingsManager(config_path)
    return _settings_manager


def reload_settings() -> bool:
    """重新加载配置"""
    global _settings_manager
    if _settings_manager:
        return _settings_manager.reload()
    return False


# ==================== 测试代码 ====================

if __name__ == "__main__":
    # 测试配置管理器
    manager = get_settings_manager()

    print("=" * 50)
    print("配置管理器测试")
    print("=" * 50)

    # 获取配置
    print(f"\nLLM Provider: {manager.get('llm.provider')}")
    print(f"SiliconFlow API Key 配置状态: {'已配置' if manager.get('llm.siliconflow.api_key') else '未配置'}")
    print(f"GitHub Token 配置状态: {'已配置' if manager.get('repo.github.token') else '未配置'}")

    # 获取配置状态
    status = manager.get_config_status()
    print(f"\n配置状态摘要:")
    print(f"  LLM: {status['llm']['provider']} - {'已配置' if status['llm']['configured'] else '未配置'}")
    print(f"  GitHub: {'已配置' if status['repo']['github']['configured'] else '未配置'}")
    print(f"  Gitee: {'已配置' if status['repo']['gitee']['configured'] else '未配置'}")
    print(f"  GitLab: {'已配置' if status['repo']['gitlab']['configured'] else '未配置'}")
