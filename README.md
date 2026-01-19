# 智能任务处理 Agent 平台 V4.0

## 项目简介

智能任务处理 Agent 平台是一个功能完整的智能 Agent 系统，专为学生科研和学习场景设计。V4.0 版本新增了**代码仓库开发能力**，支持连接 GitHub/Gitee/GitLab 仓库，实现全流程自动化开发。

### 核心特点

- **自然语言交互**：支持用户使用自然语言描述任务
- **智能任务规划**：自动将复杂任务拆分为可执行的子步骤
- **工具调用引擎**：内置6个高频工具，支持灵活扩展
- **可视化界面**：基于 Streamlit 的友好 Web 界面
- **🆕 代码仓库开发**：连接GitHub/Gitee/GitLab，实现代码分析、优化、修改和PR/MR自动创建

## V4.0 新增功能

### 代码仓库开发工具

- **🔗 多平台支持**：GitHub、Gitee、GitLab 三大平台无缝连接
- **📊 代码分析**：支持 Python、JavaScript 等多语言代码结构分析
- **🔍 代码审查**：自动发现代码问题，生成审查报告
- **✨ 代码优化**：基于大模型的智能代码优化建议
- **📝 代码修改**：根据需求描述自动生成代码修改
- **🚀 全流程开发**：分析→修改→提交→推送→创建PR 一键完成

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Web 交互界面 (Streamlit)                   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ 任务输入  │ │ 进度展示  │ │ 结果展示  │ │ 历史记录  │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   Agent 核心引擎                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  任务解析器   │→│  工具匹配器   │→│  执行规划器   │       │
│  │ TaskParser   │  │KeywordMatcher│  │  TaskAgent   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      工具池模块                              │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐          │
│  │FileTool │ │DataTool │ │CodeTool │ │PaperTool│          │
│  │文件处理  │ │数据分析  │ │代码运行  │ │文献查询  │          │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘          │
│  ┌───────────────┐ ┌────────────────────┐                 │
│  │ ScheduleTool  │ │RepoDeveloperTool   │ (V4.0新增)       │
│  │   日程管理     │ │   仓库开发工具      │                  │
│  └───────────────┘ └────────────────────┘                 │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    服务层 (V4.0新增)                          │
│  ┌───────────┐ ┌──────────────┐ ┌──────────────────┐       │
│  │RepoService│ │CodeAnalyzer  │ │   LLM Service    │       │
│  │ 仓库服务   │ │  代码分析     │ │   大模型服务      │       │
│  └───────────┘ └──────────────┘ └──────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

## 项目结构

```
智能Agent平台/
├── agent_core.py          # Agent 核心引擎模块
├── tool_pool.py           # 工具池模块（6个工具）
├── task_manager.py        # 任务管理模块
├── app.py                 # Web 交互界面
├── settings.yaml          # 统一配置文件
├── settings_manager.py    # 配置管理器
├── llm_client.py          # 大模型客户端
├── repo_service.py        # Git仓库服务（V4.0新增）
├── code_analyzer.py       # 代码分析服务（V4.0新增）
├── repo_developer.py      # 仓库开发工具（V4.0新增）
├── requirements.txt       # 依赖清单
├── README.md              # 项目说明文档
├── data/                  # 数据存储目录
├── exports/               # 导出文件目录
├── uploads/               # 上传文件目录
└── repos/                 # 克隆仓库目录（V4.0新增）
```

## 快速开始

### 环境要求

- Python 3.9 或更高版本
- pip 包管理器
- Git（用于仓库开发功能）

### 安装步骤

1. **克隆项目**
```bash
git clone <repository_url>
cd Agent-V1.0
```

2. **创建虚拟环境（推荐）**
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **配置API密钥**

编辑 `settings.yaml` 文件，配置所需的API密钥：
```yaml
# 大模型配置（用于代码分析和优化）
llm:
  provider: "qwen"
  qwen:
    api_key: "your-api-key-here"

# 仓库配置（V4.0新增）
repo:
  github:
    token: "your-github-token"
  gitee:
    token: "your-gitee-token"
  gitlab:
    url: "https://gitlab.com"
    token: "your-gitlab-token"
```

5. **运行程序**
```bash
streamlit run app.py
```

6. **访问界面**

程序启动后，在浏览器中打开 `http://localhost:8501`

## 功能模块说明

### 1. 内置工具

| 工具名称 | 类名 | 功能描述 | 服务状态 |
|---------|------|---------|---------|
| 文件处理 | FileTool | PDF文本/表格提取、PDF转Word | 本地处理 |
| 数据分析 | DataTool | 数据读取、统计计算、图表生成 | 本地处理 |
| 代码运行 | CodeTool | 安全沙箱运行Python代码 | 本地处理 |
| 文献查询 | PaperTool | 学术文献搜索 | 本地/API |
| 日程管理 | ScheduleTool | 日程增删查改 | 本地SQLite |
| **仓库开发** | **RepoDeveloperTool** | **代码仓库全流程开发** | **V4.0新增** |

### 2. 仓库开发工具详解

#### 支持的操作

| 操作 | 说明 | 参数 |
|-----|------|-----|
| `connect` | 连接仓库平台 | provider, token |
| `list_repos` | 列出用户仓库 | provider, page |
| `get_repo_info` | 获取仓库信息 | url |
| `list_branches` | 列出分支 | url |
| `clone` | 克隆仓库 | url, branch |
| `analyze` | 分析代码 | path, file_path |
| `review` | 代码审查 | file_path, content |
| `optimize` | 优化代码 | file_path, type |
| `modify` | 修改代码 | file_path, requirement |
| `commit` | 提交更改 | repo_path, message |
| `push` | 推送更改 | repo_path, branch |
| `create_pr` | 创建PR/MR | url, title, source_branch |
| `full_dev_flow` | 完整开发流程 | repo_url, requirement |

#### 使用示例

```python
from repo_developer import get_repo_developer_tool

tool = get_repo_developer_tool()

# 获取仓库信息
result = tool.execute({
    "action": "get_repo_info",
    "url": "https://github.com/user/repo.git"
})

# 列出分支
result = tool.execute({
    "action": "list_branches",
    "url": "https://github.com/user/repo.git"
})

# 完整开发流程
result = tool.execute({
    "action": "full_dev_flow",
    "repo_url": "https://github.com/user/repo.git",
    "requirement": "添加用户认证功能",
    "target_branch": "main"
})
```

## 测试示例

### 示例1：分析GitHub仓库代码

**输入**：
```
分析 https://github.com/user/project 的代码结构
```

**预期输出**：
```
代码分析完成：
- 总文件数：15
- 总代码行数：2500
- 使用语言：Python, JavaScript
- 发现问题：3个高优先级，5个中优先级
```

### 示例2：优化代码并创建PR

**输入**：
```
优化 app.py 的性能并创建PR
```

**预期输出**：
```
完整开发流程执行完成：
✓ 克隆仓库
✓ 创建分支 dev/20240115_120000
✓ 分析代码
✓ 优化 app.py
✓ 提交更改
✓ 推送到远程
✓ 创建PR: https://github.com/user/repo/pull/5
```

## 配置说明

### 获取API密钥

#### GitHub Token
1. 访问 https://github.com/settings/tokens
2. 点击 "Generate new token (classic)"
3. 选择权限：`repo`, `workflow`
4. 生成并复制Token

#### Gitee Token
1. 访问 https://gitee.com/profile/personal_access_tokens
2. 点击"生成新令牌"
3. 选择所需权限
4. 生成并复制Token

#### GitLab Token
1. 访问 https://gitlab.com/-/user_settings/personal_access_tokens
2. 创建新的访问令牌
3. 选择权限：`api`, `read_repository`, `write_repository`
4. 创建并复制Token

## 技术栈

- **核心语言**：Python 3.9+
- **Web框架**：Streamlit
- **数据库**：SQLite
- **数据处理**：Pandas, NumPy
- **可视化**：Matplotlib
- **文件处理**：PyPDF2, pdfplumber, python-docx
- **HTTP客户端**：requests
- **配置管理**：PyYAML
- **代码分析**：ast (Python内置)

## 许可证

本项目仅供学习和研究使用。

## 联系方式

如有问题或建议，请通过以下方式联系：
- 项目Issues
- 邮件联系：2317583998@qq.com

---

**版本**：V4.0.0
**更新时间**：2026年
