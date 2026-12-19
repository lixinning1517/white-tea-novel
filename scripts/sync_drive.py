#!/usr/bin/env python3
"""
从 Google Drive 公开只读文件夹拉取小说正文文件（如 `第092-093章.txt`）到 `chapters/` 目录。
使用 Google Drive API v3（通过环境变量 GDRIVE_API_KEY 认证），支持分页拉取 100+ 个文件。
"""
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS_DIR = ROOT / "chapters"

DEFAULT_FOLDER_ID = "1zQ6LMp5g2-3HxZQlzVZaXvd5B3bRXcgH"
CHAPTER_FILE_RE = re.compile(r"^第\d+(?:-\d+)?章.*\.txt$")
DRIVE_API_BASE = "https://www.googleapis.com/drive/v3/files"


def list_drive_files(folder_id: str, api_key: str) -> list[dict]:
    """分页列出 Google Drive 文件夹内的所有未删除文件（支持 100+ 文件）。"""
    files: list[dict] = []
    page_token = None
    query = f"'{folder_id}' in parents and trashed = false"

    while True:
        params = {
            "q": query,
            "key": api_key,
            "pageSize": 1000,
            "fields": "nextPageToken,files(id,name,mimeType,md5Checksum,modifiedTime)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
            "orderBy": "name",
        }
        if page_token:
            params["pageToken"] = page_token

        url = f"{DRIVE_API_BASE}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers={"User-Agent": "white-tea-novel-sync/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            print(f"[ERROR] Google Drive 列表请求失败 (HTTP {exc.code}): {body}", file=sys.stderr)
            sys.exit(1)
        except urllib.error.URLError as exc:
            print(f"[ERROR] 网络请求失败: {exc}", file=sys.stderr)
            sys.exit(1)

        files.extend(data.get("files", []))
        page_token = data.get("nextPageToken")
        if not page_token:
            break

    return files


def download_drive_file(file_meta: dict, api_key: str) -> bytes:
    """下载单个文件内容；若为 Google Docs 则导出为纯文本。"""
    file_id = file_meta["id"]
    mime_type = file_meta.get("mimeType", "")

    if mime_type == "application/vnd.google-apps.document":
        params = urllib.parse.urlencode({"mimeType": "text/plain", "key": api_key})
        url = f"{DRIVE_API_BASE}/{file_id}/export?{params}"
    else:
        params = urllib.parse.urlencode({"alt": "media", "key": api_key})
        url = f"{DRIVE_API_BASE}/{file_id}?{params}"

    req = urllib.request.Request(url, headers={"User-Agent": "white-tea-novel-sync/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(
            f"[ERROR] 下载文件 {file_meta.get('name')} 失败 (HTTP {exc.code}): {body}",
            file=sys.stderr,
        )
        sys.exit(1)
    except urllib.error.URLError as exc:
        print(f"[ERROR] 下载文件 {file_meta.get('name')} 网络错误: {exc}", file=sys.stderr)
        sys.exit(1)

    # 去除 UTF-8 BOM 并确保为合法 UTF-8（若原文件为 GBK/GB18030 则自动转码）
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    try:
        raw.decode("utf-8")
        return raw
    except UnicodeDecodeError:
        text = raw.decode("gb18030", errors="replace")
        return text.encode("utf-8")


def main() -> None:
    api_key = os.environ.get("GDRIVE_API_KEY", "").strip()
    if not api_key:
        print(
            "[ERROR] 未检测到环境变量 GDRIVE_API_KEY。请在 GitHub 仓库的 "
            "Settings -> Secrets and variables -> Actions 中添加 GDRIVE_API_KEY。",
            file=sys.stderr,
        )
        sys.exit(1)

    folder_id = os.environ.get("GDRIVE_FOLDER_ID", DEFAULT_FOLDER_ID).strip() or DEFAULT_FOLDER_ID
    CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)

    all_files = list_drive_files(folder_id, api_key)
    print(f"Google Drive 文件夹共扫描到 {len(all_files)} 个条目。")

    # 若存在同名文件，按 modifiedTime 升序保留最新版本
    matched_by_name: dict[str, dict] = {}
    for item in sorted(all_files, key=lambda x: x.get("modifiedTime", "")):
        if item.get("mimeType") == "application/vnd.google-apps.folder":
            continue
        name = item.get("name", "")
        if not name or name != Path(name).name:
            continue
        if CHAPTER_FILE_RE.match(name):
            matched_by_name[name] = item

    print(f"匹配到 {len(matched_by_name)} 个章节文本文件。")

    added = 0
    updated = 0
    unchanged = 0

    for name in sorted(matched_by_name.keys()):
        meta = matched_by_name[name]
        target = CHAPTERS_DIR / name
        remote_md5 = meta.get("md5Checksum")

        if target.exists() and remote_md5:
            local_md5 = hashlib.md5(target.read_bytes()).hexdigest()
            if local_md5 == remote_md5:
                unchanged += 1
                continue

        new_bytes = download_drive_file(meta, api_key)
        if target.exists():
            if target.read_bytes() == new_bytes:
                unchanged += 1
                continue
            target.write_bytes(new_bytes)
            updated += 1
            print(f"[UPDATED] {name}")
        else:
            target.write_bytes(new_bytes)
            added += 1
            print(f"[ADDED]   {name}")

    print(f"同步完成：新增 {added} 个，更新 {updated} 个，无变动 {unchanged} 个。")


if __name__ == "__main__":
    main()
