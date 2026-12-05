# -*- coding: utf-8 -*-
"""扫描仓库中已跟踪文件的敏感信息。"""
import re
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\zz\Doubao\chats\2026-12-05\new-chat-1\fengyun-club")

files = subprocess.run(
    ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
).stdout.splitlines()

print("== 1. 可疑文件名 ==")
bad = [f for f in files if re.search(r"(^|/)\.env$|sqlite|\.pem$|\.key$|id_rsa|credential|secret", f)]
print(bad or "无")

RULES = [
    ("硬编码密码", re.compile(r"""(?i)password\s*=\s*["'][^"']{2,}["']""")),
    ("SECRET_KEY", re.compile(r"""SECRET_KEY\s*=\s*["'][^"']{6,}["']""")),
    ("API Key", re.compile(r"""(?i)api[_-]?key\s*=\s*["'][A-Za-z0-9]{12,}""")),
    ("Token", re.compile(r"""(?i)\b(token|access_key)\s*=\s*["'][A-Za-z0-9_\-]{16,}""")),
    ("手机号", re.compile(r"1[3-9]\d{9}")),
    ("身份证", re.compile(r"\b\d{17}[\dXx]\b")),
    ("邮箱", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
    ("学号样", re.compile(r"\b20\d{8}\b")),
    ("内网IP", re.compile(r"\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
]

TEXT_EXT = {".py", ".js", ".jsx", ".json", ".md", ".conf", ".service", ".timer",
            ".example", ".html", ".css", ".txt", ".yml", ".yaml", ".sh", ""}

print("\n== 2. 内容命中 ==")
for name, pat in RULES:
    hits = []
    for f in files:
        p = ROOT / f
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if pat.search(line):
                hits.append(f"{f}:{i}: {line.strip()[:110]}")
    print(f"\n--- {name} ({len(hits)}) ---")
    for h in hits[:12]:
        print(h)
    if len(hits) > 12:
        print(f"... 另有 {len(hits) - 12} 条")

print("\n== 3. 已跟踪文件总览 ==")
print(f"共 {len(files)} 个文件")