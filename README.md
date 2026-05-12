# Claude Code 多智能體協作

> 從單兵到團隊——一頁式互動教學網站，解說 Claude Code 的 Sub-agents 與 Agent Teams。

## 檔案說明

| 檔案 | 說明 |
|---|---|
| `index.html` | 原始版本（簡體中文） |
| `index.zh-tw.html` | 台灣繁體中文翻譯版 |

## 預覽

直接用瀏覽器開啟 `index.zh-tw.html` 即可。內容包含：

- **發展歷程**：單一主對話 → Sub-agents → Agent Teams 的進化過程
- **通俗理解**：用公司比喻解釋三種模式的差異
- **互動動畫**：可逐步操作的 Sub-agents 與 Agent Teams 模擬器
- **對比分析**：兩種模式的功能比較表
- **實戰場景**：Code Review、競爭性除錯、全端開發等應用範例
- **設定範例**：子智能體的 Markdown 設定檔寫法

---

## 翻譯技能包 `translate-to-zh-tw`

本專案附帶一個可重複使用的翻譯技能包，位於 `.claude/skills/translate-to-zh-tw/`。

### 腳本工具

```
.claude/skills/translate-to-zh-tw/scripts/
├── batch_translate.py   # 批量機械替換（支援 HTML/MD/JSON/JS 等格式）
├── validate_zh_tw.py    # 驗收掃描（偵測殘留簡體字、日文、英文）
└── replacements.py      # 共用替換表（200+ 條台灣繁體詞彙）
```

### 使用方式

```bash
# 翻譯單一檔案
python .claude/skills/translate-to-zh-tw/scripts/batch_translate.py index.html index.zh-tw.html

# 翻譯整個資料夾
python .claude/skills/translate-to-zh-tw/scripts/batch_translate.py docs/ docs-zh-tw/

# 驗收掃描
python .claude/skills/translate-to-zh-tw/scripts/validate_zh_tw.py index.zh-tw.html

# 進階選項
python .claude/skills/translate-to-zh-tw/scripts/validate_zh_tw.py <檔案> --fix    # 自動修復簡體字
python .claude/skills/translate-to-zh-tw/scripts/validate_zh_tw.py <檔案> --json   # 輸出 JSON 報告
python .claude/skills/translate-to-zh-tw/scripts/validate_zh_tw.py <檔案> --strict # 也檢查英文長句
```

### 支援格式

`.html` `.htm` `.md` `.txt` `.json` `.yaml` `.yml` `.js` `.ts` `.py` `.xml`

### 翻譯流程

```
batch_translate.py  →  Claude 語境審查  →  validate_zh_tw.py
  （機械替換）            （修正語感）         （最終驗收 ✅）
```

---

## 環境需求

- Python 3.8+（執行翻譯腳本）
- 現代瀏覽器（預覽 HTML）

---

*基於 [Claude Code 官方文件](https://code.claude.com/docs/en/sub-agents) 整理製作 · 2026*
