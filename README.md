# AI Agent 数字人

基于 Ollama 本地大语言模型和 Edge-TTS 语音合成的数字人对话系统，支持多语言语音交互和工具调用。

## 功能特性

- **本地大模型对话**：集成 Ollama，支持 Qwen3、DeepSeek-R1 等本地模型
- **语音合成播报**：使用 Microsoft Edge-TTS 进行多语言语音输出
- **语音识别输入**：支持浏览器 Web Speech API 语音输入
- **智能工具调用**：
  - 获取当前时间
  - 查询天气（支持国内主要城市）
  - 查询 A 股股票价格（新浪财经API）
  - 发送电子邮件（SMTP）
  - 发送钉钉消息（Webhook）
  - **课程知识库问答（RAG）**：基于《智能应用系统设计》课程介绍文档的智能问答
- **多语言支持**：支持普通话、粤语、台湾国语、英语、日语、韩语等14种语言
- **RAG 高级特性**：
  - 混合检索（向量检索 + BM25 关键词检索）
  - Cross-Encoder 重排序
  - Markdown 语义切分（按标题层级）

## 技术栈

- **后端**：Python Flask
- **前端**：原生 HTML/CSS/JavaScript
- **AI 模型**：Ollama (Qwen3/DeepSeek-R1)
- **AI 框架**：LangChain
- **向量数据库**：Chroma
- **嵌入模型**：Qwen3-Embedding (Ollama)
- **重排序模型**：BAAI/bge-reranker-base
- **语音合成**：Microsoft Edge-TTS
- **股票数据**：新浪财经

## 环境要求

- Python 3.8+
- Ollama 服务（本地运行）
- 支持 Web Speech API 的现代浏览器

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件，配置以下内容：

```bash
# 邮件服务配置（如需发送邮件功能）
SMTP_SERVER=smtp.qq.com
SMTP_PORT=587
SMTP_USERNAME=your_email@qq.com
SMTP_PASSWORD=your_authorization_code
FROM_EMAIL=your_email@qq.com
FROM_NAME=AI Agent

# Ollama 服务地址
OLLAMA_URL=http://127.0.0.1:11434/api/chat

# Edge-TTS 语音参数
EDGE_TTS_RATE=+0%
EDGE_TTS_VOLUME=+0%
EDGE_TTS_PITCH=+0Hz

# 服务器配置
HOST=127.0.0.1
PORT=3000
```

### 3. 启动 Ollama

确保 Ollama 服务正在运行：

```bash
# 启动 Ollama 服务
ollama serve

# 下载模型（根据需要选择）
ollama pull qwen3:0.6b
ollama pull qwen3:8b
ollama pull deepseek-r1:7b
# RAG 嵌入模型（必需）
ollama pull qwen3-embedding:0.6b
```

### 4. 启动应用

```bash
python app.py
```

### 5. 配置 RAG 知识库（如需课程问答功能）

将课程介绍文档复制到项目根目录（与 ai-agent 同级）：

```
├── 你的项目目录/
│   ├── 《智能应用系统设计》课程介绍.md   # 知识库文档
│   └── ai-agent/
│       ├── app.py
│       └── ...
```

系统会自动加载该文档并构建向量数据库。

### 6. 访问界面

打开浏览器访问：`http://127.0.0.1:3000`

## 使用说明

### 对话交互

1. 在文本框中输入想说的话
2. 点击"发送"按钮或按 Enter 键提交
3. 数字人会自动回答并进行语音播报

### 工具调用示例

- **查询时间**："现在几点了？"
- **查询天气**："北京天气怎么样？"
- **查询股票**："000001 股票现在多少钱？"
- **发送邮件**："帮我发一封邮件，收件人 xxx@qq.com，主题是测试，内容是你好"
- **发送钉钉**："帮我发一条钉钉消息，内容是大家好"
- **课程问答**："《智能应用系统设计》课程第8讲的内容是哪些？"

### 设置选项

- **模型选择**：支持切换 qwen3:0.6b、qwen3:8b、deepseek-r1:7b
- **语言选择**：支持14种语言的对话和语音输出
- **语音开关**：可随时开启/关闭语音播报
- **语音输入**：点击"语音输入"按钮进行语音输入

## 项目结构

```
ai-agent/
├── app.py              # Flask 后端主程序
├── tools.py            # 工具函数（天气、股票、邮件、钉钉）
├── requirements.txt    # Python 依赖
├── .env.example        # 环境变量配置示例
├── .gitignore          # Git 忽略文件
├── public/
│   ├── index.html      # 前端页面
│   ├── app.js          # 前端逻辑
│   └── styles.css      # 样式文件
└── resources/
    └── avatar.jpg      # 数字人头像
```

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/chat` | POST | 对话接口 |
| `/api/tts` | POST | 语音合成接口 |
| `/api/tts-status` | GET | TTS 状态查询 |

## 注意事项

1. 首次使用需确保 Ollama 服务正常运行
2. 邮件发送功能需要配置 SMTP 授权码
3. 股票查询依赖新浪财经API，需确保网络通畅
4. 语音输入需要浏览器支持 Web Speech API
5. RAG 课程问答功能需要：
   - 安装 `rank_bm25` 依赖：`pip install rank_bm25`
   - 下载嵌入模型：`ollama pull qwen3-embedding:0.6b`
   - 确保知识库文档存在且为 UTF-8 编码
6. 首次使用课程问答时，系统会自动构建向量数据库（需等待几秒）
