---
name: translate-to-zh-tw
description: 將簡體中文、英文、日文翻譯成台灣繁體中文。當使用者想要翻譯任何文字、文件、資料夾內的檔案，或貼上的訊息時，應立即使用此技能。觸發條件包括：「翻譯成繁體」、「翻譯成中文」、「translate to traditional chinese」、「中譯繁」、「英翻中」、「日翻中」、「幫我翻譯」、「把這個翻譯」等。即使使用者沒有明確說「繁體」，只要有翻譯需求且目標語言是中文（台灣），就應使用此技能。Translate Simplified Chinese, English, and Japanese content into Traditional Chinese (Taiwan). Trigger whenever the user wants to translate text, files, folder contents, or pasted messages — even if they just say "translate this" or "幫我翻譯" without specifying the exact target dialect.
---

# 翻譯至台灣繁體中文技能

## 技能目的

將以下語言的內容精確翻譯成**台灣慣用繁體中文**：
- 簡體中文（大陸用語 → 台灣用語）
- 英文
- 日文

支援三種輸入形式：
1. 使用者直接貼上的文字（小量，直接翻譯）
2. 單一檔案（依大小選擇直接翻譯或腳本輔助）
3. 資料夾內的多個檔案（必用腳本）

---

## 選擇翻譯方式

| 情境 | 方式 |
|---|---|
| 貼上文字或短片段 | **直接翻譯**（Claude 直接輸出） |
| 單一小型檔案（≤ 200 行） | **直接翻譯** |
| 單一大型檔案（> 200 行） | **腳本 + AI 審查**（見下方） |
| 資料夾 / 多個檔案 | **腳本 + AI 審查** |

---

## 台灣繁體中文的核心原則

台灣繁體中文不只是字形的轉換，更有獨特的用語和表達習慣，必須注意：

### 用語差異（常見錯誤）

| 大陸/香港用語 | 台灣用語 |
|---|---|
| 軟件 | 軟體 |
| 硬件 | 硬體 |
| 視頻 | 影片 |
| 鼠標 | 滑鼠 |
| 點擊 | 點擊（可接受）/ 按一下 |
| 文件（document） | 文件、檔案（依情境） |
| 應用程序 | 應用程式、App |
| 互聯網 | 網際網路 |
| 程序員 | 工程師、程式設計師 |
| 計算機 | 電腦 |
| 服務器 | 伺服器 |
| 數據庫 | 資料庫 |
| 博客 | 部落格 |
| 網絡 | 網路 |
| 信息 | 資訊、訊息（依情境）|
| 打印 | 列印 |
| 顯示器 | 螢幕 |
| 內存 | 記憶體 |
| 拷貝 | 複製 |
| 哈希 | 雜湊 |
| 密鑰 | 金鑰 |
| 緩存 | 快取 |
| 性能 | 效能 |
| 項目 | 專案 |
| 只讀 | 唯讀 |
| 老闆 | 老闆（同）|

### 英文外來詞的處理
- 台灣傾向保留英文原詞或使用台灣慣用音譯，不強迫翻譯
- 例：email 可保留，不必譯為「電子郵件」
- 品牌名、專有名詞、技術術語維持原文

### 標點符號
- 使用全形標點：，。！？；：「」『』（）
- 引號使用「」和『』，而非 " " 或 ' '
- 刪節號使用……（三個點）

---

## 執行流程

### Step 1：判斷輸入類型與大小

**A. 貼上文字 → 直接翻譯**

**B. 單一檔案 ≤ 200 行 → 直接翻譯**
- 讀取內容，在對話中完成翻譯，輸出檔案

**C. 單一大型檔案（> 200 行）→ 腳本輔助**
1. 執行 `batch_translate.py` 完成機械替換
2. 讀取輸出檔案，審查 AI 判斷難以替換的語境
3. 執行 `validate_zh_tw.py` 掃描殘留問題
4. 修正驗收報告中標記的問題

**D. 資料夾 → 腳本輔助（整批）**
1. 執行 `batch_translate.py <資料夾>` 批量轉換
2. 執行 `validate_zh_tw.py <輸出資料夾>` 整批驗收
3. 修正問題後再次驗收直到通過

---

### Step 2：偵測來源語言

自動判斷來源語言：
- **英文**：Latin alphabet 為主
- **簡體中文**：含有簡體字符（如「软件」「视频」等）
- **日文**：含有平假名（あ、い、う）或片假名（ア、イ、ウ）
- **混合語言**：分別處理各語段

---

### Step 3：翻譯

翻譯時必須：

1. **保留原意**：不增加、不刪減內容
2. **使用台灣用語**：參考上方用語對照表
3. **保留格式**：Markdown 語法、HTML 標籤、程式碼區塊保持原樣，只翻譯自然語言部分
4. **保留專有名詞**：品牌名、人名、地名、技術術語依慣例處理
5. **流暢自然**：避免直譯造成的生硬感，要符合台灣人的閱讀習慣

---

### Step 4：輸出

**文字輸入 → 直接在對話中輸出翻譯結果**

**單一檔案 → 建立翻譯後的檔案**
- 命名規則：`原檔名.zh-tw.副檔名`（例：`README.zh-tw.md`）

**資料夾 → 建立翻譯後的資料夾**
- 預設建立 `資料夾名稱-zh-tw/`，保留原有目錄結構

---

## 大型檔案：Python 腳本工作流程

腳本位於 `scripts/` 目錄，需要 Python 3.8+，無需額外套件。

### 腳本說明

| 腳本 | 用途 |
|---|---|
| `scripts/batch_translate.py` | 批量機械替換（詞彙 + 字形轉換） |
| `scripts/validate_zh_tw.py` | 驗收掃描（偵測殘留簡體字、日文、英文） |
| `scripts/replacements.py` | 共用替換表（TAIWAN_VOCAB + PHRASES + SINGLE_CHARS） |

### 翻譯步驟

```bash
# Step 1：批量翻譯（機械替換）
python scripts/batch_translate.py <輸入路徑> [輸出路徑]

# 範例：單一 HTML 檔
python scripts/batch_translate.py index.html index.zh-tw.html

# 範例：整個資料夾
python scripts/batch_translate.py docs/ docs-zh-tw/

# Step 2：驗收掃描
python scripts/validate_zh_tw.py <翻譯後路徑>

# 範例：掃描單一檔
python scripts/validate_zh_tw.py index.zh-tw.html

# 範例：掃描整個資料夾
python scripts/validate_zh_tw.py docs-zh-tw/

# 進階選項
python scripts/validate_zh_tw.py <檔案> --fix    # 自動修復簡體字
python scripts/validate_zh_tw.py <檔案> --json   # 輸出 JSON 報告（供 AI 讀取）
python scripts/validate_zh_tw.py <檔案> --strict # 也檢查英文長句
```

### 驗收報告範例

```
──────────────────────────────────────────────────────
⚠️  index.zh-tw.html
   發現 3 個問題：簡體字 2 | 日文 0 | 英文 1

  🔡 殘留簡體字（2 處）：
  [L 123] [simplified] "报" → "報"
          …匯總报告：發現…
  [L 456] [simplified] "为" → "為"
          …建議改为 bcrypt…

  🔤 殘留英文長句（1 處）：
  [L 789] [english] "This is a complete guide for…"
          …section contains This is a complete guide for users…
```

### 驗收後的 AI 修正流程

當驗收腳本回報問題時：

1. **少量問題（< 10 處）**：Claude 直接讀取報告，用 Edit 工具逐一修正
2. **中量問題（10–50 處）**：用 `--fix` 自動修復簡體字，AI 處理剩餘
3. **大量問題（> 50 處）**：考慮更新 `scripts/replacements.py` 的替換表，重新執行 `batch_translate.py`

---

## 關於 AI Agent 輔助驗收

**驗收腳本（`validate_zh_tw.py`）本身即為自動化工具，無需另行啟動 AI Agent。**

以下情境考慮啟動 AI 子代理（Agent）：

| 情境 | 做法 |
|---|---|
| 驗收報告有大量殘留（> 50 處），需批量修正 | 啟動 general-purpose Agent，傳入 `--json` 報告，讓 Agent 執行批量修正 |
| 需要評估翻譯「自然度」（腳本無法判斷） | 讓 Agent 讀取翻譯後的內容，提供閱讀品質評估 |
| 資料夾有 10 個以上檔案需要 AI 語境審查 | 啟動多個平行 Agent 分別處理不同檔案 |

一般情況下，**腳本 + Claude 主對話修正** 已足夠，不需額外啟動 Agent。

---

## 支援的檔案格式

可翻譯：
- `.md`, `.txt`, `.html`, `.htm`
- `.json`（只翻譯字串值，保留結構）
- `.yaml`, `.yml`（只翻譯字串值）
- `.csv`（依指示翻譯指定欄位）
- `.js`, `.ts`, `.py`（只翻譯字串和注解）
- `.xml`（只翻譯文字節點）

跳過（告知使用者）：
- 圖片：`.png`, `.jpg`, `.gif`, `.svg`
- 二進位：`.exe`, `.dmg`, `.zip` 等
- 字型、媒體檔案

---

## 特殊情況處理

### 程式碼中的翻譯
```python
# 原始（英文）
# This function calculates the total price
def calculate_total(items):
    return sum(items)

# 翻譯後（只翻譯注解和字串）
# 此函式計算總價格
def calculate_total(items):
    return sum(items)
```

### JSON 翻譯
```json
// 原始
{"title": "Hello World", "description": "A simple example"}

// 翻譯後（key 不翻譯，只翻譯 value）
{"title": "Hello World", "description": "一個簡單的範例"}
```

### Markdown 翻譯
保留所有 Markdown 語法（`**`、`#`、`-`、連結等），只翻譯文字內容。

---

## 品質要求

翻譯完成後，用 `validate_zh_tw.py` 驗收，並確認：
- [ ] 掃描報告顯示「✅ 通過」
- [ ] 是否使用台灣慣用詞？（非香港或大陸繁體）
- [ ] 標點符號是否正確（全形）？
- [ ] 程式碼、連結、特殊格式是否完整保留？
- [ ] 翻譯是否自然流暢，而非逐字直譯？
- [ ] 專有名詞是否處理正確？
