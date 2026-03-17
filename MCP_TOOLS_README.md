# MCP 工具说明

本项目为 AI 伴侣添加了两个自定义 MCP 服务器，扩展了 AI 的能力：

## 1. 文件操作服务器 (file-operations)

提供本地文件系统操作能力，所有操作都限制在工作目录 `D:\Open-LLM-VTuber` 内以确保安全。

### 可用工具：

| 工具名称 | 功能描述 |
|---------|---------|
| `file_read` | 读取文件内容（支持 .py, .txt, .json, .yaml, .md 等文本文件） |
| `file_write` | 写入内容到文件（创建新文件或覆盖已有文件） |
| `file_append` | 追加内容到文件末尾 |
| `file_delete` | 删除文件 |
| `file_exists` | 检查文件或目录是否存在 |
| `dir_create` | 创建目录（会自动创建父目录） |
| `dir_delete` | 删除空目录 |
| `dir_list` | 列出目录内容 |
| `file_search` | 按模式搜索文件（支持 * 通配符） |

### 使用示例：
- **读取文件**: "帮我看看 conf.yaml 配置文件的内容"
- **创建文件**: "帮我创建一个测试文件 test.txt"
- **搜索文件**: "找一下项目里所有的 .py 文件"

---

## 2. 网页操作服务器 (web-operations)

提供网页搜索和内容抓取能力。

### 可用工具：

| 工具名称 | 功能描述 |
|---------|---------|
| `web_search` | 使用 DuckDuckGo 搜索网页，返回标题、链接和摘要 |
| `web_fetch` | 获取并提取网页内容（标题、正文、图片） |
| `web_summarize` | 获取网页并生成简洁摘要 |

### 使用示例：
- **搜索**: "帮我搜索一下最新的 AI 新闻"
- **获取网页**: "给我看看这个网页的内容：https://github.com"
- **摘要**: "总结一下这篇文章：https://example.com/article"

---

## 配置说明

新的 MCP 服务器已在 `mcp_servers.json` 中配置：

```json
{
  "file-operations": {
    "command": "python",
    "args": ["-m", "mcp_tools.file_server"],
    "env": {
      "ALLOWED_WORKING_DIR": "D:\\Open-LLM-VTuber"
    },
    "timeout": 30
  },
  "web-operations": {
    "command": "python",
    "args": ["-m", "mcp_tools.web_server"],
    "timeout": 30
  }
}
```

在 `conf.yaml` 中启用这些服务器：

```yaml
basic_memory_agent:
  use_mcpp: True
  mcp_enabled_servers: ["time", "ddg-search", "file-operations", "web-operations"]
```

---

## 安全说明

1. **文件操作安全**：文件操作被限制在工作目录内，无法访问目录外的文件
2. **读取无需同意**：AI 可以直接读取文件内容
3. **修改需要确认**：对于写/删除/创建等修改操作，系统会提示用户确认后再执行

---

## 故障排除

如果 MCP 工具无法正常工作，请检查：

1. Python 是否在系统 PATH 中可用
2. MCP 服务器是否正确配置在 `mcp_servers.json`
3. 服务器日志中是否有错误信息