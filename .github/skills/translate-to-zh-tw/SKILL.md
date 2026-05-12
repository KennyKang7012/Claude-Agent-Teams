---
name: translate-to-zh-tw
description: 'Translate content from Simplified Chinese, English, or Japanese to Traditional Chinese (Taiwan). Use when you need to translate files, folder contents, or text snippets to zh-tw locale. Supports markdown, code, documentation, and plain text.'
argument-hint: 'Specify the file/folder path or paste the text you want to translate, and indicate the source language (Simplified Chinese/English/Japanese)'
user-invocable: true
---

# 翻譯為台灣繁體中文技能

將簡體中文、英文或日文內容翻譯成台灣繁體中文。

## 何時使用

- **翻譯單個文件** — 將 Markdown、代碼、文檔翻譯成台灣繁體中文
- **翻譯資料夾** — 批量翻譯資料夾內的所有文件，保留原始文件
- **翻譯用戶內容** — 將用戶貼上的訊息或文本翻譯成台灣繁體中文
- **語言支持** — 支持簡體中文、英文、日文三種語言作為源語言

## 工作流程

### 1. 指定翻譯源

告訴我你想翻譯的內容：
- **文件翻譯**：提供文件路徑（例如 `src/README.md`）
- **資料夾翻譯**：提供資料夾路徑（例如 `docs/`），包含你想翻譯的文件類型篩選
- **文本翻譯**：直接貼上文本內容或代碼片段

### 2. 指定源語言

明確告訴我源文件的語言：
- `簡體中文` (Simplified Chinese)
- `英文` (English)
- `日文` (Japanese)

### 3. 翻譯輸出

我將為你創建新文件或直接返回翻譯結果：
- **文件翻譯**：創建新的繁體中文版本文件（例如 `README.zh-tw.md`），保留原始文件
- **資料夾翻譯**：為資料夾中的每個文件創建翻譯版本
- **文本翻譯**：直接在聊天中返回翻譯後的文本

## 翻譯原則

遵循以下原則確保翻譯品質：

- **準確性** — 保持原文意思和技術術語的準確性
- **在地化** — 使用台灣繁體中文習慣用語和表達方式
- **格式保留** — 保持原文的代碼、標記、鏈接等格式
- **上下文理解** — 根據內容上下文選擇最合適的翻譯

## 支持的文件類型

- **文本格式**：`.md`、`.txt`、`.json`、`.yaml`、`.yml`
- **代碼文件**：`.js`、`.ts`、`.py`、`.java`、`.c`、`.cpp`、`.go`、`.rs` 等
- **文檔**：`.html`、`.xml`、`.csv`
- **配置文件**：任何文本格式的配置文件

詳細的翻譯指南見 [翻譯風格指南](./references/translation-guide.md)。

## 示例用法

**示例 1：翻譯單個文件**
```
翻譯這個文件為台灣繁體中文：
文件: docs/api.md
源語言: 英文
```

**示例 2：翻譯整個資料夾**
```
將 src/ 資料夾內的所有 .md 文件翻譯為台灣繁體中文
源語言: 英文
```

**示例 3：翻譯文本**
```
請翻譯以下文本為台灣繁體中文（源語言：英文）：

The user interface provides a clean and intuitive design.
```

## 相關資源

- [翻譯風格指南](./references/translation-guide.md) — 確保一致的翻譯風格和術語
- [常見術語對照表](./references/terminology.md) — 技術術語和日常用語的標準翻譯
