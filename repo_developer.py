#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
代码仓库开发工具
================

本模块实现完整的代码仓库开发功能：
- 连接 GitHub/Gitee/GitLab 仓库
- 获取项目及其分支
- 代码分析和优化
- 代码修改和生成
- 创建 PR/MR 提交

作者：学生开发团队
版本：1.0.0
"""

import os
import re
import json
import shutil
import logging
import tempfile
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class RepoDeveloperTool:
    """
    代码仓库开发工具

    提供完整的代码仓库开发能力：
    1. 仓库连接和管理
    2. 代码分析和审查
    3. 代码优化和修改
    4. 分支管理和PR创建
    """

    def __init__(self):
        """初始化代码仓库开发工具"""
        self.name = "repo_developer_tool"
        self.description = "代码仓库开发工具，支持连接GitHub/Gitee/GitLab，实现代码分析、优化、修改和PR/MR创建"
        self.supported_actions = [
            "connect",           # 连接仓库
            "list_repos",        # 列出仓库
            "get_repo_info",     # 获取仓库信息
            "list_branches",     # 列出分支
            "clone",             # 克隆仓库
            "analyze",           # 分析代码
            "review",            # 代码审查
            "optimize",          # 代码优化
            "modify",            # 修改代码
            "commit",            # 提交更改
            "push",              # 推送更改
            "create_pr",         # 创建PR/MR
            "full_dev_flow"      # 完整开发流程
        ]

        self._repo_service = None
        self._code_analyzer = None
        self._llm_service = None
        self._work_dir = None
        self._current_repo = None

    def _get_repo_service(self):
        """获取仓库服务实例"""
        if self._repo_service is None:
            try:
                from repo_service import get_repo_service
                self._repo_service = get_repo_service()
            except ImportError:
                logger.error("仓库服务模块未找到")
        return self._repo_service

    def _get_code_analyzer(self):
        """获取代码分析服务实例"""
        if self._code_analyzer is None:
            try:
                from code_analyzer import get_code_analyzer
                self._code_analyzer = get_code_analyzer()
            except ImportError:
                logger.error("代码分析服务模块未找到")
        return self._code_analyzer

    def _get_llm_service(self):
        """获取LLM服务实例"""
        if self._llm_service is None:
            try:
                from llm_client import get_llm_service
                self._llm_service = get_llm_service()
            except ImportError:
                logger.warning("LLM服务模块未找到")
        return self._llm_service

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行仓库开发操作

        Args:
            params: 参数字典，包含:
                - action: 操作类型
                - 其他操作相关参数

        Returns:
            执行结果字典
        """
        action = params.get("action", "get_repo_info")

        logger.info(f"RepoDeveloperTool 执行操作: {action}")

        try:
            if action == "connect":
                return self._connect_repo(params)
            elif action == "list_repos":
                return self._list_repos(params)
            elif action == "get_repo_info":
                return self._get_repo_info(params)
            elif action == "list_branches":
                return self._list_branches(params)
            elif action == "clone":
                return self._clone_repo(params)
            elif action == "analyze":
                return self._analyze_code(params)
            elif action == "review":
                return self._review_code(params)
            elif action == "optimize":
                return self._optimize_code(params)
            elif action == "modify":
                return self._modify_code(params)
            elif action == "commit":
                return self._commit_changes(params)
            elif action == "push":
                return self._push_changes(params)
            elif action == "create_pr":
                return self._create_pr(params)
            elif action == "full_dev_flow":
                return self._full_dev_flow(params)
            else:
                return {
                    "success": False,
                    "error": f"不支持的操作类型: {action}",
                    "data": None
                }

        except Exception as e:
            logger.error(f"RepoDeveloperTool 执行出错: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "data": None
            }

    def _connect_repo(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        连接仓库（配置认证信息）

        Args:
            params:
                - provider: 提供商 (github/gitee/gitlab)
                - token: 访问令牌
                - base_url: GitLab URL（可选）
        """
        provider = params.get("provider", "github")
        token = params.get("token", "")
        base_url = params.get("base_url")

        if not token:
            return {
                "success": False,
                "error": "请提供访问令牌",
                "data": None
            }

        repo_service = self._get_repo_service()
        if not repo_service:
            return {"success": False, "error": "仓库服务不可用", "data": None}

        repo_service.set_provider(provider, token, base_url)

        # 验证连接
        repo_provider = repo_service.get_provider(provider)
        if repo_provider:
            user_info = repo_provider.get_user_info()
            if user_info.get("success"):
                return {
                    "success": True,
                    "message": f"成功连接到 {provider}",
                    "data": {
                        "provider": provider,
                        "user": user_info.get("data")
                    }
                }

        return {
            "success": False,
            "error": f"连接 {provider} 失败，请检查令牌是否有效",
            "data": None
        }

    def _list_repos(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """列出用户仓库"""
        provider = params.get("provider", "github")
        page = params.get("page", 1)
        per_page = params.get("per_page", 30)

        repo_service = self._get_repo_service()
        if not repo_service:
            return {"success": False, "error": "仓库服务不可用", "data": None}

        repo_provider = repo_service.get_provider(provider)
        if not repo_provider:
            return {"success": False, "error": f"未配置 {provider} 提供商", "data": None}

        repos = repo_provider.list_repos(page, per_page)

        return {
            "success": True,
            "message": f"获取到 {len(repos)} 个仓库",
            "data": {
                "repos": [
                    {
                        "name": r.name,
                        "full_name": r.full_name,
                        "description": r.description,
                        "language": r.language,
                        "stars": r.stars,
                        "private": r.private,
                        "html_url": r.html_url
                    }
                    for r in repos
                ],
                "total": len(repos)
            }
        }

    def _get_repo_info(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """获取仓库信息"""
        url = params.get("url", params.get("repo_url", ""))

        if not url:
            return {"success": False, "error": "请提供仓库URL", "data": None}

        repo_service = self._get_repo_service()
        if not repo_service:
            return {"success": False, "error": "仓库服务不可用", "data": None}

        return repo_service.get_repo_info(url)

    def _list_branches(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """列出仓库分支"""
        url = params.get("url", params.get("repo_url", ""))

        if not url:
            return {"success": False, "error": "请提供仓库URL", "data": None}

        repo_service = self._get_repo_service()
        if not repo_service:
            return {"success": False, "error": "仓库服务不可用", "data": None}

        return repo_service.list_branches(url)

    def _clone_repo(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """克隆仓库"""
        url = params.get("url", params.get("repo_url", ""))
        branch = params.get("branch")
        depth = params.get("depth")

        if not url:
            return {"success": False, "error": "请提供仓库URL", "data": None}

        repo_service = self._get_repo_service()
        if not repo_service:
            return {"success": False, "error": "仓库服务不可用", "data": None}

        result = repo_service.local_git.clone(url, branch, depth)

        if result.get("success"):
            self._current_repo = result["data"]["path"]
            self._work_dir = result["data"]["path"]

        return result

    def _analyze_code(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """分析代码"""
        path = params.get("path", self._current_repo)
        file_path = params.get("file_path")
        recursive = params.get("recursive", True)

        if not path and not file_path:
            return {"success": False, "error": "请提供代码路径", "data": None}

        analyzer = self._get_code_analyzer()
        if not analyzer:
            return {"success": False, "error": "代码分析服务不可用", "data": None}

        if file_path:
            # 分析单个文件
            return analyzer.analyze_file(file_path)
        else:
            # 分析目录
            return analyzer.analyze_directory(path, recursive)

    def _review_code(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """代码审查"""
        file_path = params.get("file_path")
        content = params.get("content")
        language = params.get("language", "python")

        if not content and file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                language = self._get_code_analyzer().detect_language(file_path)
            except Exception as e:
                return {"success": False, "error": f"无法读取文件: {e}", "data": None}

        if not content:
            return {"success": False, "error": "请提供代码内容", "data": None}

        analyzer = self._get_code_analyzer()
        if not analyzer:
            return {"success": False, "error": "代码分析服务不可用", "data": None}

        return analyzer.generate_code_review(content, language)

    def _optimize_code(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """优化代码"""
        file_path = params.get("file_path")
        content = params.get("content")
        optimization_type = params.get("type", "general")

        if not content and file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except Exception as e:
                return {"success": False, "error": f"无法读取文件: {e}", "data": None}

        if not content:
            return {"success": False, "error": "请提供代码内容", "data": None}

        llm_service = self._get_llm_service()
        if not llm_service or not llm_service.is_available():
            return {"success": False, "error": "LLM服务不可用，无法进行代码优化", "data": None}

        # 根据优化类型生成prompt
        optimization_prompts = {
            "general": "请优化以下代码，提高代码质量、可读性和性能",
            "performance": "请对以下代码进行性能优化",
            "readability": "请提高以下代码的可读性，包括变量命名、代码结构等",
            "security": "请检查并修复以下代码中的安全问题",
            "refactor": "请对以下代码进行重构，提高代码结构和可维护性"
        }

        prompt = optimization_prompts.get(optimization_type, optimization_prompts["general"])
        language = "python"
        if file_path:
            language = self._get_code_analyzer().detect_language(file_path)

        full_prompt = f"""{prompt}。

原始代码：
```{language}
{content}
```

请直接输出优化后的完整代码，不需要解释。"""

        try:
            result = llm_service.chat(full_prompt)
            if result.get("success"):
                response = result.get("response", "")

                # 提取代码块
                code_match = re.search(r'```(?:\w+)?\n(.*?)```', response, re.DOTALL)
                if code_match:
                    optimized_code = code_match.group(1).strip()
                else:
                    optimized_code = response.strip()

                return {
                    "success": True,
                    "message": f"代码优化完成（{optimization_type}）",
                    "data": {
                        "original": content,
                        "optimized": optimized_code,
                        "type": optimization_type
                    }
                }
            else:
                return {"success": False, "error": result.get("error", "优化失败"), "data": None}

        except Exception as e:
            return {"success": False, "error": str(e), "data": None}

    def _modify_code(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """根据需求修改代码"""
        file_path = params.get("file_path")
        content = params.get("content")
        requirement = params.get("requirement", params.get("description", ""))

        if not requirement:
            return {"success": False, "error": "请提供修改需求描述", "data": None}

        if not content and file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except Exception as e:
                return {"success": False, "error": f"无法读取文件: {e}", "data": None}

        if not content:
            return {"success": False, "error": "请提供代码内容", "data": None}

        analyzer = self._get_code_analyzer()
        if not analyzer:
            return {"success": False, "error": "代码分析服务不可用", "data": None}

        result = analyzer.generate_code_modification(
            file_path or "code.py",
            content,
            requirement
        )

        # 如果有文件路径且修改成功，写入文件
        if result.get("success") and file_path and params.get("auto_save", False):
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(result["data"]["modified"])
                result["data"]["saved"] = True
            except Exception as e:
                result["data"]["save_error"] = str(e)

        return result

    def _commit_changes(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """提交更改"""
        repo_path = params.get("repo_path", self._current_repo)
        message = params.get("message", "")
        files = params.get("files")

        if not repo_path:
            return {"success": False, "error": "请提供仓库路径", "data": None}

        if not message:
            # 自动生成提交信息
            llm_service = self._get_llm_service()
            if llm_service and llm_service.is_available():
                try:
                    # 获取变更内容
                    import subprocess
                    diff_result = subprocess.run(
                        ["git", "diff", "--staged"],
                        cwd=repo_path, capture_output=True, text=True
                    )
                    diff = diff_result.stdout[:2000]  # 限制长度

                    if diff:
                        prompt = f"请根据以下git diff生成一条简洁的commit message（中文）：\n\n{diff}"
                        result = llm_service.chat(prompt)
                        if result.get("success"):
                            message = result.get("response", "").strip().split('\n')[0]
                except:
                    pass

            if not message:
                message = f"代码更新 - {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        repo_service = self._get_repo_service()
        if not repo_service:
            return {"success": False, "error": "仓库服务不可用", "data": None}

        return repo_service.local_git.commit(repo_path, message, files)

    def _push_changes(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """推送更改"""
        repo_path = params.get("repo_path", self._current_repo)
        remote = params.get("remote", "origin")
        branch = params.get("branch")
        set_upstream = params.get("set_upstream", False)

        if not repo_path:
            return {"success": False, "error": "请提供仓库路径", "data": None}

        repo_service = self._get_repo_service()
        if not repo_service:
            return {"success": False, "error": "仓库服务不可用", "data": None}

        return repo_service.local_git.push(repo_path, remote, branch, set_upstream)

    def _create_pr(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """创建PR/MR"""
        url = params.get("url", params.get("repo_url", ""))
        title = params.get("title", "")
        source_branch = params.get("source_branch", "")
        target_branch = params.get("target_branch", "main")
        description = params.get("description", "")

        if not url:
            return {"success": False, "error": "请提供仓库URL", "data": None}

        if not title:
            return {"success": False, "error": "请提供PR标题", "data": None}

        if not source_branch:
            return {"success": False, "error": "请提供源分支", "data": None}

        repo_service = self._get_repo_service()
        if not repo_service:
            return {"success": False, "error": "仓库服务不可用", "data": None}

        return repo_service.create_pr(url, title, source_branch, target_branch, description)

    def _full_dev_flow(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        完整开发流程

        包括：分析代码 -> 修改代码 -> 提交 -> 推送 -> 创建PR

        Args:
            params:
                - repo_url: 仓库URL
                - requirement: 开发需求描述
                - target_files: 目标文件列表（可选）
                - branch_name: 新分支名（可选）
                - target_branch: 目标分支（默认main）
        """
        repo_url = params.get("repo_url", params.get("url", ""))
        requirement = params.get("requirement", "")
        target_files = params.get("target_files", [])
        branch_name = params.get("branch_name", "")
        target_branch = params.get("target_branch", "main")

        if not repo_url:
            return {"success": False, "error": "请提供仓库URL", "data": None}

        if not requirement:
            return {"success": False, "error": "请提供开发需求描述", "data": None}

        results = {
            "steps": [],
            "success": True
        }

        # 步骤1: 克隆仓库
        clone_result = self._clone_repo({"url": repo_url})
        results["steps"].append({
            "step": "clone",
            "result": clone_result
        })

        if not clone_result.get("success"):
            results["success"] = False
            return {"success": False, "error": "克隆仓库失败", "data": results}

        repo_path = clone_result["data"]["path"]

        # 步骤2: 创建新分支
        if not branch_name:
            # 自动生成分支名
            branch_name = f"dev/{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        repo_service = self._get_repo_service()
        checkout_result = repo_service.local_git.checkout(repo_path, branch_name, create=True)
        results["steps"].append({
            "step": "create_branch",
            "result": checkout_result
        })

        if not checkout_result.get("success"):
            results["success"] = False
            return {"success": False, "error": "创建分支失败", "data": results}

        # 步骤3: 分析代码
        analyze_result = self._analyze_code({"path": repo_path})
        results["steps"].append({
            "step": "analyze",
            "result": {
                "success": analyze_result.get("success"),
                "summary": analyze_result.get("data", {}).get("summary") if analyze_result.get("success") else None
            }
        })

        # 步骤4: 根据需求修改代码
        if target_files:
            for file_path in target_files:
                full_path = os.path.join(repo_path, file_path)
                if os.path.exists(full_path):
                    modify_result = self._modify_code({
                        "file_path": full_path,
                        "requirement": requirement,
                        "auto_save": True
                    })
                    results["steps"].append({
                        "step": f"modify_{file_path}",
                        "result": modify_result
                    })

                    if not modify_result.get("success"):
                        logger.warning(f"修改文件 {file_path} 失败")
        else:
            # 使用LLM决定要修改的文件
            llm_service = self._get_llm_service()
            if llm_service and llm_service.is_available():
                # 获取文件列表
                file_list = []
                for root, dirs, files in os.walk(repo_path):
                    # 排除隐藏目录
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                    for file in files:
                        if file.endswith(('.py', '.js', '.ts', '.java', '.go')):
                            rel_path = os.path.relpath(os.path.join(root, file), repo_path)
                            file_list.append(rel_path)

                if file_list:
                    prompt = f"""根据以下开发需求，从文件列表中选择需要修改的文件（最多5个）：

需求：{requirement}

文件列表：
{chr(10).join(file_list[:50])}

请只返回需要修改的文件名，每行一个，不需要其他内容。"""

                    try:
                        result = llm_service.chat(prompt)
                        if result.get("success"):
                            selected_files = result.get("response", "").strip().split('\n')
                            for file_path in selected_files[:5]:
                                file_path = file_path.strip()
                                if file_path in file_list:
                                    full_path = os.path.join(repo_path, file_path)
                                    modify_result = self._modify_code({
                                        "file_path": full_path,
                                        "requirement": requirement,
                                        "auto_save": True
                                    })
                                    results["steps"].append({
                                        "step": f"modify_{file_path}",
                                        "result": modify_result
                                    })
                    except Exception as e:
                        logger.warning(f"自动选择文件失败: {e}")

        # 步骤5: 提交更改
        commit_message = f"feat: {requirement[:50]}"
        commit_result = self._commit_changes({
            "repo_path": repo_path,
            "message": commit_message
        })
        results["steps"].append({
            "step": "commit",
            "result": commit_result
        })

        if not commit_result.get("success") or not commit_result.get("data", {}).get("committed"):
            # 如果没有更改，跳过后续步骤
            results["steps"].append({
                "step": "note",
                "result": {"message": "没有代码更改，跳过推送和PR创建"}
            })
            return {"success": True, "message": "分析完成，没有代码更改", "data": results}

        # 步骤6: 推送更改
        push_result = self._push_changes({
            "repo_path": repo_path,
            "branch": branch_name,
            "set_upstream": True
        })
        results["steps"].append({
            "step": "push",
            "result": push_result
        })

        if not push_result.get("success"):
            results["success"] = False
            return {"success": False, "error": "推送失败", "data": results}

        # 步骤7: 创建PR
        pr_result = self._create_pr({
            "url": repo_url,
            "title": f"feat: {requirement[:100]}",
            "source_branch": branch_name,
            "target_branch": target_branch,
            "description": f"## 变更说明\n\n{requirement}\n\n## 自动生成\n\n此PR由代码开发工具自动生成。"
        })
        results["steps"].append({
            "step": "create_pr",
            "result": pr_result
        })

        if pr_result.get("success"):
            results["pr_url"] = pr_result["data"]["html_url"]

        return {
            "success": True,
            "message": "完整开发流程执行完成",
            "data": results
        }

    def generate_development_plan(self, requirement: str, repo_path: str = None) -> Dict[str, Any]:
        """
        根据需求生成开发计划

        Args:
            requirement: 开发需求描述
            repo_path: 仓库路径（可选）

        Returns:
            开发计划
        """
        llm_service = self._get_llm_service()
        if not llm_service or not llm_service.is_available():
            return {"success": False, "error": "LLM服务不可用", "data": None}

        # 如果提供了仓库路径，先分析代码结构
        context = ""
        if repo_path:
            analyzer = self._get_code_analyzer()
            if analyzer:
                analysis = analyzer.analyze_directory(repo_path, recursive=True)
                if analysis.get("success"):
                    summary = analysis["data"]["summary"]
                    context = f"""
当前项目信息：
- 总文件数：{summary['total_files']}
- 总代码行数：{summary['total_code_lines']}
- 使用语言：{', '.join(summary['languages'].keys())}
"""

        prompt = f"""请根据以下开发需求，生成详细的开发计划：

需求描述：
{requirement}
{context}

请生成包含以下内容的开发计划：
1. 需求分析
2. 技术方案
3. 实现步骤（具体到文件和函数级别）
4. 测试计划
5. 预计工时

请以结构化的方式输出。"""

        try:
            result = llm_service.chat(prompt)
            if result.get("success"):
                return {
                    "success": True,
                    "data": {
                        "plan": result.get("response", ""),
                        "requirement": requirement
                    }
                }
            else:
                return {"success": False, "error": result.get("error", "生成计划失败"), "data": None}

        except Exception as e:
            return {"success": False, "error": str(e), "data": None}


# 全局工具实例
_repo_developer_tool: Optional[RepoDeveloperTool] = None


def get_repo_developer_tool() -> RepoDeveloperTool:
    """获取全局仓库开发工具实例"""
    global _repo_developer_tool
    if _repo_developer_tool is None:
        _repo_developer_tool = RepoDeveloperTool()
    return _repo_developer_tool


# 测试代码
if __name__ == "__main__":
    tool = get_repo_developer_tool()

    print("=" * 50)
    print("代码仓库开发工具测试")
    print("=" * 50)

    # 测试获取仓库信息
    result = tool.execute({
        "action": "get_repo_info",
        "url": "https://github.com/zxh0305/Agent-V1.0.git"
    })
    print(f"\n获取仓库信息: {result.get('success')}")
    if result.get("success"):
        print(f"  仓库名: {result['data'].get('name')}")
        print(f"  默认分支: {result['data'].get('default_branch')}")

    # 测试列出分支
    result = tool.execute({
        "action": "list_branches",
        "url": "https://github.com/zxh0305/Agent-V1.0.git"
    })
    print(f"\n列出分支: {result.get('success')}")
    if result.get("success"):
        print(f"  分支数: {result['data'].get('total')}")
