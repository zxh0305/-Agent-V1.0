#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Web 交互界面模块
================

本模块使用 Streamlit 实现智能 Agent 平台的 Web 交互界面，包括：
1. 任务输入框（支持文本+文件上传）
2. 工具开关（可选择启用/禁用工具）
3. 任务执行进度展示
4. 结果展示区（文本+图片+文件下载）
5. 历史任务列表
6. 系统设置页面（V4.0新增）

作者：学生开发团队
版本：4.0.0

运行方式：
    streamlit run app.py
"""

import os
import sys
import json
import time
import base64
import tempfile
from datetime import datetime
from typing import Dict, Any, List, Optional

# Streamlit 界面库
import streamlit as st

# 导入自定义模块
from agent_core import TaskAgent, create_agent, TaskStatus
from tool_pool import ToolManager, create_tool_manager
from task_manager import TaskManager, create_task_manager, TaskStatus as TMTaskStatus, TaskPriority
from settings_manager import get_settings_manager, reload_settings


# ============================================================
# 页面配置和样式
# ============================================================

def setup_page():
    """配置页面基本设置"""
    st.set_page_config(
        page_title="智能任务处理 Agent 平台 V4.0",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # 自定义 CSS 样式
    st.markdown("""
        <style>
        .main-header {
            font-size: 2.5rem;
            font-weight: bold;
            color: #1f77b4;
            text-align: center;
            margin-bottom: 1rem;
        }
        .sub-header {
            font-size: 1.2rem;
            color: #666;
            text-align: center;
            margin-bottom: 2rem;
        }
        .status-pending {
            color: #ff9800;
            font-weight: bold;
        }
        .status-executing {
            color: #2196f3;
            font-weight: bold;
        }
        .status-completed {
            color: #4caf50;
            font-weight: bold;
        }
        .status-failed {
            color: #f44336;
            font-weight: bold;
        }
        .tool-card {
            background-color: #f5f5f5;
            border-radius: 10px;
            padding: 1rem;
            margin: 0.5rem 0;
        }
        .step-card {
            background-color: #e3f2fd;
            border-left: 4px solid #2196f3;
            padding: 0.5rem 1rem;
            margin: 0.5rem 0;
            border-radius: 0 5px 5px 0;
        }
        .result-card {
            background-color: #e8f5e9;
            border-left: 4px solid #4caf50;
            padding: 1rem;
            margin: 1rem 0;
            border-radius: 0 5px 5px 0;
        }
        .error-card {
            background-color: #ffebee;
            border-left: 4px solid #f44336;
            padding: 1rem;
            margin: 1rem 0;
            border-radius: 0 5px 5px 0;
        }
        </style>
    """, unsafe_allow_html=True)


def init_session_state():
    """初始化会话状态"""
    if 'agent' not in st.session_state:
        st.session_state.agent = create_agent()

    if 'tool_manager' not in st.session_state:
        st.session_state.tool_manager = create_tool_manager("data/schedules.db")
        st.session_state.agent.set_tool_manager(st.session_state.tool_manager)

    if 'task_manager' not in st.session_state:
        st.session_state.task_manager = create_task_manager("data/tasks.db", "exports")

    if 'current_task' not in st.session_state:
        st.session_state.current_task = None

    if 'execution_log' not in st.session_state:
        st.session_state.execution_log = []

    if 'uploaded_files' not in st.session_state:
        st.session_state.uploaded_files = {}

    if 'settings_manager' not in st.session_state:
        st.session_state.settings_manager = get_settings_manager()

    if 'show_settings' not in st.session_state:
        st.session_state.show_settings = False

    # 确保数据目录存在
    os.makedirs("data", exist_ok=True)
    os.makedirs("exports", exist_ok=True)
    os.makedirs("uploads", exist_ok=True)


# ============================================================
# 侧边栏组件
# ============================================================

def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.markdown("## 🛠️ 工具管理")

        # 获取工具列表
        tools = st.session_state.tool_manager.list_tools()

        # 工具开关
        st.markdown("### 启用/禁用工具")
        enabled_tools = []

        for tool in tools:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{get_tool_display_name(tool['name'])}**")
            with col2:
                is_enabled = st.checkbox(
                    "启用",
                    value=tool['enabled'],
                    key=f"tool_{tool['name']}",
                    label_visibility="collapsed"
                )
                if is_enabled:
                    enabled_tools.append(tool['name'])

        # 更新工具管理器的启用状态
        st.session_state.tool_manager.set_enabled_tools(enabled_tools)

        st.markdown("---")

        # 任务统计
        st.markdown("## 📊 任务统计")
        stats = st.session_state.task_manager.get_statistics()

        col1, col2 = st.columns(2)
        with col1:
            st.metric("总任务数", stats.get('total', 0))
            st.metric("已完成", stats.get('completed', 0))
        with col2:
            st.metric("今日任务", stats.get('today', 0))
            st.metric("失败", stats.get('failed', 0))

        st.markdown("---")

        # 快捷操作
        st.markdown("## ⚡ 快捷操作")

        if st.button("📥 导出历史任务", use_container_width=True):
            export_path = st.session_state.task_manager.export_batch_markdown()
            if export_path:
                st.success(f"导出成功: {export_path}")
            else:
                st.warning("没有可导出的任务")

        if st.button("🗑️ 清空执行日志", use_container_width=True):
            st.session_state.execution_log = []
            st.success("日志已清空")


def get_tool_display_name(tool_name: str) -> str:
    """获取工具的显示名称"""
    display_names = {
        "file_tool": "📄 文件处理",
        "data_tool": "📊 数据分析",
        "code_tool": "💻 代码运行",
        "paper_tool": "📚 文献查询",
        "schedule_tool": "📅 日程管理",
        "repo_developer_tool": "🔧 仓库开发"
    }
    return display_names.get(tool_name, tool_name)


# ============================================================
# 主界面组件
# ============================================================

def render_header():
    """渲染页面头部"""
    col1, col2, col3 = st.columns([1, 6, 1])

    with col1:
        pass  # 左侧留空

    with col2:
        st.markdown('<div class="main-header">🤖 智能任务处理 Agent 平台</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-header">输入自然语言任务，AI自动规划执行</div>', unsafe_allow_html=True)

    with col3:
        if st.button("⚙️ 设置", key="settings_btn", use_container_width=True):
            st.session_state.show_settings = True
            st.rerun()


def render_task_input():
    """渲染任务输入区域"""
    st.markdown("### 📝 任务输入")

    # 文本输入
    task_text = st.text_area(
        "请描述您的任务：",
        placeholder="例如：提取test.pdf中的表格并计算均值，然后画柱状图",
        height=100,
        key="task_input"
    )

    # 文件上传
    col1, col2 = st.columns([2, 1])

    with col1:
        uploaded_files = st.file_uploader(
            "上传文件（可选）",
            type=["pdf", "xlsx", "xls", "csv", "docx", "txt", "py"],
            accept_multiple_files=True,
            key="file_uploader"
        )

    with col2:
        priority = st.selectbox(
            "任务优先级",
            options=["普通", "高", "紧急"],
            index=0,
            key="task_priority"
        )

    # 处理上传的文件
    if uploaded_files:
        for uploaded_file in uploaded_files:
            file_path = save_uploaded_file(uploaded_file)
            st.session_state.uploaded_files[uploaded_file.name] = file_path
            st.info(f"✅ 已上传: {uploaded_file.name}")

    # 执行按钮
    col1, col2, col3 = st.columns([1, 1, 2])

    with col1:
        execute_button = st.button("🚀 执行任务", type="primary", use_container_width=True)

    with col2:
        clear_button = st.button("🔄 清空", use_container_width=True)

    if clear_button:
        st.session_state.current_task = None
        st.session_state.execution_log = []
        st.session_state.uploaded_files = {}
        st.rerun()

    if execute_button and task_text.strip():
        execute_task(task_text.strip(), priority)


def save_uploaded_file(uploaded_file) -> str:
    """保存上传的文件"""
    file_path = os.path.join("uploads", uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path


def execute_task(task_text: str, priority: str):
    """执行任务"""
    # 创建任务记录
    priority_map = {
        "普通": TaskPriority.MEDIUM,
        "高": TaskPriority.HIGH,
        "紧急": TaskPriority.URGENT
    }
    task_priority = priority_map.get(priority, TaskPriority.MEDIUM)

    task_record = st.session_state.task_manager.create_task(task_text, task_priority)
    st.session_state.current_task = task_record

    # 添加执行日志
    log_message(f"📋 创建任务: {task_record.task_id}")
    log_message(f"📝 任务内容: {task_text}")

    # 替换任务中的文件路径
    processed_task = task_text
    for filename, filepath in st.session_state.uploaded_files.items():
        if filename in processed_task:
            processed_task = processed_task.replace(filename, filepath)

    # 获取启用的工具列表
    enabled_tools = st.session_state.tool_manager.enabled_tools

    # 执行任务
    st.session_state.task_manager.update_task_status(
        task_record.task_id,
        TMTaskStatus.EXECUTING
    )

    log_message("🔄 开始解析和执行任务...")

    # 调用 Agent 处理任务
    result = st.session_state.agent.process_task(processed_task, enabled_tools)

    if result["success"]:
        st.session_state.task_manager.update_task_status(
            task_record.task_id,
            TMTaskStatus.COMPLETED
        )
        st.session_state.task_manager.set_final_result(
            task_record.task_id,
            result.get("final_result", "")
        )
        log_message("✅ 任务执行完成")
    else:
        st.session_state.task_manager.update_task_status(
            task_record.task_id,
            TMTaskStatus.FAILED,
            result.get("error", "未知错误")
        )
        log_message(f"❌ 任务执行失败: {result.get('error', '未知错误')}")

    # 保存结果到当前任务
    st.session_state.current_task = st.session_state.task_manager.get_task(task_record.task_id)
    st.session_state.current_result = result


def log_message(message: str):
    """添加日志消息"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    st.session_state.execution_log.append(f"[{timestamp}] {message}")


def render_execution_progress():
    """渲染执行进度"""
    st.markdown("### ⏳ 执行进度")

    if not st.session_state.execution_log:
        st.info("暂无执行记录，请输入任务并点击执行")
        return

    # 显示执行日志
    log_container = st.container()
    with log_container:
        for log in st.session_state.execution_log[-10:]:  # 显示最近10条
            st.text(log)

    # 如果有当前任务，显示步骤详情
    if hasattr(st.session_state, 'current_result') and st.session_state.current_result:
        result = st.session_state.current_result
        if result.get("plan"):
            plan = result["plan"]
            st.markdown("#### 执行步骤详情")

            for sub_task in plan.sub_tasks:
                status_icon = get_status_icon(sub_task.status)
                with st.expander(f"{status_icon} 步骤 {sub_task.order}: {sub_task.description}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**工具**: {get_tool_display_name(sub_task.matched_tool.value) if sub_task.matched_tool else '无'}")
                    with col2:
                        st.write(f"**状态**: {sub_task.status.value}")

                    if sub_task.params:
                        st.write("**参数**:")
                        st.json(sub_task.params)

                    if sub_task.result:
                        st.write("**结果**:")
                        st.json(sub_task.result)


def get_status_icon(status) -> str:
    """获取状态图标"""
    status_icons = {
        TaskStatus.PENDING: "⏳",
        TaskStatus.PARSING: "🔍",
        TaskStatus.EXECUTING: "🔄",
        TaskStatus.COMPLETED: "✅",
        TaskStatus.FAILED: "❌"
    }
    return status_icons.get(status, "❓")


def render_result_area():
    """渲染结果展示区域"""
    st.markdown("### 📊 执行结果")

    if not hasattr(st.session_state, 'current_result') or not st.session_state.current_result:
        st.info("执行任务后，结果将在此显示")
        return

    result = st.session_state.current_result

    if result["success"]:
        # 成功结果
        st.markdown('<div class="result-card">', unsafe_allow_html=True)
        st.markdown("#### ✅ 任务执行成功")
        st.markdown(result.get("final_result", ""))
        st.markdown('</div>', unsafe_allow_html=True)

        # 检查是否有生成的图片
        if result.get("execution_result"):
            for sub_result in result["execution_result"].get("sub_task_results", []):
                if sub_result.get("result", {}).get("data", {}).get("output_path"):
                    output_path = sub_result["result"]["data"]["output_path"]
                    if os.path.exists(output_path) and output_path.endswith(('.png', '.jpg', '.jpeg')):
                        st.image(output_path, caption="生成的图表")

                        # 提供下载按钮
                        with open(output_path, "rb") as f:
                            st.download_button(
                                label="📥 下载图表",
                                data=f,
                                file_name=os.path.basename(output_path),
                                mime="image/png"
                            )

    else:
        # 失败结果
        st.markdown('<div class="error-card">', unsafe_allow_html=True)
        st.markdown("#### ❌ 任务执行失败")
        st.error(result.get("error", "未知错误"))
        st.markdown('</div>', unsafe_allow_html=True)

    # 导出按钮
    if st.session_state.current_task:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📄 导出为 Markdown", use_container_width=True):
                export_path = st.session_state.task_manager.export_task_markdown(
                    st.session_state.current_task.task_id
                )
                if export_path:
                    st.success(f"导出成功: {export_path}")
                    with open(export_path, "r", encoding="utf-8") as f:
                        st.download_button(
                            label="📥 下载报告",
                            data=f.read(),
                            file_name=os.path.basename(export_path),
                            mime="text/markdown"
                        )


def render_history():
    """渲染历史任务列表"""
    st.markdown("### 📜 历史任务")

    tasks = st.session_state.task_manager.get_recent_tasks(10)

    if not tasks:
        st.info("暂无历史任务")
        return

    for task in tasks:
        status_icon = "✅" if task.status == TMTaskStatus.COMPLETED else "❌" if task.status == TMTaskStatus.FAILED else "⏳"
        with st.expander(f"{status_icon} {task.task_id} - {task.user_input[:50]}..."):
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**状态**: {task.status.value}")
                st.write(f"**创建时间**: {task.created_at}")
            with col2:
                st.write(f"**优先级**: {task.priority.name}")
                st.write(f"**步骤数**: {len(task.steps)}")

            if task.final_result:
                st.write("**结果**:")
                st.write(task.final_result[:200] + "..." if len(task.final_result) > 200 else task.final_result)

            # 操作按钮
            col1, col2 = st.columns(2)
            with col1:
                if st.button(f"📄 导出", key=f"export_{task.task_id}"):
                    export_path = st.session_state.task_manager.export_task_markdown(task.task_id)
                    if export_path:
                        st.success(f"导出成功")
            with col2:
                if st.button(f"🗑️ 删除", key=f"delete_{task.task_id}"):
                    st.session_state.task_manager.delete_task(task.task_id)
                    st.rerun()


# ============================================================
# 示例任务展示
# ============================================================

def render_examples():
    """渲染示例任务"""
    st.markdown("### 💡 示例任务")

    examples = [
        {
            "title": "📊 数据分析",
            "task": "提取test.pdf中的表格并计算均值",
            "description": "从PDF文件中提取表格数据，并进行统计分析"
        },
        {
            "title": "📈 图表生成",
            "task": "读取data.csv数据并画柱状图",
            "description": "读取CSV数据文件，生成可视化图表"
        },
        {
            "title": "📚 文献搜索",
            "task": "搜索机器学习相关文献",
            "description": "在本地文献库中搜索相关论文"
        },
        {
            "title": "📅 日程管理",
            "task": "添加明天上午10:00的会议日程",
            "description": "创建新的日程提醒"
        }
    ]

    cols = st.columns(2)
    for i, example in enumerate(examples):
        with cols[i % 2]:
            with st.container():
                st.markdown(f"**{example['title']}**")
                st.caption(example['description'])
                if st.button(f"使用此示例", key=f"example_{i}"):
                    st.session_state.task_input = example['task']
                    st.rerun()


# ============================================================
# 设置页面组件（V4.0新增）
# ============================================================

def render_settings_page():
    """渲染设置页面"""
    st.markdown("## ⚙️ 系统设置")

    settings = st.session_state.settings_manager

    # 返回按钮
    if st.button("← 返回主页", key="back_to_main"):
        st.session_state.show_settings = False
        st.rerun()

    st.markdown("---")

    # 创建标签页
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🤖 大模型配置",
        "🔗 代码仓库",
        "🌐 翻译服务",
        "📚 文献搜索",
        "⚡ 系统设置"
    ])

    # 标签页1：大模型配置
    with tab1:
        render_llm_settings(settings)

    # 标签页2：代码仓库配置
    with tab2:
        render_repo_settings(settings)

    # 标签页3：翻译服务配置
    with tab3:
        render_translate_settings(settings)

    # 标签页4：文献搜索配置
    with tab4:
        render_paper_search_settings(settings)

    # 标签页5：系统设置
    with tab5:
        render_system_settings(settings)


def render_llm_settings(settings):
    """渲染大模型配置"""
    st.markdown("### 大模型服务配置")

    # 选择提供商
    current_provider = settings.get("llm.provider", "siliconflow")
    providers = ["siliconflow", "qwen", "openai", "zhipu", "ollama"]
    provider_names = {
        "siliconflow": "硅基流动 (SiliconFlow)",
        "qwen": "通义千问 (阿里云)",
        "openai": "OpenAI",
        "zhipu": "智谱AI",
        "ollama": "Ollama (本地)"
    }

    provider = st.selectbox(
        "选择大模型提供商",
        options=providers,
        index=providers.index(current_provider) if current_provider in providers else 0,
        format_func=lambda x: provider_names.get(x, x),
        key="llm_provider_select"
    )

    st.markdown("---")

    # 根据选择的提供商显示不同的配置项
    if provider == "siliconflow":
        st.markdown("#### 硅基流动配置")
        st.caption("获取API Key: https://cloud.siliconflow.cn/")
        st.info("硅基流动提供多种开源模型，性价比高，推荐使用")

        sf_api_key = st.text_input(
            "API Key",
            value=settings.get("llm.siliconflow.api_key", ""),
            type="password",
            key="siliconflow_api_key"
        )
        sf_model = st.selectbox(
            "模型",
            options=[
                "Qwen/Qwen2.5-7B-Instruct",
                "Qwen/Qwen2.5-14B-Instruct",
                "Qwen/Qwen2.5-32B-Instruct",
                "Qwen/Qwen2.5-72B-Instruct",
                "deepseek-ai/DeepSeek-V2.5",
                "THUDM/glm-4-9b-chat",
                "meta-llama/Meta-Llama-3.1-8B-Instruct",
                "meta-llama/Meta-Llama-3.1-70B-Instruct"
            ],
            index=0,
            key="siliconflow_model"
        )
        # 检查当前配置的模型是否在列表中
        current_model = settings.get("llm.siliconflow.model", "Qwen/Qwen2.5-7B-Instruct")
        if current_model not in [
            "Qwen/Qwen2.5-7B-Instruct", "Qwen/Qwen2.5-14B-Instruct",
            "Qwen/Qwen2.5-32B-Instruct", "Qwen/Qwen2.5-72B-Instruct",
            "deepseek-ai/DeepSeek-V2.5", "THUDM/glm-4-9b-chat",
            "meta-llama/Meta-Llama-3.1-8B-Instruct", "meta-llama/Meta-Llama-3.1-70B-Instruct"
        ]:
            sf_model = current_model

        sf_temperature = st.slider(
            "Temperature",
            min_value=0.0, max_value=1.0,
            value=float(settings.get("llm.siliconflow.temperature", 0.7)),
            step=0.1,
            key="siliconflow_temperature"
        )

        if st.button("保存硅基流动配置", key="save_siliconflow"):
            settings.set("llm.provider", "siliconflow")
            settings.set("llm.siliconflow.api_key", sf_api_key)
            settings.set("llm.siliconflow.model", sf_model)
            settings.set("llm.siliconflow.temperature", sf_temperature)
            if settings.save():
                st.success("✅ 硅基流动配置已保存")
            else:
                st.error("❌ 保存失败")

    elif provider == "qwen":
        st.markdown("#### 通义千问配置")
        st.caption("获取API Key: https://dashscope.console.aliyun.com/")

        qwen_api_key = st.text_input(
            "API Key",
            value=settings.get("llm.qwen.api_key", ""),
            type="password",
            key="qwen_api_key"
        )
        qwen_model = st.selectbox(
            "模型",
            options=["qwen-turbo", "qwen-plus", "qwen-max"],
            index=["qwen-turbo", "qwen-plus", "qwen-max"].index(
                settings.get("llm.qwen.model", "qwen-turbo")
            ) if settings.get("llm.qwen.model", "qwen-turbo") in ["qwen-turbo", "qwen-plus", "qwen-max"] else 0,
            key="qwen_model"
        )
        qwen_temperature = st.slider(
            "Temperature",
            min_value=0.0, max_value=1.0,
            value=float(settings.get("llm.qwen.temperature", 0.7)),
            step=0.1,
            key="qwen_temperature"
        )

        if st.button("保存通义千问配置", key="save_qwen"):
            settings.set("llm.provider", "qwen")
            settings.set("llm.qwen.api_key", qwen_api_key)
            settings.set("llm.qwen.model", qwen_model)
            settings.set("llm.qwen.temperature", qwen_temperature)
            if settings.save():
                st.success("✅ 通义千问配置已保存")
            else:
                st.error("❌ 保存失败")

    elif provider == "openai":
        st.markdown("#### OpenAI 配置")
        st.caption("获取API Key: https://platform.openai.com/api-keys")

        openai_api_key = st.text_input(
            "API Key",
            value=settings.get("llm.openai.api_key", ""),
            type="password",
            key="openai_api_key"
        )
        openai_base_url = st.text_input(
            "Base URL",
            value=settings.get("llm.openai.base_url", "https://api.openai.com/v1"),
            key="openai_base_url"
        )
        openai_model = st.selectbox(
            "模型",
            options=["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"],
            index=["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"].index(
                settings.get("llm.openai.model", "gpt-3.5-turbo")
            ) if settings.get("llm.openai.model", "gpt-3.5-turbo") in ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"] else 0,
            key="openai_model"
        )
        openai_temperature = st.slider(
            "Temperature",
            min_value=0.0, max_value=1.0,
            value=float(settings.get("llm.openai.temperature", 0.7)),
            step=0.1,
            key="openai_temperature"
        )

        if st.button("保存OpenAI配置", key="save_openai"):
            settings.set("llm.provider", "openai")
            settings.set("llm.openai.api_key", openai_api_key)
            settings.set("llm.openai.base_url", openai_base_url)
            settings.set("llm.openai.model", openai_model)
            settings.set("llm.openai.temperature", openai_temperature)
            if settings.save():
                st.success("✅ OpenAI 配置已保存")
            else:
                st.error("❌ 保存失败")

    elif provider == "zhipu":
        st.markdown("#### 智谱AI配置")
        st.caption("获取API Key: https://open.bigmodel.cn/")

        zhipu_api_key = st.text_input(
            "API Key",
            value=settings.get("llm.zhipu.api_key", ""),
            type="password",
            key="zhipu_api_key"
        )
        zhipu_model = st.selectbox(
            "模型",
            options=["glm-4-flash", "glm-4", "glm-4-plus"],
            index=["glm-4-flash", "glm-4", "glm-4-plus"].index(
                settings.get("llm.zhipu.model", "glm-4-flash")
            ) if settings.get("llm.zhipu.model", "glm-4-flash") in ["glm-4-flash", "glm-4", "glm-4-plus"] else 0,
            key="zhipu_model"
        )
        zhipu_temperature = st.slider(
            "Temperature",
            min_value=0.0, max_value=1.0,
            value=float(settings.get("llm.zhipu.temperature", 0.7)),
            step=0.1,
            key="zhipu_temperature"
        )

        if st.button("保存智谱AI配置", key="save_zhipu"):
            settings.set("llm.provider", "zhipu")
            settings.set("llm.zhipu.api_key", zhipu_api_key)
            settings.set("llm.zhipu.model", zhipu_model)
            settings.set("llm.zhipu.temperature", zhipu_temperature)
            if settings.save():
                st.success("✅ 智谱AI 配置已保存")
            else:
                st.error("❌ 保存失败")

    elif provider == "ollama":
        st.markdown("#### Ollama 本地模型配置")
        st.caption("Ollama官网: https://ollama.ai/")

        ollama_base_url = st.text_input(
            "服务地址",
            value=settings.get("llm.ollama.base_url", "http://localhost:11434"),
            key="ollama_base_url"
        )
        ollama_model = st.text_input(
            "模型名称",
            value=settings.get("llm.ollama.model", "qwen2:7b"),
            key="ollama_model"
        )
        ollama_temperature = st.slider(
            "Temperature",
            min_value=0.0, max_value=1.0,
            value=float(settings.get("llm.ollama.temperature", 0.7)),
            step=0.1,
            key="ollama_temperature"
        )

        if st.button("保存Ollama配置", key="save_ollama"):
            settings.set("llm.provider", "ollama")
            settings.set("llm.ollama.base_url", ollama_base_url)
            settings.set("llm.ollama.model", ollama_model)
            settings.set("llm.ollama.temperature", ollama_temperature)
            if settings.save():
                st.success("✅ Ollama 配置已保存")
            else:
                st.error("❌ 保存失败")


def render_repo_settings(settings):
    """渲染代码仓库配置"""
    st.markdown("### 代码仓库配置")

    # GitHub 配置
    with st.expander("🐙 GitHub 配置", expanded=True):
        st.caption("获取Token: https://github.com/settings/tokens")
        st.caption("需要权限: repo, workflow")

        github_token = st.text_input(
            "GitHub Token",
            value=settings.get("repo.github.token", ""),
            type="password",
            key="github_token"
        )

        if st.button("保存GitHub配置", key="save_github"):
            settings.set("repo.github.token", github_token)
            if settings.save():
                st.success("✅ GitHub 配置已保存")
            else:
                st.error("❌ 保存失败")

    # Gitee 配置
    with st.expander("🔶 Gitee 配置"):
        st.caption("获取Token: https://gitee.com/profile/personal_access_tokens")

        gitee_token = st.text_input(
            "Gitee Token",
            value=settings.get("repo.gitee.token", ""),
            type="password",
            key="gitee_token"
        )

        if st.button("保存Gitee配置", key="save_gitee"):
            settings.set("repo.gitee.token", gitee_token)
            if settings.save():
                st.success("✅ Gitee 配置已保存")
            else:
                st.error("❌ 保存失败")

    # GitLab 配置
    with st.expander("🦊 GitLab 配置"):
        st.caption("获取Token: https://gitlab.com/-/user_settings/personal_access_tokens")
        st.caption("需要权限: api, read_repository, write_repository")

        gitlab_url = st.text_input(
            "GitLab URL",
            value=settings.get("repo.gitlab.url", "https://gitlab.com"),
            key="gitlab_url"
        )
        gitlab_token = st.text_input(
            "GitLab Token",
            value=settings.get("repo.gitlab.token", ""),
            type="password",
            key="gitlab_token"
        )

        if st.button("保存GitLab配置", key="save_gitlab"):
            settings.set("repo.gitlab.url", gitlab_url)
            settings.set("repo.gitlab.token", gitlab_token)
            if settings.save():
                st.success("✅ GitLab 配置已保存")
            else:
                st.error("❌ 保存失败")

    # 本地Git配置
    with st.expander("💻 本地Git配置"):
        git_user_name = st.text_input(
            "Git用户名",
            value=settings.get("repo.local.user_name", ""),
            key="git_user_name"
        )
        git_user_email = st.text_input(
            "Git邮箱",
            value=settings.get("repo.local.user_email", ""),
            key="git_user_email"
        )
        git_work_dir = st.text_input(
            "工作目录",
            value=settings.get("repo.local.work_dir", "repos"),
            key="git_work_dir"
        )

        if st.button("保存本地Git配置", key="save_local_git"):
            settings.set("repo.local.user_name", git_user_name)
            settings.set("repo.local.user_email", git_user_email)
            settings.set("repo.local.work_dir", git_work_dir)
            if settings.save():
                st.success("✅ 本地Git配置已保存")
            else:
                st.error("❌ 保存失败")


def render_translate_settings(settings):
    """渲染翻译服务配置"""
    st.markdown("### 翻译服务配置")

    # 选择提供商
    current_provider = settings.get("translate.provider", "baidu")
    providers = ["baidu", "youdao", "llm"]
    provider_names = {
        "baidu": "百度翻译",
        "youdao": "有道翻译",
        "llm": "大模型翻译"
    }

    provider = st.selectbox(
        "选择翻译服务",
        options=providers,
        index=providers.index(current_provider) if current_provider in providers else 0,
        format_func=lambda x: provider_names.get(x, x),
        key="translate_provider_select"
    )

    st.markdown("---")

    if provider == "baidu":
        st.markdown("#### 百度翻译配置")
        st.caption("申请地址: https://fanyi-api.baidu.com/")

        baidu_app_id = st.text_input(
            "APP ID",
            value=settings.get("translate.baidu.app_id", ""),
            key="baidu_app_id"
        )
        baidu_secret_key = st.text_input(
            "密钥",
            value=settings.get("translate.baidu.secret_key", ""),
            type="password",
            key="baidu_secret_key"
        )

        if st.button("保存百度翻译配置", key="save_baidu_translate"):
            settings.set("translate.provider", "baidu")
            settings.set("translate.baidu.app_id", baidu_app_id)
            settings.set("translate.baidu.secret_key", baidu_secret_key)
            if settings.save():
                st.success("✅ 百度翻译配置已保存")
            else:
                st.error("❌ 保存失败")

    elif provider == "youdao":
        st.markdown("#### 有道翻译配置")
        st.caption("申请地址: https://ai.youdao.com/")

        youdao_app_key = st.text_input(
            "APP Key",
            value=settings.get("translate.youdao.app_key", ""),
            key="youdao_app_key"
        )
        youdao_app_secret = st.text_input(
            "APP Secret",
            value=settings.get("translate.youdao.app_secret", ""),
            type="password",
            key="youdao_app_secret"
        )

        if st.button("保存有道翻译配置", key="save_youdao_translate"):
            settings.set("translate.provider", "youdao")
            settings.set("translate.youdao.app_key", youdao_app_key)
            settings.set("translate.youdao.app_secret", youdao_app_secret)
            if settings.save():
                st.success("✅ 有道翻译配置已保存")
            else:
                st.error("❌ 保存失败")

    elif provider == "llm":
        st.markdown("#### 大模型翻译配置")
        st.info("使用已配置的大模型进行翻译，请确保大模型配置正确。")

        if st.button("启用大模型翻译", key="save_llm_translate"):
            settings.set("translate.provider", "llm")
            settings.set("translate.llm.enabled", True)
            if settings.save():
                st.success("✅ 已启用大模型翻译")
            else:
                st.error("❌ 保存失败")


def render_paper_search_settings(settings):
    """渲染文献搜索配置"""
    st.markdown("### 文献搜索配置")

    # 选择提供商
    current_provider = settings.get("paper_search.provider", "semantic_scholar")
    providers = ["semantic_scholar", "arxiv", "crossref"]
    provider_names = {
        "semantic_scholar": "Semantic Scholar",
        "arxiv": "arXiv",
        "crossref": "CrossRef"
    }

    provider = st.selectbox(
        "选择文献搜索服务",
        options=providers,
        index=providers.index(current_provider) if current_provider in providers else 0,
        format_func=lambda x: provider_names.get(x, x),
        key="paper_search_provider_select"
    )

    st.markdown("---")

    if provider == "semantic_scholar":
        st.markdown("#### Semantic Scholar 配置")
        st.caption("API文档: https://api.semanticscholar.org/")
        st.info("Semantic Scholar 免费使用，API Key 为可选项")

        ss_api_key = st.text_input(
            "API Key (可选)",
            value=settings.get("paper_search.semantic_scholar.api_key", ""),
            type="password",
            key="ss_api_key"
        )

        if st.button("保存Semantic Scholar配置", key="save_ss"):
            settings.set("paper_search.provider", "semantic_scholar")
            settings.set("paper_search.semantic_scholar.api_key", ss_api_key)
            if settings.save():
                st.success("✅ Semantic Scholar 配置已保存")
            else:
                st.error("❌ 保存失败")

    elif provider == "arxiv":
        st.markdown("#### arXiv 配置")
        st.info("arXiv 完全免费，无需API Key")

        if st.button("选择arXiv作为文献搜索服务", key="save_arxiv"):
            settings.set("paper_search.provider", "arxiv")
            if settings.save():
                st.success("✅ 已选择 arXiv 作为文献搜索服务")
            else:
                st.error("❌ 保存失败")

    elif provider == "crossref":
        st.markdown("#### CrossRef 配置")
        st.caption("提供邮箱可获得更好的服务质量")

        crossref_email = st.text_input(
            "联系邮箱 (可选)",
            value=settings.get("paper_search.crossref.email", ""),
            key="crossref_email"
        )

        if st.button("保存CrossRef配置", key="save_crossref"):
            settings.set("paper_search.provider", "crossref")
            settings.set("paper_search.crossref.email", crossref_email)
            if settings.save():
                st.success("✅ CrossRef 配置已保存")
            else:
                st.error("❌ 保存失败")


def render_system_settings(settings):
    """渲染系统设置"""
    st.markdown("### 系统设置")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 代码执行配置")
        code_timeout = st.number_input(
            "执行超时时间 (秒)",
            min_value=5, max_value=300,
            value=int(settings.get("code_execution.timeout", 30)),
            key="code_timeout"
        )
        code_max_output = st.number_input(
            "最大输出长度",
            min_value=1000, max_value=100000,
            value=int(settings.get("code_execution.max_output_length", 10000)),
            key="code_max_output"
        )

    with col2:
        st.markdown("#### 文件处理配置")
        max_file_size = st.number_input(
            "最大文件大小 (MB)",
            min_value=1, max_value=500,
            value=int(settings.get("file_processing.max_file_size_mb", 50)),
            key="max_file_size"
        )
        max_history = st.number_input(
            "历史记录显示数量",
            min_value=5, max_value=100,
            value=int(settings.get("ui.max_history_display", 20)),
            key="max_history"
        )

    st.markdown("---")

    st.markdown("#### 日志配置")
    log_level = st.selectbox(
        "日志级别",
        options=["DEBUG", "INFO", "WARNING", "ERROR"],
        index=["DEBUG", "INFO", "WARNING", "ERROR"].index(
            settings.get("system.log_level", "INFO")
        ) if settings.get("system.log_level", "INFO") in ["DEBUG", "INFO", "WARNING", "ERROR"] else 1,
        key="log_level"
    )

    st.markdown("---")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("💾 保存系统配置", key="save_system", use_container_width=True):
            settings.set("code_execution.timeout", code_timeout)
            settings.set("code_execution.max_output_length", code_max_output)
            settings.set("file_processing.max_file_size_mb", max_file_size)
            settings.set("ui.max_history_display", max_history)
            settings.set("system.log_level", log_level)
            if settings.save():
                st.success("✅ 系统配置已保存")
            else:
                st.error("❌ 保存失败")

    with col2:
        if st.button("🔄 重新加载配置", key="reload_config", use_container_width=True):
            if settings.reload():
                st.success("✅ 配置已重新加载")
            else:
                st.error("❌ 重新加载失败")

    with col3:
        if st.button("⚠️ 重置为默认", key="reset_config", use_container_width=True):
            if settings.reset_to_default():
                settings.save()
                st.success("✅ 配置已重置为默认值")
                st.rerun()
            else:
                st.error("❌ 重置失败")

    # 显示配置状态
    st.markdown("---")
    st.markdown("#### 配置状态摘要")

    status = settings.get_config_status()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("**大模型服务**")
        if status["llm"]["configured"]:
            st.success(f"✅ {status['llm']['provider']} 已配置")
        else:
            st.warning(f"⚠️ {status['llm']['provider']} 未完全配置")
            for issue in status["llm"]["issues"]:
                st.caption(f"  - {issue}")

    with col2:
        st.markdown("**代码仓库**")
        for repo, info in status["repo"].items():
            if info["configured"]:
                st.success(f"✅ {repo.capitalize()} 已配置")
            else:
                st.caption(f"⬜ {repo.capitalize()} 未配置")

    with col3:
        st.markdown("**其他服务**")
        st.info(f"📝 翻译: {status['translate']['provider']}")
        st.info(f"📚 文献: {status['paper_search']['provider']}")


# ============================================================
# 主函数
# ============================================================

def main():
    """主函数"""
    # 页面配置
    setup_page()

    # 初始化会话状态
    init_session_state()

    # 根据状态显示不同页面
    if st.session_state.show_settings:
        # 显示设置页面
        render_settings_page()
    else:
        # 渲染侧边栏
        render_sidebar()

        # 渲染主界面
        render_header()

        # 创建两列布局
        col1, col2 = st.columns([2, 1])

        with col1:
            # 任务输入
            render_task_input()

            st.markdown("---")

            # 执行进度
            render_execution_progress()

            st.markdown("---")

            # 结果展示
            render_result_area()

        with col2:
            # 示例任务
            render_examples()

            st.markdown("---")

            # 历史任务
            render_history()


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":
    main()
