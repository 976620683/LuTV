from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
MOBILE = ["2026.02.25 山东综合.txt", "MY-TV电视节目单山东251222.txt"]

def parse(paths):
    rows, seen = [], set()
    for path in paths:
        group = "未分类"
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "," not in line:
                continue
            name, value = (part.strip() for part in line.split(",", 1))
            if value.lower() == "#genre#":
                group = name
            elif name and re.match(r"^https?://", value, re.I) and (name, value) not in seen:
                seen.add((name, value))
                rows.append((group, name, value))
    return rows

def generate(paths, prefix):
    rows = parse(paths)
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    groups = {}
    for group, name, url in rows:
        groups.setdefault(group, []).append((name, url))
    txt, m3u = [], ["#EXTM3U"]
    for group, entries in groups.items():
        txt.append(group + ",#genre#")
        for name, url in entries:
            txt.append(name + "," + url)
            safe_group = group.replace('"', "'")
            m3u.extend([f'#EXTINF:-1 group-title="{safe_group}",{name}', url])
    (out / (prefix + ".txt")).write_text("\n".join(txt) + ("\n" if txt else ""), encoding="utf-8")
    (out / (prefix + ".m3u")).write_text("\n".join(m3u) + "\n", encoding="utf-8")

if __name__ == "__main__":
    generate([ROOT / p for p in MOBILE], "mobile")
    generate([ROOT / "sources/unicom.txt"], "unicom")
