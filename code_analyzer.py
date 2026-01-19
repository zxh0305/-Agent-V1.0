#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
代码分析服务模块
================

本模块实现代码分析和优化建议功能：
- 代码结构分析
- 代码质量评估
- 优化建议生成
- 代码修改生成（通过LLM）

作者：学生开发团队
版本：1.0.0
"""

import os
import re
import ast
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class CodeMetrics:
    """代码度量数据类"""
    total_lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    functions: int = 0
    classes: int = 0
    imports: int = 0
    complexity: float = 0.0


@dataclass
class CodeIssue:
    """代码问题数据类"""
    type: str  # error/warning/suggestion
    message: str
    file: str = ""
    line: int = 0
    severity: str = "medium"  # low/medium/high


@dataclass
class FileAnalysis:
    """文件分析结果"""
    path: str
    language: str
    metrics: CodeMetrics
    issues: List[CodeIssue] = field(default_factory=list)
    structure: Dict[str, Any] = field(default_factory=dict)


class PythonAnalyzer:
    """Python代码分析器"""

    def __init__(self):
        """初始化Python分析器"""
        self.language = "python"

    def analyze_file(self, file_path: str, content: str = None) -> FileAnalysis:
        """
        分析Python文件

        Args:
            file_path: 文件路径
            content: 文件内容（可选，如果不提供则从文件读取）

        Returns:
            文件分析结果
        """
        if content is None:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except Exception as e:
                return FileAnalysis(
                    path=file_path,
                    language="python",
                    metrics=CodeMetrics(),
                    issues=[CodeIssue(
                        type="error",
                        message=f"无法读取文件: {e}",
                        file=file_path,
                        severity="high"
                    )]
                )

        metrics = self._calculate_metrics(content)
        structure = self._extract_structure(content)
        issues = self._find_issues(content, file_path)

        return FileAnalysis(
            path=file_path,
            language="python",
            metrics=metrics,
            issues=issues,
            structure=structure
        )

    def _calculate_metrics(self, content: str) -> CodeMetrics:
        """计算代码度量"""
        lines = content.split('\n')
        total_lines = len(lines)
        code_lines = 0
        comment_lines = 0
        blank_lines = 0

        in_multiline_string = False
        for line in lines:
            stripped = line.strip()

            if not stripped:
                blank_lines += 1
                continue

            # 检查多行字符串
            if '"""' in stripped or "'''" in stripped:
                count = stripped.count('"""') + stripped.count("'''")
                if count % 2 == 1:
                    in_multiline_string = not in_multiline_string

            if in_multiline_string:
                comment_lines += 1
            elif stripped.startswith('#'):
                comment_lines += 1
            else:
                code_lines += 1

        # 使用AST分析函数和类
        functions = 0
        classes = 0
        imports = 0

        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                    functions += 1
                elif isinstance(node, ast.ClassDef):
                    classes += 1
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    imports += 1

            # 计算复杂度（简化版圈复杂度）
            complexity = self._calculate_complexity(tree)

        except SyntaxError:
            pass

        return CodeMetrics(
            total_lines=total_lines,
            code_lines=code_lines,
            comment_lines=comment_lines,
            blank_lines=blank_lines,
            functions=functions,
            classes=classes,
            imports=imports,
            complexity=complexity
        )

    def _calculate_complexity(self, tree: ast.AST) -> float:
        """计算代码复杂度"""
        complexity = 1

        for node in ast.walk(tree):
            # 条件语句增加复杂度
            if isinstance(node, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1
            elif isinstance(node, ast.comprehension):
                complexity += 1

        return round(complexity, 2)

    def _extract_structure(self, content: str) -> Dict[str, Any]:
        """提取代码结构"""
        structure = {
            "classes": [],
            "functions": [],
            "imports": [],
            "global_variables": []
        }

        try:
            tree = ast.parse(content)

            for node in ast.iter_child_nodes(tree):
                if isinstance(node, ast.ClassDef):
                    class_info = {
                        "name": node.name,
                        "line": node.lineno,
                        "methods": [],
                        "bases": [self._get_name(base) for base in node.bases],
                        "docstring": ast.get_docstring(node) or ""
                    }

                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            class_info["methods"].append({
                                "name": item.name,
                                "line": item.lineno,
                                "args": [arg.arg for arg in item.args.args],
                                "docstring": ast.get_docstring(item) or ""
                            })

                    structure["classes"].append(class_info)

                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    structure["functions"].append({
                        "name": node.name,
                        "line": node.lineno,
                        "args": [arg.arg for arg in node.args.args],
                        "docstring": ast.get_docstring(node) or "",
                        "decorators": [self._get_name(d) for d in node.decorator_list]
                    })

                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        structure["imports"].append({
                            "module": alias.name,
                            "alias": alias.asname,
                            "line": node.lineno
                        })

                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        structure["imports"].append({
                            "module": f"{module}.{alias.name}",
                            "alias": alias.asname,
                            "line": node.lineno,
                            "from_import": True
                        })

                elif isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            structure["global_variables"].append({
                                "name": target.id,
                                "line": node.lineno
                            })

        except SyntaxError as e:
            structure["parse_error"] = str(e)

        return structure

    def _get_name(self, node) -> str:
        """获取AST节点的名称"""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_name(node.value)}.{node.attr}"
        elif isinstance(node, ast.Call):
            return self._get_name(node.func)
        return str(node)

    def _find_issues(self, content: str, file_path: str) -> List[CodeIssue]:
        """发现代码问题"""
        issues = []
        lines = content.split('\n')

        # 检查语法错误
        try:
            ast.parse(content)
        except SyntaxError as e:
            issues.append(CodeIssue(
                type="error",
                message=f"语法错误: {e.msg}",
                file=file_path,
                line=e.lineno or 0,
                severity="high"
            ))
            return issues

        # 检查常见问题
        for i, line in enumerate(lines, 1):
            stripped = line.strip()

            # 检查过长的行
            if len(line) > 120:
                issues.append(CodeIssue(
                    type="warning",
                    message=f"行过长 ({len(line)} 字符，建议不超过 120)",
                    file=file_path,
                    line=i,
                    severity="low"
                ))

            # 检查TODO/FIXME
            if 'TODO' in stripped or 'FIXME' in stripped:
                issues.append(CodeIssue(
                    type="suggestion",
                    message="发现待办事项标记",
                    file=file_path,
                    line=i,
                    severity="low"
                ))

            # 检查print语句（可能是调试代码）
            if re.match(r'^\s*print\s*\(', line):
                issues.append(CodeIssue(
                    type="suggestion",
                    message="发现print语句，可能是调试代码",
                    file=file_path,
                    line=i,
                    severity="low"
                ))

            # 检查魔法数字
            if re.search(r'[=<>]\s*\d{3,}', stripped) and 'line' not in stripped.lower():
                issues.append(CodeIssue(
                    type="suggestion",
                    message="发现魔法数字，建议使用常量",
                    file=file_path,
                    line=i,
                    severity="low"
                ))

        # 检查函数复杂度
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    func_complexity = self._calculate_function_complexity(node)
                    if func_complexity > 10:
                        issues.append(CodeIssue(
                            type="warning",
                            message=f"函数 '{node.name}' 复杂度过高 ({func_complexity})，建议拆分",
                            file=file_path,
                            line=node.lineno,
                            severity="medium"
                        ))

                    # 检查函数参数过多
                    if len(node.args.args) > 7:
                        issues.append(CodeIssue(
                            type="warning",
                            message=f"函数 '{node.name}' 参数过多 ({len(node.args.args)})，建议优化",
                            file=file_path,
                            line=node.lineno,
                            severity="medium"
                        ))

        except:
            pass

        return issues

    def _calculate_function_complexity(self, node: ast.AST) -> int:
        """计算单个函数的复杂度"""
        complexity = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        return complexity


class JavaScriptAnalyzer:
    """JavaScript代码分析器（简化版）"""

    def __init__(self):
        self.language = "javascript"

    def analyze_file(self, file_path: str, content: str = None) -> FileAnalysis:
        """分析JavaScript文件"""
        if content is None:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except Exception as e:
                return FileAnalysis(
                    path=file_path,
                    language="javascript",
                    metrics=CodeMetrics(),
                    issues=[CodeIssue(
                        type="error",
                        message=f"无法读取文件: {e}",
                        file=file_path,
                        severity="high"
                    )]
                )

        metrics = self._calculate_metrics(content)
        structure = self._extract_structure(content)
        issues = self._find_issues(content, file_path)

        return FileAnalysis(
            path=file_path,
            language="javascript",
            metrics=metrics,
            issues=issues,
            structure=structure
        )

    def _calculate_metrics(self, content: str) -> CodeMetrics:
        """计算代码度量"""
        lines = content.split('\n')
        total_lines = len(lines)
        code_lines = 0
        comment_lines = 0
        blank_lines = 0

        in_multiline_comment = False
        for line in lines:
            stripped = line.strip()

            if not stripped:
                blank_lines += 1
                continue

            if in_multiline_comment:
                comment_lines += 1
                if '*/' in stripped:
                    in_multiline_comment = False
            elif stripped.startswith('//'):
                comment_lines += 1
            elif '/*' in stripped:
                comment_lines += 1
                if '*/' not in stripped:
                    in_multiline_comment = True
            else:
                code_lines += 1

        # 统计函数和类
        functions = len(re.findall(r'\bfunction\s+\w+|\bconst\s+\w+\s*=\s*(?:async\s*)?\(', content))
        classes = len(re.findall(r'\bclass\s+\w+', content))
        imports = len(re.findall(r'\b(?:import|require)\s*\(?\s*[\'"]', content))

        return CodeMetrics(
            total_lines=total_lines,
            code_lines=code_lines,
            comment_lines=comment_lines,
            blank_lines=blank_lines,
            functions=functions,
            classes=classes,
            imports=imports
        )

    def _extract_structure(self, content: str) -> Dict[str, Any]:
        """提取代码结构"""
        structure = {
            "classes": [],
            "functions": [],
            "imports": []
        }

        # 提取类
        for match in re.finditer(r'class\s+(\w+)(?:\s+extends\s+(\w+))?', content):
            structure["classes"].append({
                "name": match.group(1),
                "extends": match.group(2)
            })

        # 提取函数
        for match in re.finditer(r'(?:function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\()', content):
            name = match.group(1) or match.group(2)
            if name:
                structure["functions"].append({"name": name})

        # 提取导入
        for match in re.finditer(r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]', content):
            structure["imports"].append({"module": match.group(1)})

        return structure

    def _find_issues(self, content: str, file_path: str) -> List[CodeIssue]:
        """发现代码问题"""
        issues = []
        lines = content.split('\n')

        for i, line in enumerate(lines, 1):
            # 检查console.log
            if 'console.log' in line:
                issues.append(CodeIssue(
                    type="suggestion",
                    message="发现console.log，可能是调试代码",
                    file=file_path,
                    line=i,
                    severity="low"
                ))

            # 检查var使用
            if re.search(r'\bvar\s+', line):
                issues.append(CodeIssue(
                    type="suggestion",
                    message="建议使用let/const替代var",
                    file=file_path,
                    line=i,
                    severity="low"
                ))

        return issues


class CodeAnalyzerService:
    """
    代码分析服务

    支持多语言代码分析和优化建议
    """

    # 支持的语言和对应的文件扩展名
    LANGUAGE_EXTENSIONS = {
        "python": [".py", ".pyw"],
        "javascript": [".js", ".jsx", ".mjs"],
        "typescript": [".ts", ".tsx"],
        "java": [".java"],
        "go": [".go"],
        "rust": [".rs"],
        "c": [".c", ".h"],
        "cpp": [".cpp", ".cc", ".cxx", ".hpp"],
    }

    def __init__(self):
        """初始化代码分析服务"""
        self.analyzers = {
            "python": PythonAnalyzer(),
            "javascript": JavaScriptAnalyzer(),
        }
        self._llm_service = None

    def _get_llm_service(self):
        """获取LLM服务实例"""
        if self._llm_service is None:
            try:
                from llm_client import get_llm_service
                self._llm_service = get_llm_service()
            except ImportError:
                logger.warning("LLM服务未找到")
        return self._llm_service

    def detect_language(self, file_path: str) -> str:
        """检测文件语言"""
        ext = Path(file_path).suffix.lower()
        for lang, exts in self.LANGUAGE_EXTENSIONS.items():
            if ext in exts:
                return lang
        return "unknown"

    def analyze_file(self, file_path: str, content: str = None) -> Dict[str, Any]:
        """
        分析单个文件

        Args:
            file_path: 文件路径
            content: 文件内容（可选）

        Returns:
            分析结果
        """
        language = self.detect_language(file_path)

        if language in self.analyzers:
            analysis = self.analyzers[language].analyze_file(file_path, content)
            return {
                "success": True,
                "data": {
                    "path": analysis.path,
                    "language": analysis.language,
                    "metrics": {
                        "total_lines": analysis.metrics.total_lines,
                        "code_lines": analysis.metrics.code_lines,
                        "comment_lines": analysis.metrics.comment_lines,
                        "blank_lines": analysis.metrics.blank_lines,
                        "functions": analysis.metrics.functions,
                        "classes": analysis.metrics.classes,
                        "imports": analysis.metrics.imports,
                        "complexity": analysis.metrics.complexity
                    },
                    "issues": [
                        {
                            "type": issue.type,
                            "message": issue.message,
                            "line": issue.line,
                            "severity": issue.severity
                        }
                        for issue in analysis.issues
                    ],
                    "structure": analysis.structure
                }
            }
        else:
            # 基础分析
            if content is None:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                except:
                    return {"success": False, "error": "无法读取文件"}

            lines = content.split('\n')
            return {
                "success": True,
                "data": {
                    "path": file_path,
                    "language": language,
                    "metrics": {
                        "total_lines": len(lines),
                        "code_lines": len([l for l in lines if l.strip()]),
                        "blank_lines": len([l for l in lines if not l.strip()])
                    },
                    "issues": [],
                    "structure": {}
                }
            }

    def analyze_directory(self, dir_path: str, recursive: bool = True,
                         exclude_patterns: List[str] = None) -> Dict[str, Any]:
        """
        分析目录中的所有代码文件

        Args:
            dir_path: 目录路径
            recursive: 是否递归分析子目录
            exclude_patterns: 排除的文件/目录模式

        Returns:
            分析结果
        """
        exclude_patterns = exclude_patterns or [
            '__pycache__', 'node_modules', '.git', 'venv', 'env',
            '.idea', '.vscode', 'dist', 'build', '*.pyc', '*.pyo'
        ]

        results = {
            "files": [],
            "summary": {
                "total_files": 0,
                "total_lines": 0,
                "total_code_lines": 0,
                "total_issues": 0,
                "languages": {},
                "issues_by_severity": {"high": 0, "medium": 0, "low": 0}
            }
        }

        def should_exclude(path: str) -> bool:
            """检查是否应该排除"""
            for pattern in exclude_patterns:
                if pattern in path:
                    return True
            return False

        # 遍历目录
        all_extensions = []
        for exts in self.LANGUAGE_EXTENSIONS.values():
            all_extensions.extend(exts)

        path = Path(dir_path)
        if recursive:
            files = path.rglob('*')
        else:
            files = path.glob('*')

        for file_path in files:
            if file_path.is_file() and not should_exclude(str(file_path)):
                if file_path.suffix.lower() in all_extensions:
                    analysis = self.analyze_file(str(file_path))
                    if analysis["success"]:
                        data = analysis["data"]
                        results["files"].append(data)

                        # 更新统计
                        results["summary"]["total_files"] += 1
                        results["summary"]["total_lines"] += data["metrics"]["total_lines"]
                        results["summary"]["total_code_lines"] += data["metrics"].get("code_lines", 0)
                        results["summary"]["total_issues"] += len(data["issues"])

                        # 语言统计
                        lang = data["language"]
                        if lang not in results["summary"]["languages"]:
                            results["summary"]["languages"][lang] = 0
                        results["summary"]["languages"][lang] += 1

                        # 问题严重程度统计
                        for issue in data["issues"]:
                            severity = issue.get("severity", "low")
                            results["summary"]["issues_by_severity"][severity] += 1

        return {"success": True, "data": results}

    def generate_optimization_suggestions(self, analysis_result: Dict[str, Any],
                                          use_llm: bool = True) -> Dict[str, Any]:
        """
        生成优化建议

        Args:
            analysis_result: 分析结果
            use_llm: 是否使用LLM生成建议

        Returns:
            优化建议
        """
        suggestions = []

        if not analysis_result.get("success"):
            return {"success": False, "error": "分析结果无效"}

        data = analysis_result.get("data", {})

        # 基于规则的建议
        metrics = data.get("metrics", {})
        issues = data.get("issues", [])

        # 代码行数建议
        if metrics.get("total_lines", 0) > 500:
            suggestions.append({
                "type": "structure",
                "message": "文件行数超过500行，建议拆分为多个模块",
                "priority": "medium"
            })

        # 复杂度建议
        if metrics.get("complexity", 0) > 20:
            suggestions.append({
                "type": "complexity",
                "message": f"代码复杂度较高 ({metrics['complexity']})，建议简化逻辑",
                "priority": "high"
            })

        # 注释率建议
        code_lines = metrics.get("code_lines", 1)
        comment_lines = metrics.get("comment_lines", 0)
        if code_lines > 0:
            comment_ratio = comment_lines / code_lines
            if comment_ratio < 0.1:
                suggestions.append({
                    "type": "documentation",
                    "message": "注释较少，建议添加更多文档注释",
                    "priority": "low"
                })

        # 基于发现的问题生成建议
        high_severity_count = len([i for i in issues if i.get("severity") == "high"])
        if high_severity_count > 0:
            suggestions.append({
                "type": "quality",
                "message": f"发现 {high_severity_count} 个高优先级问题，需要立即修复",
                "priority": "high"
            })

        # 使用LLM生成更智能的建议
        if use_llm:
            llm_service = self._get_llm_service()
            if llm_service and llm_service.is_available():
                structure = data.get("structure", {})
                prompt = f"""请根据以下代码分析结果，提供具体的优化建议：

代码度量：
- 总行数：{metrics.get('total_lines', 0)}
- 代码行：{metrics.get('code_lines', 0)}
- 函数数：{metrics.get('functions', 0)}
- 类数：{metrics.get('classes', 0)}
- 复杂度：{metrics.get('complexity', 0)}

代码结构：
- 类：{len(structure.get('classes', []))} 个
- 函数：{len(structure.get('functions', []))} 个

发现的问题：
{chr(10).join([f"- [{i.get('severity')}] {i.get('message')}" for i in issues[:10]])}

请提供3-5条具体的优化建议，每条建议包含问题描述和解决方案。"""

                try:
                    result = llm_service.chat(prompt)
                    if result.get("success"):
                        suggestions.append({
                            "type": "llm_analysis",
                            "message": result.get("response", ""),
                            "priority": "medium",
                            "source": "llm"
                        })
                except Exception as e:
                    logger.warning(f"LLM建议生成失败: {e}")

        return {
            "success": True,
            "data": {
                "suggestions": suggestions,
                "total": len(suggestions)
            }
        }

    def generate_code_modification(self, file_path: str, content: str,
                                   requirement: str) -> Dict[str, Any]:
        """
        根据需求生成代码修改

        Args:
            file_path: 文件路径
            content: 原始代码内容
            requirement: 修改需求描述

        Returns:
            修改后的代码
        """
        llm_service = self._get_llm_service()
        if not llm_service or not llm_service.is_available():
            return {"success": False, "error": "LLM服务不可用，无法生成代码修改"}

        language = self.detect_language(file_path)

        prompt = f"""你是一个专业的{language}开发者。请根据以下需求修改代码：

需求描述：
{requirement}

原始代码（{file_path}）：
```{language}
{content}
```

请直接输出修改后的完整代码，不需要解释。只输出代码，不要有任何其他内容。"""

        try:
            result = llm_service.chat(prompt)
            if result.get("success"):
                response = result.get("response", "")

                # 提取代码块
                code_match = re.search(r'```(?:\w+)?\n(.*?)```', response, re.DOTALL)
                if code_match:
                    modified_code = code_match.group(1).strip()
                else:
                    modified_code = response.strip()

                return {
                    "success": True,
                    "data": {
                        "original": content,
                        "modified": modified_code,
                        "requirement": requirement
                    }
                }
            else:
                return {"success": False, "error": result.get("error", "生成代码修改失败")}

        except Exception as e:
            logger.error(f"生成代码修改失败: {e}")
            return {"success": False, "error": str(e)}

    def generate_code_review(self, content: str, language: str = "python") -> Dict[str, Any]:
        """
        生成代码审查报告

        Args:
            content: 代码内容
            language: 编程语言

        Returns:
            代码审查报告
        """
        llm_service = self._get_llm_service()
        if not llm_service or not llm_service.is_available():
            # 回退到基于规则的审查
            return self._rule_based_review(content, language)

        prompt = f"""请对以下{language}代码进行专业的代码审查，包括：
1. 代码质量评估（1-10分）
2. 潜在bug或问题
3. 性能优化建议
4. 代码风格建议
5. 安全性问题

代码：
```{language}
{content}
```

请以结构化的方式输出审查结果。"""

        try:
            result = llm_service.chat(prompt)
            if result.get("success"):
                return {
                    "success": True,
                    "data": {
                        "review": result.get("response", ""),
                        "source": "llm"
                    }
                }
        except Exception as e:
            logger.warning(f"LLM代码审查失败: {e}")

        return self._rule_based_review(content, language)

    def _rule_based_review(self, content: str, language: str) -> Dict[str, Any]:
        """基于规则的代码审查"""
        analysis = self.analyze_file(f"temp.{language}", content)
        if not analysis.get("success"):
            return analysis

        data = analysis["data"]
        issues = data.get("issues", [])
        metrics = data.get("metrics", {})

        review = f"""## 代码审查报告

### 代码度量
- 总行数：{metrics.get('total_lines', 0)}
- 代码行数：{metrics.get('code_lines', 0)}
- 注释行数：{metrics.get('comment_lines', 0)}
- 函数数量：{metrics.get('functions', 0)}
- 类数量：{metrics.get('classes', 0)}
- 圈复杂度：{metrics.get('complexity', 0)}

### 发现的问题
"""
        if issues:
            for issue in issues:
                review += f"- [{issue.get('severity', 'low').upper()}] 第{issue.get('line', 0)}行: {issue.get('message', '')}\n"
        else:
            review += "- 未发现明显问题\n"

        # 评分
        score = 10
        score -= len([i for i in issues if i.get("severity") == "high"]) * 2
        score -= len([i for i in issues if i.get("severity") == "medium"]) * 1
        score -= len([i for i in issues if i.get("severity") == "low"]) * 0.5
        score = max(1, min(10, score))

        review += f"\n### 综合评分：{score:.1f}/10"

        return {
            "success": True,
            "data": {
                "review": review,
                "score": score,
                "source": "rule"
            }
        }


# 全局代码分析服务实例
_analyzer_service: Optional[CodeAnalyzerService] = None


def get_code_analyzer() -> CodeAnalyzerService:
    """获取全局代码分析服务实例"""
    global _analyzer_service
    if _analyzer_service is None:
        _analyzer_service = CodeAnalyzerService()
    return _analyzer_service


# 测试代码
if __name__ == "__main__":
    analyzer = get_code_analyzer()

    # 测试分析当前文件
    print("=" * 50)
    print("代码分析测试")
    print("=" * 50)

    result = analyzer.analyze_file(__file__)
    if result["success"]:
        data = result["data"]
        print(f"\n文件: {data['path']}")
        print(f"语言: {data['language']}")
        print(f"总行数: {data['metrics']['total_lines']}")
        print(f"代码行数: {data['metrics']['code_lines']}")
        print(f"函数数量: {data['metrics']['functions']}")
        print(f"类数量: {data['metrics']['classes']}")
        print(f"问题数量: {len(data['issues'])}")
