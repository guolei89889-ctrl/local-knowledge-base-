# Local Knowledge Base Skill

本地文档知识库系统 - 支持文档解析、向量化存储和智能文件分类整理。

## 功能

- **文档解析**: PDF, DOCX, PPTX, XLSX, TXT, MD (支持 OCR)
- **向量化存储**: BGE 中文嵌入 + ChromaDB
- **语义搜索**: 基于向量相似度的文档检索
- **文件分类整理**: 自动分类文档并生成 Markdown 索引

## 安装

```bash
pip install docling sentence-transformers chromadb
```

## 使用

### 文件分类整理

```bash
# 整理单个文件
python main.py organize path/to/file.pdf

# 批量整理目录
python main.py organize-dir ./documents --output ./organized

# 更新索引
python main.py update-index
```

### 知识库操作

```bash
# 导入文档
python main.py import path/to/document.pdf

# 搜索
python main.py search "关键词"

# 查看统计
python main.py stats
```

## 自动分类

文档将被自动分类到以下目录：

| 分类 | 说明 |
|------|------|
| 01-企业工商 | 营业执照、工商信息 |
| 02-合同协议 | 各类合同文档 |
| 03-法律诉讼 | 诉讼文书、判决书 |
| 04-财务税务 | 财务报表、发票 |
| 05-知识产权 | 专利、商标 |
| 06-人力资源 | 劳动合同、社保 |
| 07-图片资料 | 图片文件 |
| 08-电子表格 | Excel/CSV |
| 09-演示文稿 | PPT |
| 10-文本文档 | TXT/Markdown |
| 99-其他文档 | 未分类 |

## CLI 命令

```
/local-knowledge-base organize <文件>       # 整理单个文件
/local-knowledge-base organize-dir <目录>   # 批量整理目录
/local-knowledge-base update-index          # 更新索引
/local-knowledge-base stats                 # 查看统计
/local-knowledge-base list                  # 列出文档
```

## 文件结构

```
local-knowledge-base/
├── main.py                      # 主程序
├── src/
│   ├── core/models.py          # 数据模型
│   └── organization/           # 文件分类整理模块
│       ├── file_organizer.py   # 文件整理器
│       └── markdown_index.py   # 索引生成器
├── SKILL.md                     # 详细文档
├── claude.json                  # Skill 配置
└── README.md                    # 本文件
```
