#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
代码仓库服务模块
================

本模块实现多平台Git仓库连接和操作功能：
- GitHub API 集成
- Gitee API 集成
- GitLab API 集成

支持功能：
- 仓库信息获取
- 分支管理
- 代码克隆/拉取
- PR/MR 创建和管理
- 代码提交

作者：学生开发团队
版本：1.0.0
"""

import os
import re
import json
import shutil
import logging
import tempfile
import subprocess
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class RepoInfo:
    """仓库信息数据类"""
    name: str
    full_name: str
    description: str = ""
    default_branch: str = "main"
    clone_url: str = ""
    ssh_url: str = ""
    html_url: str = ""
    private: bool = False
    language: str = ""
    stars: int = 0
    forks: int = 0
    provider: str = ""  # github/gitee/gitlab


@dataclass
class BranchInfo:
    """分支信息数据类"""
    name: str
    commit_sha: str = ""
    commit_message: str = ""
    commit_author: str = ""
    commit_date: str = ""
    protected: bool = False


@dataclass
class PullRequestInfo:
    """PR/MR信息数据类"""
    id: int
    number: int
    title: str
    description: str = ""
    state: str = "open"  # open/closed/merged
    source_branch: str = ""
    target_branch: str = ""
    html_url: str = ""
    created_at: str = ""
    author: str = ""


class BaseRepoProvider(ABC):
    """仓库提供商基类"""

    def __init__(self, token: str = "", base_url: str = ""):
        """
        初始化仓库提供商

        Args:
            token: 访问令牌
            base_url: API基础URL
        """
        self.token = token
        self.base_url = base_url
        self.provider_name = "base"

    @abstractmethod
    def get_user_info(self) -> Dict[str, Any]:
        """获取当前用户信息"""
        pass

    @abstractmethod
    def list_repos(self, page: int = 1, per_page: int = 30) -> List[RepoInfo]:
        """列出用户仓库"""
        pass

    @abstractmethod
    def get_repo(self, owner: str, repo: str) -> Optional[RepoInfo]:
        """获取仓库详情"""
        pass

    @abstractmethod
    def list_branches(self, owner: str, repo: str) -> List[BranchInfo]:
        """列出仓库分支"""
        pass

    @abstractmethod
    def get_branch(self, owner: str, repo: str, branch: str) -> Optional[BranchInfo]:
        """获取分支详情"""
        pass

    @abstractmethod
    def create_pull_request(self, owner: str, repo: str, title: str,
                           source_branch: str, target_branch: str,
                           description: str = "") -> Optional[PullRequestInfo]:
        """创建PR/MR"""
        pass

    @abstractmethod
    def list_pull_requests(self, owner: str, repo: str, state: str = "open") -> List[PullRequestInfo]:
        """列出PR/MR"""
        pass

    def _make_request(self, method: str, url: str, data: Dict = None,
                      headers: Dict = None) -> Tuple[int, Dict]:
        """
        发送HTTP请求

        Args:
            method: 请求方法
            url: 请求URL
            data: 请求数据
            headers: 请求头

        Returns:
            (状态码, 响应数据)
        """
        try:
            import requests

            default_headers = {
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
            if self.token:
                default_headers["Authorization"] = f"Bearer {self.token}"

            if headers:
                default_headers.update(headers)

            response = requests.request(
                method=method,
                url=url,
                json=data,
                headers=default_headers,
                timeout=30
            )

            try:
                return response.status_code, response.json()
            except:
                return response.status_code, {"text": response.text}

        except Exception as e:
            logger.error(f"请求失败: {e}")
            return 0, {"error": str(e)}


class GitHubProvider(BaseRepoProvider):
    """GitHub 仓库提供商"""

    def __init__(self, token: str = ""):
        super().__init__(token, "https://api.github.com")
        self.provider_name = "github"

    def _get_headers(self) -> Dict[str, str]:
        """获取GitHub API请求头"""
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        return headers

    def get_user_info(self) -> Dict[str, Any]:
        """获取当前用户信息"""
        status, data = self._make_request("GET", f"{self.base_url}/user",
                                          headers=self._get_headers())
        if status == 200:
            return {
                "success": True,
                "data": {
                    "login": data.get("login"),
                    "name": data.get("name"),
                    "email": data.get("email"),
                    "avatar_url": data.get("avatar_url"),
                    "public_repos": data.get("public_repos"),
                    "private_repos": data.get("total_private_repos", 0)
                }
            }
        return {"success": False, "error": data.get("message", "获取用户信息失败")}

    def list_repos(self, page: int = 1, per_page: int = 30) -> List[RepoInfo]:
        """列出用户仓库"""
        url = f"{self.base_url}/user/repos?page={page}&per_page={per_page}&sort=updated"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        repos = []
        if status == 200 and isinstance(data, list):
            for repo in data:
                repos.append(RepoInfo(
                    name=repo.get("name", ""),
                    full_name=repo.get("full_name", ""),
                    description=repo.get("description", "") or "",
                    default_branch=repo.get("default_branch", "main"),
                    clone_url=repo.get("clone_url", ""),
                    ssh_url=repo.get("ssh_url", ""),
                    html_url=repo.get("html_url", ""),
                    private=repo.get("private", False),
                    language=repo.get("language", "") or "",
                    stars=repo.get("stargazers_count", 0),
                    forks=repo.get("forks_count", 0),
                    provider="github"
                ))
        return repos

    def get_repo(self, owner: str, repo: str) -> Optional[RepoInfo]:
        """获取仓库详情"""
        url = f"{self.base_url}/repos/{owner}/{repo}"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        if status == 200:
            return RepoInfo(
                name=data.get("name", ""),
                full_name=data.get("full_name", ""),
                description=data.get("description", "") or "",
                default_branch=data.get("default_branch", "main"),
                clone_url=data.get("clone_url", ""),
                ssh_url=data.get("ssh_url", ""),
                html_url=data.get("html_url", ""),
                private=data.get("private", False),
                language=data.get("language", "") or "",
                stars=data.get("stargazers_count", 0),
                forks=data.get("forks_count", 0),
                provider="github"
            )
        return None

    def list_branches(self, owner: str, repo: str) -> List[BranchInfo]:
        """列出仓库分支"""
        url = f"{self.base_url}/repos/{owner}/{repo}/branches"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        branches = []
        if status == 200 and isinstance(data, list):
            for branch in data:
                commit = branch.get("commit", {})
                branches.append(BranchInfo(
                    name=branch.get("name", ""),
                    commit_sha=commit.get("sha", ""),
                    protected=branch.get("protected", False)
                ))
        return branches

    def get_branch(self, owner: str, repo: str, branch: str) -> Optional[BranchInfo]:
        """获取分支详情"""
        url = f"{self.base_url}/repos/{owner}/{repo}/branches/{branch}"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        if status == 200:
            commit = data.get("commit", {})
            commit_data = commit.get("commit", {})
            author = commit_data.get("author", {})
            return BranchInfo(
                name=data.get("name", ""),
                commit_sha=commit.get("sha", ""),
                commit_message=commit_data.get("message", ""),
                commit_author=author.get("name", ""),
                commit_date=author.get("date", ""),
                protected=data.get("protected", False)
            )
        return None

    def create_pull_request(self, owner: str, repo: str, title: str,
                           source_branch: str, target_branch: str,
                           description: str = "") -> Optional[PullRequestInfo]:
        """创建Pull Request"""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls"
        data = {
            "title": title,
            "head": source_branch,
            "base": target_branch,
            "body": description
        }
        status, response = self._make_request("POST", url, data, self._get_headers())

        if status == 201:
            return PullRequestInfo(
                id=response.get("id", 0),
                number=response.get("number", 0),
                title=response.get("title", ""),
                description=response.get("body", "") or "",
                state=response.get("state", "open"),
                source_branch=source_branch,
                target_branch=target_branch,
                html_url=response.get("html_url", ""),
                created_at=response.get("created_at", ""),
                author=response.get("user", {}).get("login", "")
            )
        logger.error(f"创建PR失败: {response}")
        return None

    def list_pull_requests(self, owner: str, repo: str, state: str = "open") -> List[PullRequestInfo]:
        """列出Pull Requests"""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls?state={state}"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        prs = []
        if status == 200 and isinstance(data, list):
            for pr in data:
                prs.append(PullRequestInfo(
                    id=pr.get("id", 0),
                    number=pr.get("number", 0),
                    title=pr.get("title", ""),
                    description=pr.get("body", "") or "",
                    state=pr.get("state", "open"),
                    source_branch=pr.get("head", {}).get("ref", ""),
                    target_branch=pr.get("base", {}).get("ref", ""),
                    html_url=pr.get("html_url", ""),
                    created_at=pr.get("created_at", ""),
                    author=pr.get("user", {}).get("login", "")
                ))
        return prs

    def get_file_content(self, owner: str, repo: str, path: str, ref: str = None) -> Dict[str, Any]:
        """获取文件内容"""
        url = f"{self.base_url}/repos/{owner}/{repo}/contents/{path}"
        if ref:
            url += f"?ref={ref}"

        status, data = self._make_request("GET", url, headers=self._get_headers())

        if status == 200:
            import base64
            content = ""
            if data.get("encoding") == "base64" and data.get("content"):
                try:
                    content = base64.b64decode(data["content"]).decode("utf-8")
                except:
                    content = data.get("content", "")
            return {
                "success": True,
                "data": {
                    "name": data.get("name", ""),
                    "path": data.get("path", ""),
                    "sha": data.get("sha", ""),
                    "size": data.get("size", 0),
                    "content": content,
                    "encoding": data.get("encoding", "")
                }
            }
        return {"success": False, "error": data.get("message", "获取文件失败")}

    def get_repo_tree(self, owner: str, repo: str, ref: str = None, recursive: bool = True) -> Dict[str, Any]:
        """获取仓库文件树"""
        if not ref:
            repo_info = self.get_repo(owner, repo)
            ref = repo_info.default_branch if repo_info else "main"

        url = f"{self.base_url}/repos/{owner}/{repo}/git/trees/{ref}"
        if recursive:
            url += "?recursive=1"

        status, data = self._make_request("GET", url, headers=self._get_headers())

        if status == 200:
            tree = data.get("tree", [])
            files = []
            for item in tree:
                files.append({
                    "path": item.get("path", ""),
                    "type": item.get("type", ""),  # blob/tree
                    "sha": item.get("sha", ""),
                    "size": item.get("size", 0)
                })
            return {
                "success": True,
                "data": {
                    "sha": data.get("sha", ""),
                    "files": files,
                    "truncated": data.get("truncated", False)
                }
            }
        return {"success": False, "error": data.get("message", "获取文件树失败")}


class GiteeProvider(BaseRepoProvider):
    """Gitee 仓库提供商"""

    def __init__(self, token: str = ""):
        super().__init__(token, "https://gitee.com/api/v5")
        self.provider_name = "gitee"

    def get_user_info(self) -> Dict[str, Any]:
        """获取当前用户信息"""
        url = f"{self.base_url}/user?access_token={self.token}"
        status, data = self._make_request("GET", url)

        if status == 200:
            return {
                "success": True,
                "data": {
                    "login": data.get("login"),
                    "name": data.get("name"),
                    "email": data.get("email"),
                    "avatar_url": data.get("avatar_url"),
                    "public_repos": data.get("public_repos"),
                    "private_repos": data.get("total_private_repos", 0)
                }
            }
        return {"success": False, "error": data.get("message", "获取用户信息失败")}

    def list_repos(self, page: int = 1, per_page: int = 30) -> List[RepoInfo]:
        """列出用户仓库"""
        url = f"{self.base_url}/user/repos?access_token={self.token}&page={page}&per_page={per_page}&sort=updated"
        status, data = self._make_request("GET", url)

        repos = []
        if status == 200 and isinstance(data, list):
            for repo in data:
                repos.append(RepoInfo(
                    name=repo.get("name", ""),
                    full_name=repo.get("full_name", ""),
                    description=repo.get("description", "") or "",
                    default_branch=repo.get("default_branch", "master"),
                    clone_url=repo.get("html_url", "") + ".git",
                    ssh_url=repo.get("ssh_url", ""),
                    html_url=repo.get("html_url", ""),
                    private=repo.get("private", False),
                    language=repo.get("language", "") or "",
                    stars=repo.get("stargazers_count", 0),
                    forks=repo.get("forks_count", 0),
                    provider="gitee"
                ))
        return repos

    def get_repo(self, owner: str, repo: str) -> Optional[RepoInfo]:
        """获取仓库详情"""
        url = f"{self.base_url}/repos/{owner}/{repo}?access_token={self.token}"
        status, data = self._make_request("GET", url)

        if status == 200:
            return RepoInfo(
                name=data.get("name", ""),
                full_name=data.get("full_name", ""),
                description=data.get("description", "") or "",
                default_branch=data.get("default_branch", "master"),
                clone_url=data.get("html_url", "") + ".git",
                ssh_url=data.get("ssh_url", ""),
                html_url=data.get("html_url", ""),
                private=data.get("private", False),
                language=data.get("language", "") or "",
                stars=data.get("stargazers_count", 0),
                forks=data.get("forks_count", 0),
                provider="gitee"
            )
        return None

    def list_branches(self, owner: str, repo: str) -> List[BranchInfo]:
        """列出仓库分支"""
        url = f"{self.base_url}/repos/{owner}/{repo}/branches?access_token={self.token}"
        status, data = self._make_request("GET", url)

        branches = []
        if status == 200 and isinstance(data, list):
            for branch in data:
                commit = branch.get("commit", {})
                branches.append(BranchInfo(
                    name=branch.get("name", ""),
                    commit_sha=commit.get("sha", ""),
                    protected=branch.get("protected", False)
                ))
        return branches

    def get_branch(self, owner: str, repo: str, branch: str) -> Optional[BranchInfo]:
        """获取分支详情"""
        url = f"{self.base_url}/repos/{owner}/{repo}/branches/{branch}?access_token={self.token}"
        status, data = self._make_request("GET", url)

        if status == 200:
            commit = data.get("commit", {})
            return BranchInfo(
                name=data.get("name", ""),
                commit_sha=commit.get("sha", ""),
                commit_message=commit.get("commit", {}).get("message", ""),
                commit_author=commit.get("commit", {}).get("author", {}).get("name", ""),
                commit_date=commit.get("commit", {}).get("author", {}).get("date", ""),
                protected=data.get("protected", False)
            )
        return None

    def create_pull_request(self, owner: str, repo: str, title: str,
                           source_branch: str, target_branch: str,
                           description: str = "") -> Optional[PullRequestInfo]:
        """创建Pull Request"""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls"
        data = {
            "access_token": self.token,
            "title": title,
            "head": source_branch,
            "base": target_branch,
            "body": description
        }
        status, response = self._make_request("POST", url, data)

        if status == 201:
            return PullRequestInfo(
                id=response.get("id", 0),
                number=response.get("number", 0),
                title=response.get("title", ""),
                description=response.get("body", "") or "",
                state=response.get("state", "open"),
                source_branch=source_branch,
                target_branch=target_branch,
                html_url=response.get("html_url", ""),
                created_at=response.get("created_at", ""),
                author=response.get("user", {}).get("login", "")
            )
        logger.error(f"创建PR失败: {response}")
        return None

    def list_pull_requests(self, owner: str, repo: str, state: str = "open") -> List[PullRequestInfo]:
        """列出Pull Requests"""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls?access_token={self.token}&state={state}"
        status, data = self._make_request("GET", url)

        prs = []
        if status == 200 and isinstance(data, list):
            for pr in data:
                prs.append(PullRequestInfo(
                    id=pr.get("id", 0),
                    number=pr.get("number", 0),
                    title=pr.get("title", ""),
                    description=pr.get("body", "") or "",
                    state=pr.get("state", "open"),
                    source_branch=pr.get("head", {}).get("ref", ""),
                    target_branch=pr.get("base", {}).get("ref", ""),
                    html_url=pr.get("html_url", ""),
                    created_at=pr.get("created_at", ""),
                    author=pr.get("user", {}).get("login", "")
                ))
        return prs


class GitLabProvider(BaseRepoProvider):
    """GitLab 仓库提供商"""

    def __init__(self, token: str = "", base_url: str = "https://gitlab.com"):
        api_url = f"{base_url.rstrip('/')}/api/v4"
        super().__init__(token, api_url)
        self.provider_name = "gitlab"
        self.gitlab_url = base_url

    def _get_headers(self) -> Dict[str, str]:
        """获取GitLab API请求头"""
        headers = {"Accept": "application/json"}
        if self.token:
            headers["PRIVATE-TOKEN"] = self.token
        return headers

    def get_user_info(self) -> Dict[str, Any]:
        """获取当前用户信息"""
        status, data = self._make_request("GET", f"{self.base_url}/user",
                                          headers=self._get_headers())
        if status == 200:
            return {
                "success": True,
                "data": {
                    "login": data.get("username"),
                    "name": data.get("name"),
                    "email": data.get("email"),
                    "avatar_url": data.get("avatar_url"),
                    "public_repos": 0,
                    "private_repos": 0
                }
            }
        return {"success": False, "error": data.get("message", "获取用户信息失败")}

    def list_repos(self, page: int = 1, per_page: int = 30) -> List[RepoInfo]:
        """列出用户仓库"""
        url = f"{self.base_url}/projects?membership=true&page={page}&per_page={per_page}&order_by=updated_at"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        repos = []
        if status == 200 and isinstance(data, list):
            for repo in data:
                repos.append(RepoInfo(
                    name=repo.get("name", ""),
                    full_name=repo.get("path_with_namespace", ""),
                    description=repo.get("description", "") or "",
                    default_branch=repo.get("default_branch", "main"),
                    clone_url=repo.get("http_url_to_repo", ""),
                    ssh_url=repo.get("ssh_url_to_repo", ""),
                    html_url=repo.get("web_url", ""),
                    private=repo.get("visibility", "public") != "public",
                    language="",
                    stars=repo.get("star_count", 0),
                    forks=repo.get("forks_count", 0),
                    provider="gitlab"
                ))
        return repos

    def get_repo(self, owner: str, repo: str) -> Optional[RepoInfo]:
        """获取仓库详情"""
        project_path = f"{owner}%2F{repo}"  # URL编码
        url = f"{self.base_url}/projects/{project_path}"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        if status == 200:
            return RepoInfo(
                name=data.get("name", ""),
                full_name=data.get("path_with_namespace", ""),
                description=data.get("description", "") or "",
                default_branch=data.get("default_branch", "main"),
                clone_url=data.get("http_url_to_repo", ""),
                ssh_url=data.get("ssh_url_to_repo", ""),
                html_url=data.get("web_url", ""),
                private=data.get("visibility", "public") != "public",
                language="",
                stars=data.get("star_count", 0),
                forks=data.get("forks_count", 0),
                provider="gitlab"
            )
        return None

    def list_branches(self, owner: str, repo: str) -> List[BranchInfo]:
        """列出仓库分支"""
        project_path = f"{owner}%2F{repo}"
        url = f"{self.base_url}/projects/{project_path}/repository/branches"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        branches = []
        if status == 200 and isinstance(data, list):
            for branch in data:
                commit = branch.get("commit", {})
                branches.append(BranchInfo(
                    name=branch.get("name", ""),
                    commit_sha=commit.get("id", ""),
                    commit_message=commit.get("message", ""),
                    commit_author=commit.get("author_name", ""),
                    commit_date=commit.get("committed_date", ""),
                    protected=branch.get("protected", False)
                ))
        return branches

    def get_branch(self, owner: str, repo: str, branch: str) -> Optional[BranchInfo]:
        """获取分支详情"""
        project_path = f"{owner}%2F{repo}"
        url = f"{self.base_url}/projects/{project_path}/repository/branches/{branch}"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        if status == 200:
            commit = data.get("commit", {})
            return BranchInfo(
                name=data.get("name", ""),
                commit_sha=commit.get("id", ""),
                commit_message=commit.get("message", ""),
                commit_author=commit.get("author_name", ""),
                commit_date=commit.get("committed_date", ""),
                protected=data.get("protected", False)
            )
        return None

    def create_pull_request(self, owner: str, repo: str, title: str,
                           source_branch: str, target_branch: str,
                           description: str = "") -> Optional[PullRequestInfo]:
        """创建Merge Request"""
        project_path = f"{owner}%2F{repo}"
        url = f"{self.base_url}/projects/{project_path}/merge_requests"
        data = {
            "title": title,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "description": description
        }
        status, response = self._make_request("POST", url, data, self._get_headers())

        if status == 201:
            return PullRequestInfo(
                id=response.get("id", 0),
                number=response.get("iid", 0),  # GitLab uses iid
                title=response.get("title", ""),
                description=response.get("description", "") or "",
                state=response.get("state", "opened"),
                source_branch=source_branch,
                target_branch=target_branch,
                html_url=response.get("web_url", ""),
                created_at=response.get("created_at", ""),
                author=response.get("author", {}).get("username", "")
            )
        logger.error(f"创建MR失败: {response}")
        return None

    def list_pull_requests(self, owner: str, repo: str, state: str = "open") -> List[PullRequestInfo]:
        """列出Merge Requests"""
        project_path = f"{owner}%2F{repo}"
        gl_state = "opened" if state == "open" else state
        url = f"{self.base_url}/projects/{project_path}/merge_requests?state={gl_state}"
        status, data = self._make_request("GET", url, headers=self._get_headers())

        mrs = []
        if status == 200 and isinstance(data, list):
            for mr in data:
                mrs.append(PullRequestInfo(
                    id=mr.get("id", 0),
                    number=mr.get("iid", 0),
                    title=mr.get("title", ""),
                    description=mr.get("description", "") or "",
                    state=mr.get("state", "opened"),
                    source_branch=mr.get("source_branch", ""),
                    target_branch=mr.get("target_branch", ""),
                    html_url=mr.get("web_url", ""),
                    created_at=mr.get("created_at", ""),
                    author=mr.get("author", {}).get("username", "")
                ))
        return mrs


class LocalGitManager:
    """本地Git仓库管理器"""

    def __init__(self, work_dir: str = None):
        """
        初始化本地Git管理器

        Args:
            work_dir: 工作目录
        """
        self.work_dir = work_dir or tempfile.mkdtemp(prefix="repo_dev_")

    def clone(self, url: str, branch: str = None, depth: int = None) -> Dict[str, Any]:
        """
        克隆仓库

        Args:
            url: 仓库URL
            branch: 分支名
            depth: 克隆深度

        Returns:
            克隆结果
        """
        try:
            cmd = ["git", "clone"]
            if branch:
                cmd.extend(["-b", branch])
            if depth:
                cmd.extend(["--depth", str(depth)])

            # 从URL提取仓库名
            repo_name = url.rstrip("/").split("/")[-1].replace(".git", "")
            target_dir = os.path.join(self.work_dir, repo_name)

            # 如果目录已存在，先删除
            if os.path.exists(target_dir):
                shutil.rmtree(target_dir)

            cmd.extend([url, target_dir])

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            if result.returncode == 0:
                return {
                    "success": True,
                    "message": f"成功克隆仓库到 {target_dir}",
                    "data": {
                        "path": target_dir,
                        "repo_name": repo_name
                    }
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr or "克隆失败"
                }

        except subprocess.TimeoutExpired:
            return {"success": False, "error": "克隆超时"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def checkout(self, repo_path: str, branch: str, create: bool = False) -> Dict[str, Any]:
        """
        切换分支

        Args:
            repo_path: 仓库路径
            branch: 分支名
            create: 是否创建新分支

        Returns:
            切换结果
        """
        try:
            cmd = ["git", "checkout"]
            if create:
                cmd.append("-b")
            cmd.append(branch)

            result = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True)

            if result.returncode == 0:
                return {
                    "success": True,
                    "message": f"成功切换到分支 {branch}",
                    "data": {"branch": branch}
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr or "切换分支失败"
                }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def commit(self, repo_path: str, message: str, files: List[str] = None) -> Dict[str, Any]:
        """
        提交更改

        Args:
            repo_path: 仓库路径
            message: 提交信息
            files: 要提交的文件列表（为空则提交所有更改）

        Returns:
            提交结果
        """
        try:
            # 添加文件
            if files:
                for file in files:
                    subprocess.run(["git", "add", file], cwd=repo_path, capture_output=True)
            else:
                subprocess.run(["git", "add", "-A"], cwd=repo_path, capture_output=True)

            # 检查是否有更改
            status_result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=repo_path, capture_output=True, text=True
            )

            if not status_result.stdout.strip():
                return {
                    "success": True,
                    "message": "没有需要提交的更改",
                    "data": {"committed": False}
                }

            # 提交
            result = subprocess.run(
                ["git", "commit", "-m", message],
                cwd=repo_path, capture_output=True, text=True
            )

            if result.returncode == 0:
                # 获取提交SHA
                sha_result = subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=repo_path, capture_output=True, text=True
                )

                return {
                    "success": True,
                    "message": "提交成功",
                    "data": {
                        "committed": True,
                        "sha": sha_result.stdout.strip()
                    }
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr or "提交失败"
                }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def push(self, repo_path: str, remote: str = "origin", branch: str = None,
             set_upstream: bool = False) -> Dict[str, Any]:
        """
        推送更改

        Args:
            repo_path: 仓库路径
            remote: 远程名称
            branch: 分支名
            set_upstream: 是否设置上游分支

        Returns:
            推送结果
        """
        try:
            cmd = ["git", "push"]
            if set_upstream:
                cmd.append("-u")
            cmd.append(remote)
            if branch:
                cmd.append(branch)

            result = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True)

            if result.returncode == 0:
                return {
                    "success": True,
                    "message": "推送成功",
                    "data": {"output": result.stdout or result.stderr}
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr or "推送失败"
                }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_status(self, repo_path: str) -> Dict[str, Any]:
        """获取仓库状态"""
        try:
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=repo_path, capture_output=True, text=True
            )

            changes = []
            for line in result.stdout.strip().split("\n"):
                if line:
                    status = line[:2]
                    file_path = line[3:]
                    changes.append({
                        "status": status.strip(),
                        "file": file_path
                    })

            return {
                "success": True,
                "data": {
                    "changes": changes,
                    "total": len(changes)
                }
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_current_branch(self, repo_path: str) -> str:
        """获取当前分支名"""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=repo_path, capture_output=True, text=True
            )
            return result.stdout.strip()
        except:
            return ""

    def list_remote_branches(self, repo_path: str) -> List[str]:
        """列出远程分支"""
        try:
            subprocess.run(["git", "fetch", "--all"], cwd=repo_path, capture_output=True)
            result = subprocess.run(
                ["git", "branch", "-r"],
                cwd=repo_path, capture_output=True, text=True
            )
            branches = []
            for line in result.stdout.strip().split("\n"):
                branch = line.strip()
                if branch and "->" not in branch:
                    # 移除 origin/ 前缀
                    if "/" in branch:
                        branch = branch.split("/", 1)[1]
                    branches.append(branch)
            return branches
        except:
            return []


class RepoService:
    """
    仓库服务统一接口

    支持多平台仓库操作的统一封装
    """

    def __init__(self):
        """初始化仓库服务"""
        self.providers: Dict[str, BaseRepoProvider] = {}
        self.local_git = LocalGitManager()
        self._load_config()

    def _load_config(self):
        """从配置文件加载仓库配置"""
        try:
            from settings_manager import get_settings
            settings = get_settings()

            # 加载GitHub配置
            github_token = settings.get("repo.github.token", "")
            if github_token:
                self.providers["github"] = GitHubProvider(github_token)
            else:
                self.providers["github"] = GitHubProvider()

            # 加载Gitee配置
            gitee_token = settings.get("repo.gitee.token", "")
            if gitee_token:
                self.providers["gitee"] = GiteeProvider(gitee_token)

            # 加载GitLab配置
            gitlab_token = settings.get("repo.gitlab.token", "")
            gitlab_url = settings.get("repo.gitlab.url", "https://gitlab.com")
            if gitlab_token:
                self.providers["gitlab"] = GitLabProvider(gitlab_token, gitlab_url)

        except ImportError:
            logger.warning("配置管理器未找到，使用默认配置")
            self.providers["github"] = GitHubProvider()

    def set_provider(self, provider: str, token: str, base_url: str = None):
        """
        设置仓库提供商

        Args:
            provider: 提供商名称 (github/gitee/gitlab)
            token: 访问令牌
            base_url: API基础URL（GitLab需要）
        """
        if provider == "github":
            self.providers["github"] = GitHubProvider(token)
        elif provider == "gitee":
            self.providers["gitee"] = GiteeProvider(token)
        elif provider == "gitlab":
            url = base_url or "https://gitlab.com"
            self.providers["gitlab"] = GitLabProvider(token, url)

    def get_provider(self, provider: str) -> Optional[BaseRepoProvider]:
        """获取指定的仓库提供商"""
        return self.providers.get(provider)

    def parse_repo_url(self, url: str) -> Dict[str, str]:
        """
        解析仓库URL

        Args:
            url: 仓库URL

        Returns:
            解析结果 {provider, owner, repo}
        """
        result = {"provider": "", "owner": "", "repo": ""}

        # 移除.git后缀
        url = url.rstrip("/").replace(".git", "")

        # GitHub
        if "github.com" in url:
            result["provider"] = "github"
            match = re.search(r"github\.com[/:]([^/]+)/([^/]+)", url)
            if match:
                result["owner"] = match.group(1)
                result["repo"] = match.group(2)

        # Gitee
        elif "gitee.com" in url:
            result["provider"] = "gitee"
            match = re.search(r"gitee\.com[/:]([^/]+)/([^/]+)", url)
            if match:
                result["owner"] = match.group(1)
                result["repo"] = match.group(2)

        # GitLab
        elif "gitlab" in url.lower():
            result["provider"] = "gitlab"
            match = re.search(r"gitlab[^/]*[/:]([^/]+)/([^/]+)", url)
            if match:
                result["owner"] = match.group(1)
                result["repo"] = match.group(2)

        return result

    def get_repo_info(self, url: str) -> Dict[str, Any]:
        """
        获取仓库信息

        Args:
            url: 仓库URL

        Returns:
            仓库信息
        """
        parsed = self.parse_repo_url(url)
        if not parsed["provider"]:
            return {"success": False, "error": "无法识别仓库URL"}

        provider = self.get_provider(parsed["provider"])
        if not provider:
            return {"success": False, "error": f"未配置 {parsed['provider']} 提供商"}

        repo_info = provider.get_repo(parsed["owner"], parsed["repo"])
        if repo_info:
            return {
                "success": True,
                "data": {
                    "name": repo_info.name,
                    "full_name": repo_info.full_name,
                    "description": repo_info.description,
                    "default_branch": repo_info.default_branch,
                    "clone_url": repo_info.clone_url,
                    "html_url": repo_info.html_url,
                    "private": repo_info.private,
                    "language": repo_info.language,
                    "stars": repo_info.stars,
                    "forks": repo_info.forks,
                    "provider": repo_info.provider
                }
            }
        return {"success": False, "error": "获取仓库信息失败"}

    def list_branches(self, url: str) -> Dict[str, Any]:
        """
        列出仓库分支

        Args:
            url: 仓库URL

        Returns:
            分支列表
        """
        parsed = self.parse_repo_url(url)
        if not parsed["provider"]:
            return {"success": False, "error": "无法识别仓库URL"}

        provider = self.get_provider(parsed["provider"])
        if not provider:
            return {"success": False, "error": f"未配置 {parsed['provider']} 提供商"}

        branches = provider.list_branches(parsed["owner"], parsed["repo"])
        return {
            "success": True,
            "data": {
                "branches": [
                    {
                        "name": b.name,
                        "commit_sha": b.commit_sha,
                        "protected": b.protected
                    }
                    for b in branches
                ],
                "total": len(branches)
            }
        }

    def create_pr(self, url: str, title: str, source_branch: str,
                  target_branch: str, description: str = "") -> Dict[str, Any]:
        """
        创建PR/MR

        Args:
            url: 仓库URL
            title: PR标题
            source_branch: 源分支
            target_branch: 目标分支
            description: PR描述

        Returns:
            PR信息
        """
        parsed = self.parse_repo_url(url)
        if not parsed["provider"]:
            return {"success": False, "error": "无法识别仓库URL"}

        provider = self.get_provider(parsed["provider"])
        if not provider:
            return {"success": False, "error": f"未配置 {parsed['provider']} 提供商"}

        pr = provider.create_pull_request(
            parsed["owner"], parsed["repo"],
            title, source_branch, target_branch, description
        )

        if pr:
            return {
                "success": True,
                "data": {
                    "id": pr.id,
                    "number": pr.number,
                    "title": pr.title,
                    "html_url": pr.html_url,
                    "state": pr.state
                }
            }
        return {"success": False, "error": "创建PR失败"}


# 全局仓库服务实例
_repo_service: Optional[RepoService] = None


def get_repo_service() -> RepoService:
    """获取全局仓库服务实例"""
    global _repo_service
    if _repo_service is None:
        _repo_service = RepoService()
    return _repo_service


# 测试代码
if __name__ == "__main__":
    service = get_repo_service()

    # 测试解析URL
    test_urls = [
        "https://github.com/zxh0305/Agent-V1.0.git",
        "git@github.com:owner/repo.git",
        "https://gitee.com/user/project",
        "https://gitlab.com/group/project.git"
    ]

    print("=" * 50)
    print("仓库URL解析测试")
    print("=" * 50)

    for url in test_urls:
        result = service.parse_repo_url(url)
        print(f"\nURL: {url}")
        print(f"解析结果: {result}")
