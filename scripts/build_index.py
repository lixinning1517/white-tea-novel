#!/usr/bin/env python3
"""
自动扫描 chapters/*.txt，按 `第X章 标题` 拆分成前端静态阅读器所需的 JSON 数据。
支持单个大合并 txt，也支持每天放一个 `第092-093章.txt` 的分批文件。
"""
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS_DIR = ROOT / "chapters"
DATA_DIR = ROOT / "data"
OUT_CHAPTERS_DIR = DATA_DIR / "chapters"

CHAPTER_RE = re.compile(r"^第(\d+)章\s*(.*)$")


def get_volume(num: int) -> dict:
    if num == 0:
        return {"id": 0, "name": "序言与说明", "range": "前情提要"}
    elif 92 <= num <= 155:
        return {"id": 1, "name": "第一卷 · 高一下（十二班与前六十）", "range": "第92—155章"}
    elif 156 <= num <= 220:
        return {"id": 2, "name": "第二卷 · 高二上（零班与青云山）", "range": "第156—220章"}
    elif 221 <= num <= 285:
        return {"id": 3, "name": "第三卷 · 高二下（风暴与大雪无声）", "range": "第221—285章"}
    else:
        return {"id": 4, "name": "第四卷 · 高三与终章（第一千零一次表白）", "range": "第286—351章"}


def parse_all():
    OUT_CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_CHAPTERS_DIR.glob("*.json"):
        old.unlink()

    chapters_map = {}

    for txt_file in sorted(CHAPTERS_DIR.glob("*.txt")):
        content = txt_file.read_text(encoding="utf-8").replace("\r\n", "\n")
        current_num = None
        current_title = None
        buf = []

        def flush():
            if current_num is not None:
                body = "\n".join(buf).strip()
                paragraphs = [p.strip() for p in body.split("\n") if p.strip()]
                char_count = sum(len(p) for p in paragraphs)
                chapters_map[current_num] = {
                    "num": current_num,
                    "title": current_title or f"第{current_num}章",
                    "fullTitle": f"第{current_num}章 {current_title}".strip() if current_title else f"第{current_num}章",
                    "volume": get_volume(current_num),
                    "chars": char_count,
                    "paragraphs": paragraphs,
                    "sourceFile": txt_file.name,
                }

        for line in content.split("\n"):
            m = CHAPTER_RE.match(line.strip())
            if m:
                flush()
                current_num = int(m.group(1))
                current_title = m.group(2).strip()
                buf = []
            else:
                if current_num is not None:
                    buf.append(line)
        flush()

    sorted_nums = sorted(chapters_map.keys())
    manifest_chapters = []
    total_chars = 0
    story_chapters_count = 0

    for idx, num in enumerate(sorted_nums):
        ch = chapters_map[num]
        prev_num = sorted_nums[idx - 1] if idx > 0 else None
        next_num = sorted_nums[idx + 1] if idx + 1 < len(sorted_nums) else None

        ch_file = f"ch{num:03d}.json"
        payload = {
            "num": ch["num"],
            "title": ch["title"],
            "fullTitle": ch["fullTitle"],
            "volume": ch["volume"],
            "chars": ch["chars"],
            "prev": prev_num,
            "next": next_num,
            "paragraphs": ch["paragraphs"],
        }
        (OUT_CHAPTERS_DIR / ch_file).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        if num >= 92:
            total_chars += ch["chars"]
            story_chapters_count += 1

        manifest_chapters.append({
            "num": ch["num"],
            "title": ch["title"],
            "fullTitle": ch["fullTitle"],
            "volumeId": ch["volume"]["id"],
            "volumeName": ch["volume"]["name"],
            "volumeRange": ch["volume"]["range"],
            "chars": ch["chars"],
            "file": f"data/chapters/{ch_file}",
        })

    tz_jst = timezone(timedelta(hours=9))
    now_str = datetime.now(tz_jst).strftime("%Y-%m-%d %H:%M")

    manifest = {
        "bookTitle": "暗恋，是胆小鬼的最强言灵",
        "subtitle": "许霜线长篇同人续写 · 自第92章起",
        "tagline": "白茶花香、宜月三中的漫长日常，与第一千零一次表白。",
        "targetChapters": 260,
        "updatedAt": now_str,
        "storyChaptersCount": story_chapters_count,
        "totalChars": total_chars,
        "chapters": manifest_chapters,
    }

    (DATA_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Built {len(manifest_chapters)} chapters ({story_chapters_count} story chapters, {total_chars} chars).")


if __name__ == "__main__":
    parse_all()
