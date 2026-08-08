# 供应链知识库 RAG（P2）· 企业向结构

## 目录约定

| 路径 | 职责 |
|---|---|
| `src/sc_knowledge_rag/api` | 接口层：路由、DTO、依赖注入 |
| `src/sc_knowledge_rag/services` | 应用服务：入库、检索、问答 |
| `src/sc_knowledge_rag/adapters` | 基础设施：Ollama/Chroma/BM25/SQLite |
| `src/sc_knowledge_rag/domain` | 领域模型 |
| `src/sc_knowledge_rag/core` | 配置、日志、异常 |
| `tests/` | 单测（不依赖 Ollama 的优先） |
| `data/raw` | 知识语料 |
| `eval/` | 金标与报告 |

技术栈与启动见 [README.md](README.md)。

## 代码风格

- `src` layout + `pyproject.toml` 可编辑安装  
- 类型标注 + Pydantic v2  
- 结构化 logging（避免业务里 `print`）  
- Ruff lint；Pytest；GitHub Actions CI  
- 异常分层：`OllamaUnavailableError` / `IndexNotReadyError` → HTTP 503  

## 与 P1

P1 调用本服务 `POST /ask_sync` 作为政策工具。本仓库只读，不写 ERP。
