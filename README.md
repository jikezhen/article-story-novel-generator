# 文章·故事·小说生成工具

AI 内容生产工具：关键词调研 → 挖词入队 → 共鸣式内容生成 → SEO 包装 → 发布。

完整设计文档见 [docs/实施功能设计.md](docs/实施功能设计.md)。  
**使用说明书**（安装、CLI、API、跨项目调用）：[docs/使用说明书.md](docs/使用说明书.md)  
**GitHub**：<https://github.com/jikezhen/article-story-novel-generator>

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 配置 API Key
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY

# 调研（自动判定：完整长篇100章 / 短篇 / 文章等）
python cli.py research --keyword "苟在武道世界成圣" --no-llm

# 按调研计划生成完整作品（默认 full_work）
python cli.py generate --profile-id <id> --offline

# 仅生成第5章
python cli.py generate --profile-id <id> --chapter 5 --offline

# 挖词入队
python cli.py mine --seed "四爱小说"

# 全自动流水线（需 API Key）
python cli.py pipeline --seed "四爱小说" --count 5

# 启动 API 服务
python main.py
```

## CLI 命令

| 命令 | 说明 |
|------|------|
| `research` | 关键词 → 内容画像 |
| `mine` | 多通道挖词 + 入队 |
| `expand` | 长尾词扩展 |
| `generate` | 按调研计划生成**完整作品**（默认）或单章 `--chapter N` |
| `pipeline` | 全自动流水线 |
| `publish` | 发布到 data/output |
| `queue` | 查看任务队列 |
| `dashboard` | 运营总览 |

## 项目结构

```
content_tool/     # 主包（research / keywords / generator / seo / publisher）
data/templates/   # 题材模板 YAML
data/output/      # 发布产出 HTML/JSON
docs/             # 设计文档
cli.py            # 命令行
main.py           # FastAPI 服务
```

## API

服务默认 `http://localhost:8000`，主要端点：

- `POST /api/research/run` — 调研
- `POST /api/keywords/mine` — 挖词
- `POST /api/generate` — 生成
- `POST /api/pipeline/run` — 全自动流水线
- `GET /api/analytics/dashboard` — 总览

## 与 Portfolio 集成

设置 `.env` 中 `BAIDU_KEYWORD_TOOL_PATH` 可对接 `百度关键词查询工具/` 目录。

产出 JSON 格式兼容 shulaile.com D1 导入。
