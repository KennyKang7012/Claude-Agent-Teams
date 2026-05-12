#!/usr/bin/env python3
"""
batch_translate.py - 批量轉換檔案/資料夾為台灣繁體中文

支援格式：.html .htm .md .txt .json .yaml .yml .js .ts .py .xml .csv

用法：
  python batch_translate.py <input_file> [output_file]
  python batch_translate.py <input_dir>  [output_dir]   # 整個資料夾
  python batch_translate.py <input_file> --report       # 顯示詳細替換報告

注意：
  - HTML：跳過 <style>、<script>（但翻譯 JS 字串文字）、<pre>/<code> 區塊
  - Markdown：跳過圍欄代碼區塊（``` ```）和行內代碼（`...`）
  - JSON/YAML：只翻譯字串值，保留 key 和結構
  - JS/TS/PY：只翻譯字串文字和注解

此腳本處理機械性替換，AI（Claude）負責審查殘留語境問題。
"""

import sys
import re
import os
from pathlib import Path
from datetime import datetime

# 從同目錄匯入替換表
sys.path.insert(0, str(Path(__file__).parent))
from replacements import ALL_REPLACEMENTS

# ── 不可翻譯區塊的正則表達式 ───────────────────────────────────────────────

# HTML：完整的 <style> 和 <pre>/<code> 區塊
HTML_SKIP_BLOCK = re.compile(
    r'(<style[^>]*>.*?</style>)|'
    r'(<pre[^>]*>.*?</pre>)|'
    r'(<code[^>]*>.*?</code>)',
    re.DOTALL | re.IGNORECASE
)

# HTML：<script> 區塊（需特殊處理：翻譯字串文字但保留程式碼）
HTML_SCRIPT_BLOCK = re.compile(
    r'<script[^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE
)

# Markdown：圍欄代碼區塊
MD_FENCE_BLOCK = re.compile(r'```[\s\S]*?```', re.MULTILINE)

# Markdown：行內代碼
MD_INLINE_CODE = re.compile(r'`[^`]+`')

# JavaScript/Python：字串文字（單引號和雙引號）
JS_STRING = re.compile(r"""(?<![\\])(['"])((?:(?!\1)[^\\]|\\.)*)(\1)""")

# 注解
JS_LINE_COMMENT  = re.compile(r'(//)([^\n]*)')
JS_BLOCK_COMMENT = re.compile(r'(/\*)(.*?)(\*/)', re.DOTALL)
PY_LINE_COMMENT  = re.compile(r'(#)([^\n]*)')

# ── 核心替換函式 ──────────────────────────────────────────────────────────

def apply_replacements(text: str, replacements=None) -> tuple[str, int]:
    """
    對文字套用替換表，回傳 (新文字, 替換次數)。
    replacements 預設使用 ALL_REPLACEMENTS。
    """
    if replacements is None:
        replacements = ALL_REPLACEMENTS
    count = 0
    for old, new in replacements:
        if old in text:
            n = text.count(old)
            text = text.replace(old, new)
            count += n
    return text, count


def translate_js_strings(js_code: str) -> tuple[str, int]:
    """翻譯 JS/TS 程式碼中的字串文字和注解。"""
    total = 0

    def replace_string(m):
        quote, content, _ = m.group(1), m.group(2), m.group(3)
        new_content, n = apply_replacements(content)
        nonlocal total
        total += n
        return f"{quote}{new_content}{quote}"

    def replace_line_comment(m):
        prefix, comment = m.group(1), m.group(2)
        new_comment, n = apply_replacements(comment)
        nonlocal total
        total += n
        return f"{prefix}{new_comment}"

    def replace_block_comment(m):
        open_, body, close = m.group(1), m.group(2), m.group(3)
        new_body, n = apply_replacements(body)
        nonlocal total
        total += n
        return f"{open_}{new_body}{close}"

    js_code = JS_STRING.sub(replace_string, js_code)
    js_code = JS_LINE_COMMENT.sub(replace_line_comment, js_code)
    js_code = JS_BLOCK_COMMENT.sub(replace_block_comment, js_code)
    return js_code, total


# ── 各格式翻譯函式 ────────────────────────────────────────────────────────

def translate_html(content: str) -> tuple[str, int]:
    """
    翻譯 HTML 檔案：
    - 修正 lang 屬性和字型設定
    - 翻譯 CSS content: 屬性值中的中文
    - 跳過 <style>（其餘）、<pre>、<code> 區塊
    - 翻譯 <script> 區塊內的字串文字
    - 翻譯其餘 HTML 文字
    - 翻譯 aria-label, title, alt, placeholder 屬性值
    """
    total = 0

    # 0. 文件層級特殊替換（在佔位符之前處理）
    doc_fixes = [
        ('lang="zh-CN"',  'lang="zh-TW"'),
        ("lang='zh-CN'",  "lang='zh-TW'"),
        ("'PingFang SC'", "'PingFang TC'"),
        ('"PingFang SC"', '"PingFang TC"'),
    ]
    for old, new in doc_fixes:
        if old in content:
            content = content.replace(old, new)
            total += 1

    # 0b. 翻譯 CSS <style> 區塊中的 content: '...' 值
    def translate_css_content(m):
        quote = m.group(1)
        value = m.group(2)
        new_value, n = apply_replacements(value)
        nonlocal total
        total += n
        return f"content: {quote}{new_value}{quote}"

    # 只翻譯 CSS content 屬性中的字串（包含中文時才替換）
    css_content_re = re.compile(r"content:\s*(['\"])([^'\"]*[一-鿿][^'\"]*)\1")
    content = css_content_re.sub(translate_css_content, content)

    placeholders = {}
    ph_idx = [0]

    def make_placeholder(text):
        key = f'\x00PH{ph_idx[0]}\x00'
        placeholders[key] = text
        ph_idx[0] += 1
        return key

    # 1. 替換需跳過的靜態區塊
    def skip_block(m):
        return make_placeholder(m.group(0))

    content = HTML_SKIP_BLOCK.sub(skip_block, content)

    # 2. 翻譯 <script> 區塊內的字串文字
    def handle_script(m):
        open_tag = m.group(0)[:m.start(1) - m.start(0)]  # <script ...>
        js_body   = m.group(1)
        close_tag = '</script>'
        # 取得 <script ...> 開頭
        full = m.group(0)
        script_open = full[:full.index('>') + 1]
        translated_js, n = translate_js_strings(js_body)
        nonlocal total
        total += n
        return make_placeholder(f'{script_open}{translated_js}{close_tag}')

    content = HTML_SCRIPT_BLOCK.sub(handle_script, content)

    # 3. 翻譯可翻譯的 HTML 屬性值
    def translate_attr(m):
        attr_name = m.group(1).lower()
        quote     = m.group(2)
        value     = m.group(3)
        new_value, n = apply_replacements(value)
        nonlocal total
        total += n
        return f'{attr_name}={quote}{new_value}{quote}'

    translatable_attrs = r'(aria-label|title|alt|placeholder|content|data-tooltip)'
    attr_pattern = re.compile(
        rf'{translatable_attrs}=(["\'])([^"\']*)\2',
        re.IGNORECASE
    )
    content = attr_pattern.sub(translate_attr, content)

    # 4. 翻譯其餘文字（HTML 標籤之間的文字節點）
    def translate_text_node(m):
        text = m.group(0)
        # 若文字節點是純空白則跳過
        if not text.strip():
            return text
        new_text, n = apply_replacements(text)
        nonlocal total
        total += n
        return new_text

    # 匹配標籤之間的文字（排除標籤本身）
    content = re.sub(r'(?<=>)[^<]+(?=<)', translate_text_node, content)

    # 5. 還原佔位符
    for key, original in placeholders.items():
        content = content.replace(key, original)

    return content, total


def translate_markdown(content: str) -> tuple[str, int]:
    """翻譯 Markdown：跳過代碼區塊和行內代碼。"""
    total = 0
    placeholders = {}
    ph_idx = [0]

    def make_ph(text):
        key = f'\x00PH{ph_idx[0]}\x00'
        placeholders[key] = text
        ph_idx[0] += 1
        return key

    content = MD_FENCE_BLOCK.sub(lambda m: make_ph(m.group(0)), content)
    content = MD_INLINE_CODE.sub(lambda m: make_ph(m.group(0)), content)

    new_content, n = apply_replacements(content)
    total += n

    for key, original in placeholders.items():
        new_content = new_content.replace(key, original)

    return new_content, total


def translate_json_yaml(content: str) -> tuple[str, int]:
    """翻譯 JSON/YAML：只翻譯字串值（雙引號或單引號包覆的文字）。"""
    total = 0

    def replace_str(m):
        quote, value, _ = m.group(1), m.group(2), m.group(3)
        new_value, n = apply_replacements(value)
        nonlocal total
        total += n
        return f'{quote}{new_value}{quote}'

    content = JS_STRING.sub(replace_str, content)
    return content, total


def translate_code_file(content: str, lang: str = 'js') -> tuple[str, int]:
    """翻譯程式碼檔案（JS/TS/PY）：只翻譯字串和注解。"""
    total = 0
    if lang == 'py':
        # Python：翻譯字串和 # 注解
        content, n1 = JS_STRING.sub(
            lambda m: (
                lambda q, v, _: f'{q}{apply_replacements(v)[0]}{q}'
            )(*[m.group(1), m.group(2), m.group(3)]), content
        ), 0
        # 修正：重新實作以正確計數
        content_new, n1 = '', 0

        def py_str(m):
            nonlocal n1, total
            q, v, _ = m.group(1), m.group(2), m.group(3)
            nv, n = apply_replacements(v)
            n1 += n
            return f'{q}{nv}{q}'

        content = JS_STRING.sub(py_str, content)
        total += n1

        def py_comment(m):
            nonlocal total
            prefix, comment = m.group(1), m.group(2)
            nc, n = apply_replacements(comment)
            total += n
            return f'{prefix}{nc}'

        content = PY_LINE_COMMENT.sub(py_comment, content)
    else:
        content, n = translate_js_strings(content)
        total += n
    return content, total


def translate_plain_text(content: str) -> tuple[str, int]:
    """翻譯純文字。"""
    return apply_replacements(content)


# ── 主翻譯分派器 ──────────────────────────────────────────────────────────

EXTENSION_MAP = {
    '.html': ('html',  translate_html),
    '.htm':  ('html',  translate_html),
    '.md':   ('md',    translate_markdown),
    '.txt':  ('text',  translate_plain_text),
    '.json': ('json',  translate_json_yaml),
    '.yaml': ('yaml',  translate_json_yaml),
    '.yml':  ('yaml',  translate_json_yaml),
    '.js':   ('js',    lambda c: translate_code_file(c, 'js')),
    '.ts':   ('ts',    lambda c: translate_code_file(c, 'js')),
    '.py':   ('py',    lambda c: translate_code_file(c, 'py')),
    '.xml':  ('text',  translate_plain_text),
    '.csv':  ('text',  translate_plain_text),
}

SKIP_EXTENSIONS = {
    '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico', '.webp',
    '.mp4', '.mp3', '.wav', '.pdf', '.zip', '.tar', '.gz',
    '.exe', '.dmg', '.bin', '.woff', '.woff2', '.ttf', '.eot',
}


def translate_file(input_path: Path, output_path: Path = None,
                   report: bool = False) -> dict:
    """
    翻譯單一檔案。
    回傳 dict: {input, output, type, replacements, status, message}
    """
    ext = input_path.suffix.lower()

    if ext in SKIP_EXTENSIONS:
        return {'status': 'skip', 'message': f'不支援的格式：{ext}', 'input': str(input_path)}

    if ext not in EXTENSION_MAP:
        return {'status': 'skip', 'message': f'未知格式：{ext}', 'input': str(input_path)}

    file_type, translator = EXTENSION_MAP[ext]

    # 決定輸出路徑
    if output_path is None:
        stem = input_path.stem
        # 避免重複加 .zh-tw
        if '.zh-tw' not in stem:
            output_path = input_path.parent / f'{stem}.zh-tw{ext}'
        else:
            output_path = input_path  # 原地更新

    try:
        content = input_path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        return {'status': 'error', 'message': '無法讀取（非 UTF-8 編碼）', 'input': str(input_path)}

    translated, count = translator(content)
    output_path.write_text(translated, encoding='utf-8')

    result = {
        'status':       'ok',
        'input':        str(input_path),
        'output':       str(output_path),
        'type':         file_type,
        'replacements': count,
        'message':      f'完成，共替換 {count} 處',
    }
    return result


def translate_directory(input_dir: Path, output_dir: Path = None,
                        report: bool = False) -> list:
    """遞迴翻譯資料夾內所有支援的檔案。"""
    if output_dir is None:
        output_dir = input_dir.parent / f'{input_dir.name}-zh-tw'
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for src in sorted(input_dir.rglob('*')):
        if src.is_dir():
            continue
        rel = src.relative_to(input_dir)
        dst_stem = rel.stem
        if '.zh-tw' not in dst_stem:
            dst_stem = f'{dst_stem}.zh-tw'
        dst = output_dir / rel.parent / f'{dst_stem}{rel.suffix}'
        dst.parent.mkdir(parents=True, exist_ok=True)
        results.append(translate_file(src, dst, report))

    return results


# ── 輸出報告 ─────────────────────────────────────────────────────────────

def print_report(results: list):
    ok    = [r for r in results if r.get('status') == 'ok']
    skip  = [r for r in results if r.get('status') == 'skip']
    error = [r for r in results if r.get('status') == 'error']

    print('\n' + '='*60)
    print(f'批量翻譯完成  {datetime.now().strftime("%Y-%m-%d %H:%M")}')
    print('='*60)

    if ok:
        total_replacements = sum(r['replacements'] for r in ok)
        print(f'\n✅ 已翻譯 {len(ok)} 個檔案（共替換 {total_replacements} 處）：')
        for r in ok:
            print(f'   {r["input"]}')
            print(f'   → {r["output"]}  [{r["replacements"]} 處替換]')

    if skip:
        print(f'\n⏭  跳過 {len(skip)} 個檔案：')
        for r in skip:
            print(f'   {r["input"]}  ({r["message"]})')

    if error:
        print(f'\n❌ 錯誤 {len(error)} 個：')
        for r in error:
            print(f'   {r["input"]}  ({r["message"]})')

    print('\n⚠️  請執行 validate_zh_tw.py 確認是否有殘留的原始語言文字。')
    print('='*60)


# ── CLI 入口 ─────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0)

    report = '--report' in args
    args   = [a for a in args if not a.startswith('--')]

    input_path  = Path(args[0])
    output_path = Path(args[1]) if len(args) > 1 else None

    if not input_path.exists():
        print(f'錯誤：找不到路徑 {input_path}', file=sys.stderr)
        sys.exit(1)

    if input_path.is_dir():
        results = translate_directory(input_path, output_path, report)
    else:
        result  = translate_file(input_path, output_path, report)
        results = [result]

    print_report(results)


if __name__ == '__main__':
    main()
