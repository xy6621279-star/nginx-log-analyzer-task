# Nginx 访问日志分析工具

一个功能强大的 Python 命令行工具，用于分析 Nginx 访问日志。支持流式处理大文件、gzip 压缩日志、多种分析维度、时间范围过滤、彩色表格输出和 JSON 格式输出。

## 功能特性

- ✅ 支持单个日志文件或整个目录（自动识别 `.log` 和 `.log.gz` 文件）
- ✅ 流式处理，大文件不占内存
- ✅ 解析 Nginx combined 日志格式
- ✅ **时间范围过滤**：支持 `--since` 和 `--until` 参数
- ✅ **summary 子命令**：一键查看整体概况（总请求数、独立 IP、时间范围、状态码分布、错误率等）
- ✅ 多种分析维度：
  - 按状态码统计请求数
  - TOP N 的访问 IP
  - TOP N 的 URL（支持 `--strip-query` 去掉 query string）
  - 按小时统计的请求量分布
  - 4xx 和 5xx 错误请求（支持聚合统计和全量明细）
- ✅ 彩色表格输出（终端友好）
- ✅ JSON 格式输出（便于后续处理）
- ✅ 支持输出到文件
- ✅ 错误行跳过并记录到 stderr，不中断程序
- ✅ 完整的 pytest 测试覆盖

## 安装

### 环境要求

- Python 3.6+

### 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本命令结构

```bash
python ngxlog.py <子命令> [选项] <日志源>
```

### 子命令列表

| 子命令 | 描述 |
|--------|------|
| `summary` | **查看日志整体概况**（推荐首选） |
| `status` | 按状态码统计请求数 |
| `top-ip` | 统计访问量最高的 TOP N IP |
| `top-url` | 统计访问量最高的 TOP N URL |
| `hourly` | 按小时统计请求量分布 |
| `errors` | 查看 4xx 和 5xx 错误请求 |

### 公共选项（所有子命令适用）

| 选项 | 简写 | 描述 |
|------|------|------|
| `--json` | `-j` | 输出 JSON 格式 |
| `--output` | `-o` | 输出到指定文件 |
| `--pretty/--no-pretty` | - | JSON 输出是否格式化（默认开启） |
| `--since` | - | 只统计指定时间之后的日志，格式：`2026-04-25` 或 `2026-04-25 10:00` |
| `--until` | - | 只统计指定时间之前的日志，格式：`2026-04-25` 或 `2026-04-25 10:00` |

### TOP N 选项（top-ip 和 top-url 专用）

| 选项 | 简写 | 描述 |
|------|------|------|
| `--top` | `-n` | 显示前 N 个结果（默认 10） |

### top-url 专用选项

| 选项 | 简写 | 描述 |
|------|------|------|
| `--strip-query` | `-s` | 去掉 URL 的 query string（`?` 后面的部分），按接口维度统计。例如 `/api/users?id=1` 和 `/api/users?id=2` 会被统计为同一个 URL `/api/users` |

### errors 专用选项

| 选项 | 简写 | 描述 |
|------|------|------|
| `--top` | `-n` | 显示前 N 个最频繁的错误（默认 20） |
| `--all` | `-a` | 输出全量错误明细（默认只显示聚合统计） |

## 使用示例

### 1. 查看整体概况（推荐）

```bash
# 查看日志整体概况（总请求数、独立 IP、时间范围、状态码分布、错误率等）
python ngxlog.py summary /var/log/nginx/access.log

# 分析整个目录
python ngxlog.py summary /var/log/nginx/

# JSON 格式输出
python ngxlog.py summary /var/log/nginx/access.log --json

# 输出到文件
python ngxlog.py summary /var/log/nginx/access.log -o summary.txt
```

### 2. 状态码统计

```bash
# 分析单个日志文件
python ngxlog.py status /var/log/nginx/access.log

# 分析整个目录（包括 .log.gz 压缩文件）
python ngxlog.py status /var/log/nginx/

# 输出 JSON 格式
python ngxlog.py status /var/log/nginx/access.log --json

# 输出到文件
python ngxlog.py status /var/log/nginx/access.log -o status_report.txt

# JSON 输出到文件
python ngxlog.py status /var/log/nginx/access.log --json -o status_report.json
```

### 3. TOP 访问 IP

```bash
# 显示默认 TOP 10 IP
python ngxlog.py top-ip /var/log/nginx/access.log

# 显示 TOP 20 IP
python ngxlog.py top-ip /var/log/nginx/access.log -n 20

# JSON 格式输出
python ngxlog.py top-ip /var/log/nginx/access.log --json -n 5
```

### 4. TOP 访问 URL

```bash
# 显示默认 TOP 10 URL
python ngxlog.py top-url /var/log/nginx/access.log

# 显示 TOP 15 URL
python ngxlog.py top-url /var/log/nginx/access.log -n 15

# 去掉 query string，按接口维度统计
# /api/users?id=1 和 /api/users?id=2 会被统计为同一个 URL
python ngxlog.py top-url /var/log/nginx/access.log --strip-query

# 简写方式
python ngxlog.py top-url /var/log/nginx/access.log -s

# 结合使用：TOP 20 URL，去掉 query string
python ngxlog.py top-url /var/log/nginx/access.log -n 20 -s

# 输出到文件
python ngxlog.py top-url /var/log/nginx/access.log -o top_urls.txt
```

### 5. 按小时统计请求量

```bash
# 显示按小时的请求量分布
python ngxlog.py hourly /var/log/nginx/

# JSON 格式
python ngxlog.py hourly /var/log/nginx/access.log --json
```

### 6. 查看错误请求

```bash
# 查看 TOP 20 最频繁的错误聚合（按 URL+状态码）
python ngxlog.py errors /var/log/nginx/access.log

# 查看 TOP 10 错误
python ngxlog.py errors /var/log/nginx/access.log -n 10

# 查看全量错误明细
python ngxlog.py errors /var/log/nginx/access.log --all

# 简写方式
python ngxlog.py errors /var/log/nginx/access.log -a

# 输出到文件
python ngxlog.py errors /var/log/nginx/access.log -o errors_detail.txt

# JSON 格式
python ngxlog.py errors /var/log/nginx/access.log --json -o errors.json
```

### 7. 时间范围过滤（所有子命令适用）

```bash
# 只统计 2026-04-25 之后的日志
python ngxlog.py summary /var/log/nginx/access.log --since 2026-04-25

# 只统计 2026-04-25 10:00 之后的日志
python ngxlog.py status /var/log/nginx/access.log --since "2026-04-25 10:00"

# 只统计 2026-04-26 之前的日志
python ngxlog.py top-ip /var/log/nginx/access.log --until 2026-04-26

# 统计指定时间范围内的日志
python ngxlog.py summary /var/log/nginx/access.log --since "2026-04-25 08:00" --until "2026-04-25 18:00"

# 结合多个选项
python ngxlog.py top-url /var/log/nginx/access.log \
    --since 2026-04-25 \
    --until 2026-04-26 \
    -n 20 \
    -s \
    --json \
    -o result.json
```

## 支持的日志格式

本工具支持 Nginx 的 **combined** 日志格式，这是 Nginx 的默认格式之一。

### 日志格式定义

Nginx 配置中的 combined 格式定义如下：

```nginx
log_format combined '$remote_addr - $remote_user [$time_local] '
                    '"$request" $status $body_bytes_sent '
                    '"$http_referer" "$http_user_agent"';
```

### 解析的字段

| 字段 | 描述 | 示例 |
|------|------|------|
| `ip` | 客户端 IP 地址 | `192.168.1.100` |
| `user` | 远程用户 | `-` 或 `admin` |
| `time` | 请求时间（datetime） | `2024-01-15 10:30:25 +0800` |
| `hour` | 小时级时间戳 | `2024-01-15 10:00:00 +0800` |
| `method` | HTTP 请求方法 | `GET`, `POST`, `PUT` 等 |
| `url` | 请求 URL | `/api/v1/users` |
| `protocol` | HTTP 协议 | `HTTP/1.1`, `HTTP/2.0` |
| `status` | HTTP 状态码 | `200`, `404`, `500` 等 |
| `size` | 响应体大小（字节） | `1024`, `0` 等 |
| `referer` | 来源页面 | `http://example.com/` |
| `ua` | 用户代理字符串 | `Mozilla/5.0 ...` |

## 项目结构

```
nginx_task/
├── ngxlog.py          # 主命令行入口
├── ngxlog_parser.py   # 日志解析器
├── analyzers.py       # 分析功能模块
├── formatters.py      # 输出格式化模块
├── requirements.txt   # 依赖文件
├── README.md          # 本文档
└── tests/             # 测试目录
    ├── __init__.py
    ├── test_parser.py    # 解析器测试
    └── test_analyzers.py # 分析器测试
```

## 运行测试

项目使用 pytest 进行测试。

```bash
# 运行所有测试
pytest

# 运行指定测试文件
pytest tests/test_parser.py
pytest tests/test_analyzers.py

# 显示详细输出
pytest -v

# 显示覆盖率（需要安装 pytest-cov）
pytest --cov=.
```

## 测试覆盖范围

### 解析器测试

- ✅ 解析有效的 combined 格式日志
- ✅ 解析包含特殊字符的 UA（空格、括号、版本号等）
- ✅ 解析包含 query string 的 referer
- ✅ 处理空行和格式不正确的行
- ✅ 解析 POST 请求和带 query string 的 URL
- ✅ 处理 body_bytes_sent 为 '-' 的情况
- ✅ 时间解析验证
- ✅ 用户输入时间字符串解析
- ✅ 文件操作：空文件、有效文件、混合行、gzip 压缩文件
- ✅ 时间过滤：since、until、两者结合

### 分析器测试

- ✅ 状态码分析
- ✅ TOP IP 分析
- ✅ TOP URL 分析（含 strip_query 功能）
- ✅ 按小时分布分析
- ✅ 错误分析（含聚合和全量明细）
- ✅ 摘要分析

## 注意事项

1. **大文件处理**：本工具采用流式处理方式，逐行读取日志，因此可以处理任意大小的日志文件，不会占用大量内存。

2. **错误处理**：解析失败的行会被跳过，并输出到 stderr。程序不会因为单行日志格式错误而中断。

3. **时间格式**：
   - 日志中的时间格式必须符合 Nginx 默认的 `%d/%b/%Y:%H:%M:%S %z` 格式，例如 `15/Jan/2024:10:30:25 +0800`。
   - `--since` 和 `--until` 参数支持的格式：`2026-04-25`、`2026-04-25 10:00`、`2026-04-25 10:00:00`。

4. **gzip 支持**：`.log.gz` 文件会被自动识别并解压处理，无需手动解压。

5. **目录处理**：当指定目录时，工具会按文件名排序后依次处理所有 `.log` 和 `.log.gz` 文件。

6. **UA 和 Referer 解析**：解析器采用按双引号配对的方式提取 User-Agent 和 Referer 字段，能够正确处理包含空格、括号、特殊字符的 UA 字符串，如 `"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"`。

7. **按小时统计的日期格式**：hourly 命令输出的时间格式为 `YYYY-MM-DD HH:00`，例如 `2024-04-25 10:00`，不同日期的同一小时会被分开统计，不会合并。

8. **--strip-query 参数**：使用 `--strip-query` 或 `-s` 选项时，URL 中 `?` 后面的 query string 会被去除。例如 `/api/users?id=1&page=2` 会被统计为 `/api/users`，便于按接口维度查看访问量。

9. **errors 命令行为**：
   - 默认只显示 TOP N 最频繁的错误聚合（按 URL+状态码）
   - 使用 `--all` 或 `-a` 选项查看全量错误明细
   - 这样可以避免错误数据量大时输出过多内容

10. **时间过滤**：
    - `--since`：包含该时间点及之后的日志
    - `--until`：包含该时间点之前的日志（不包含该时间点）
    - 同时使用两者可以指定一个时间范围

## 许可证

MIT License
