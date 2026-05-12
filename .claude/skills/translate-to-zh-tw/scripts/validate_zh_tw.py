#!/usr/bin/env python3
"""
validate_zh_tw.py - 驗收掃描：檢查翻譯後的檔案是否有殘留的原始語言

掃描項目：
  1. 殘留簡體中文字（與繁體字形不同的字）
  2. 殘留日文（平假名、片假名）
  3. 殘留大段英文（排除程式碼、專有名詞、技術術語）

用法：
  python validate_zh_tw.py <file_or_dir>          # 掃描單檔或整個資料夾
  python validate_zh_tw.py <file> --strict         # 嚴格模式（英文也計入）
  python validate_zh_tw.py <file> --fix            # 嘗試自動修復簡體字
  python validate_zh_tw.py <file> --json           # 輸出 JSON 報告

回傳碼：
  0  通過（無問題）
  1  發現問題
  2  輸入錯誤
"""

import sys
import re
import os
import json
from pathlib import Path
from collections import defaultdict

# 從同目錄匯入替換表
sys.path.insert(0, str(Path(__file__).parent))
from replacements import SINGLE_CHARS, TAIWAN_VOCAB, PHRASES

# ── 簡體字偵測 ─────────────────────────────────────────────────────────────
# 僅包含「字形確實不同」的常見簡體字，避免誤報同形字
SIMPLIFIED_MAP = dict(SINGLE_CHARS)  # {simplified: traditional}

# 額外的技術詞彙（整詞比對，優先於單字）
SIMPLIFIED_PHRASES = {old: new for old, new in TAIWAN_VOCAB + PHRASES
                      if any(c in SIMPLIFIED_MAP for c in old)}

# ── 日文偵測 ──────────────────────────────────────────────────────────────
HIRAGANA = re.compile(r'[぀-ゟ]+')   # 平假名
KATAKANA  = re.compile(r'[゠-ヿ]+')  # 片假名（不含全形英文）
# 排除常見已被台灣接受的片假名外來詞（例如 アイコン → 圖示 已翻譯）
KATAKANA_EXCLUDE = re.compile(r'^[ァ-ン]{1,2}$')  # 單個短音不算

# ── 英文偵測 ──────────────────────────────────────────────────────────────
# 連續 4 個以上英文單字（排除程式碼脈絡）
LONG_ENGLISH = re.compile(r'\b[A-Za-z][a-z]+(?:\s+[A-Za-z][a-z]+){3,}\b')

# 技術詞彙白名單（不應被標記為殘留英文）
ENGLISH_WHITELIST = re.compile(
    r'\b(?:'
    r'Claude|Sub-?agents?|Agent\s*Teams?|Haiku|Sonnet|Opus|'
    r'API|URL|HTTP|HTTPS|JSON|YAML|HTML|CSS|JavaScript|TypeScript|'
    r'Python|Node|npm|git|GitHub|PR|JWT|SQL|Redis|CDN|ID|'
    r'Explore|Plan|Step|Skills?|Hooks?|Bash|Read|Write|Edit|Grep|Glob|'
    r'Team\s*Lead|Teammates?|Mailbox|Task\s*List|'
    r'true|false|null|undefined|void|async|await|const|let|var|'
    r'[A-Z][a-z]+(?:[A-Z][a-z]+)+|'  # camelCase
    r'[a-z]+_[a-z_]+|'               # snake_case
    r'[A-Z][A-Z_]+[A-Z]|'            # UPPER_CASE
    r'\w+\.\w+'                       # dotted.names
    r')\b',
    re.IGNORECASE
)

# ── 需要跳過的區塊 ────────────────────────────────────────────────────────
# HTML 的 CSS、JS、code 區塊
HTML_SKIP = re.compile(
    r'<style[^>]*>.*?</style>|<script[^>]*>.*?</script>|'
    r'<pre[^>]*>.*?</pre>|<code[^>]*>.*?</code>|'
    r'<\w[^>]*>',  # 所有 HTML 標籤本身
    re.DOTALL | re.IGNORECASE
)
# Markdown 代碼區塊
MD_SKIP = re.compile(r'```[\s\S]*?```|`[^`]+`', re.MULTILINE)


# ── 主掃描邏輯 ───────────────────────────────────────────────────────────

class Issue:
    def __init__(self, kind, line_no, char_or_phrase, context, suggestion=''):
        self.kind       = kind          # 'simplified' | 'japanese' | 'english'
        self.line_no    = line_no
        self.char       = char_or_phrase
        self.context    = context       # 前後 40 字
        self.suggestion = suggestion    # 建議替換值

    def to_dict(self):
        return {
            'kind':       self.kind,
            'line':       self.line_no,
            'found':      self.char,
            'context':    self.context,
            'suggestion': self.suggestion,
        }

    def __repr__(self):
        sug = f' → {self.suggestion}' if self.suggestion else ''
        return (f'  [L{self.line_no:4d}] [{self.kind}] "{self.char}"{sug}\n'
                f'          …{self.context}…')


def strip_non_translatable(content: str, file_type: str) -> str:
    """移除不需要掃描的區塊，返回需要掃描的純文字。
    重要：用等量的換行符替換，確保行號與原始內容一致。"""
    def preserve_newlines(m):
        return '\n' * m.group(0).count('\n')

    if file_type == 'html':
        return HTML_SKIP.sub(preserve_newlines, content)
    elif file_type in ('md',):
        return MD_SKIP.sub(preserve_newlines, content)
    return content


def scan_content(content: str, file_type: str,
                 strict_english: bool = False) -> list:
    """掃描內容，回傳 Issue 列表。"""
    issues = []

    # 逐行掃描（用於定位行號）
    scannable = strip_non_translatable(content, file_type)
    lines     = content.split('\n')  # 原始行（用於上下文）
    scan_lines = scannable.split('\n')

    for line_no, (orig_line, scan_line) in enumerate(
            zip(lines, scan_lines), start=1):

        scan_text = scan_line.strip()
        if not scan_text:
            continue

        context_window = 40

        # ── 1. 殘留簡體中文詞組（整詞比對優先）───────────────────────────
        for simp_phrase, trad_phrase in SIMPLIFIED_PHRASES.items():
            if simp_phrase in scan_text:
                idx = orig_line.find(simp_phrase)
                ctx = orig_line[max(0, idx - context_window):
                                idx + len(simp_phrase) + context_window]
                issues.append(Issue(
                    'simplified', line_no, simp_phrase,
                    ctx.strip(), trad_phrase
                ))

        # ── 2. 殘留簡體中文單字 ──────────────────────────────────────────
        for simp_char, trad_char in SIMPLIFIED_MAP.items():
            # 跳過已在詞組中標記的
            if any(simp_char in p for p in SIMPLIFIED_PHRASES if p in scan_text):
                continue
            for m in re.finditer(re.escape(simp_char), scan_text):
                idx  = orig_line.find(simp_char, max(0, m.start() - 5))
                if idx == -1:
                    idx = 0
                ctx  = orig_line[max(0, idx - context_window):
                                 idx + 1 + context_window]
                issues.append(Issue(
                    'simplified', line_no, simp_char,
                    ctx.strip(), trad_char
                ))

        # ── 3. 殘留日文 ──────────────────────────────────────────────────
        for pattern, kind_label in [(HIRAGANA, '平假名'),
                                     (KATAKANA,  '片假名')]:
            for m in pattern.finditer(scan_text):
                match_text = m.group(0)
                if KATAKANA_EXCLUDE.match(match_text):
                    continue
                idx = orig_line.find(match_text)
                if idx == -1:
                    idx = 0
                ctx = orig_line[max(0, idx - context_window):
                                idx + len(match_text) + context_window]
                issues.append(Issue(
                    'japanese', line_no, f'{kind_label}：{match_text}',
                    ctx.strip()
                ))

        # ── 4. 殘留英文長句（可選，嚴格模式）────────────────────────────
        if strict_english:
            for m in LONG_ENGLISH.finditer(scan_text):
                eng_text = m.group(0)
                # 如果全是白名單詞彙，跳過
                cleaned = ENGLISH_WHITELIST.sub('', eng_text).strip()
                if len(cleaned) < 10:
                    continue
                idx = orig_line.find(eng_text[:20])
                if idx == -1:
                    idx = 0
                ctx = orig_line[max(0, idx - context_window):
                                idx + len(eng_text) + context_window]
                issues.append(Issue('english', line_no, eng_text, ctx.strip()))

    # 去除重複（同一行、同一字）
    seen   = set()
    unique = []
    for issue in issues:
        key = (issue.line_no, issue.char)
        if key not in seen:
            seen.add(key)
            unique.append(issue)

    return sorted(unique, key=lambda i: (i.line_no, i.kind))


def auto_fix(content: str, issues: list) -> str:
    """嘗試自動修復有建議值的問題（僅限簡體字）。"""
    for issue in issues:
        if issue.kind == 'simplified' and issue.suggestion:
            content = content.replace(issue.char, issue.suggestion)
    return content


def get_file_type(path: Path) -> str:
    ext = path.suffix.lower()
    return {
        '.html': 'html', '.htm': 'html',
        '.md':   'md',
        '.txt':  'text', '.xml': 'text', '.csv': 'text',
        '.json': 'text', '.yaml': 'text', '.yml': 'text',
        '.js':   'code', '.ts':  'code', '.py':  'code',
    }.get(ext, 'text')


def scan_file(path: Path, strict_english: bool = False,
              auto_fix_mode: bool = False) -> dict:
    """掃描單一檔案，回傳報告 dict。"""
    try:
        content   = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        return {'file': str(path), 'status': 'error',
                'message': '無法讀取（非 UTF-8）', 'issues': []}

    file_type = get_file_type(path)
    issues    = scan_content(content, file_type, strict_english)

    if auto_fix_mode and issues:
        fixed_content = auto_fix(content, issues)
        path.write_text(fixed_content, encoding='utf-8')
        # 重新掃描確認
        issues = scan_content(fixed_content, file_type, strict_english)

    by_kind = defaultdict(list)
    for issue in issues:
        by_kind[issue.kind].append(issue)

    return {
        'file':       str(path),
        'file_type':  file_type,
        'status':     'pass' if not issues else 'fail',
        'total':      len(issues),
        'simplified': len(by_kind['simplified']),
        'japanese':   len(by_kind['japanese']),
        'english':    len(by_kind['english']),
        'issues':     issues,
        'fixed':      auto_fix_mode,
    }


# ── 報告輸出 ──────────────────────────────────────────────────────────────

ICONS = {'simplified': '🔡', 'japanese': '🈶', 'english': '🔤'}
LABELS = {'simplified': '殘留簡體字', 'japanese': '殘留日文',
          'english': '殘留英文長句'}


def print_file_report(report: dict, verbose: bool = True):
    path  = report['file']
    total = report['total']

    if report['status'] == 'error':
        print(f'❌ {path}  ({report["message"]})')
        return

    if report['status'] == 'pass':
        print(f'✅ {path}  — 通過！無殘留原始語言')
        return

    print(f'\n{"─"*60}')
    print(f'⚠️  {path}')
    print(f'   發現 {total} 個問題：'
          f'簡體字 {report["simplified"]} | '
          f'日文 {report["japanese"]} | '
          f'英文 {report["english"]}')

    if verbose and report['issues']:
        by_kind = defaultdict(list)
        for issue in report['issues']:
            by_kind[issue.kind].append(issue)

        for kind in ['simplified', 'japanese', 'english']:
            items = by_kind.get(kind, [])
            if not items:
                continue
            print(f'\n  {ICONS[kind]} {LABELS[kind]}（{len(items)} 處）：')
            for issue in items[:20]:  # 最多顯示 20 條
                print(repr(issue))
            if len(items) > 20:
                print(f'  … 還有 {len(items) - 20} 處（使用 --json 輸出完整報告）')


def print_summary(reports: list):
    pass_files = [r for r in reports if r['status'] == 'pass']
    fail_files = [r for r in reports if r['status'] == 'fail']
    err_files  = [r for r in reports if r['status'] == 'error']
    total_issues = sum(r['total'] for r in fail_files)

    print(f'\n{"="*60}')
    print(f'驗收掃描結果')
    print(f'{"="*60}')
    print(f'  ✅ 通過：{len(pass_files)} 個檔案')
    if fail_files:
        print(f'  ⚠️  問題：{len(fail_files)} 個檔案，共 {total_issues} 處需修正')
    if err_files:
        print(f'  ❌ 錯誤：{len(err_files)} 個檔案')

    if fail_files:
        total_simp = sum(r['simplified'] for r in fail_files)
        total_ja   = sum(r['japanese']   for r in fail_files)
        total_en   = sum(r['english']    for r in fail_files)
        print(f'\n  問題分類：')
        if total_simp: print(f'    🔡 殘留簡體字：{total_simp} 處')
        if total_ja:   print(f'    🈶 殘留日文：{total_ja} 處')
        if total_en:   print(f'    🔤 殘留英文長句：{total_en} 處')
        print('\n  📝 建議：將上方行號和內容提供給 Claude，請求修正。')
        print(f'{"="*60}')
        return 1  # exit code
    print(f'{"="*60}')
    return 0


# ── CLI 入口 ──────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0)

    strict  = '--strict' in args
    fix     = '--fix'    in args
    as_json = '--json'   in args
    args    = [a for a in args if not a.startswith('--')]

    input_path = Path(args[0])
    if not input_path.exists():
        print(f'錯誤：找不到 {input_path}', file=sys.stderr)
        sys.exit(2)

    SKIP_EXT = {'.png', '.jpg', '.gif', '.svg', '.ico', '.webp',
                '.mp4', '.mp3', '.pdf', '.zip', '.exe', '.dmg',
                '.woff', '.woff2', '.ttf'}

    if input_path.is_dir():
        files = [f for f in input_path.rglob('*')
                 if f.is_file() and f.suffix.lower() not in SKIP_EXT]
    else:
        files = [input_path]

    reports = []
    for f in sorted(files):
        r = scan_file(f, strict, fix)
        reports.append(r)
        if not as_json:
            print_file_report(r, verbose=True)

    if as_json:
        output = [dict(**{k: v for k, v in r.items() if k != 'issues'},
                       issues=[i.to_dict() for i in r.get('issues', [])])
                  for r in reports]
        print(json.dumps(output, ensure_ascii=False, indent=2))
        exit_code = 1 if any(r['status'] == 'fail' for r in reports) else 0
    else:
        exit_code = print_summary(reports)

    sys.exit(exit_code or 0)


if __name__ == '__main__':
    main()
