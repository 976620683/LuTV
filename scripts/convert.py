import json
import re
import urllib.request
from pathlib import Path
from collections import defaultdict
from datetime import datetime, timezone, timedelta

# =============================
# LuTV 配置
# =============================

SOURCE_URL = (
    "https://raw.githubusercontent.com/"
    "qq994865664/WebViewTV/main/config/tv-config.json"
)

OUTPUT_DIR = Path(".")

BEIJING = timezone(timedelta(hours=8))

STREAM_PATTERN = re.compile(
    r"\.(m3u8|flv|mp4|mpd)(?:[?#].*)?$",
    re.IGNORECASE
)


# =============================
# 下载原始配置
# =============================

def fetch_config():

    print("正在获取 WebViewTV 配置...")

    request = urllib.request.Request(
        SOURCE_URL,
        headers={
            "User-Agent": "LuTV/1.0"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=30
    ) as response:

        content = response.read()

    return json.loads(
        content.decode("utf-8-sig")
    )


# =============================
# 判断是否为直接播放地址
# =============================

def is_stream(url):

    if not isinstance(url, str):
        return False

    if not url.startswith(
        ("http://", "https://")
    ):
        return False

    return bool(STREAM_PATTERN.search(url))


# =============================
# 清理文本
# =============================

def clean_text(value):

    return str(value).replace(
        "\n", " "
    ).replace(
        "\r", " "
    ).replace(
        ",", "，"
    ).strip()


def m3u_escape(value):

    return clean_text(value).replace(
        '"', "'"
    )


# =============================
# 解析频道
# =============================

def parse_channels(config):

    groups = defaultdict(list)

    channels = config.get("channels", [])

    total_channels = len(channels)

    total_urls = 0
    direct_urls = 0
    skipped_urls = 0
    duplicate_urls = 0

    seen = set()

    for channel in channels:

        name = clean_text(
            channel.get("name", "未知频道")
        )

        group = clean_text(
            channel.get("group", "其他")
        )

        epg_id = clean_text(
            channel.get("epgId", "")
        )

        urls = channel.get("urls", [])

        for item in urls:

            total_urls += 1

            if isinstance(item, dict):

                url = item.get("url", "")

            elif isinstance(item, str):

                url = item

            else:

                skipped_urls += 1
                continue

            if not is_stream(url):

                skipped_urls += 1
                continue

            key = (name, url)

            if key in seen:

                duplicate_urls += 1
                continue

            seen.add(key)

            direct_urls += 1

            groups[group].append({

                "name": name,

                "url": url,

                "epg_id": epg_id

            })

    return {

        "groups": groups,

        "total_channels": total_channels,

        "total_urls": total_urls,

        "direct_urls": direct_urls,

        "skipped_urls": skipped_urls,

        "duplicate_urls": duplicate_urls

    }


# =============================
# 生成 TXT
# =============================

def generate_txt(groups):

    lines = []

    for group, channels in groups.items():

        lines.append(
            f"{group},#genre#"
        )

        for channel in channels:

            lines.append(
                f"{channel['name']},{channel['url']}"
            )

        lines.append("")

    path = OUTPUT_DIR / "live.txt"

    path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print(f"已生成：{path}")


# =============================
# 生成 M3U
# =============================

def generate_m3u(groups, config):

    epg = config.get("epg", {})

    epg_url = epg.get("url", "")

    header = "#EXTM3U"

    if epg_url:

        header += f' x-tvg-url="{epg_url}"'

    lines = [header, ""]

    for group, channels in groups.items():

        for channel in channels:

            name = m3u_escape(
                channel["name"]
            )

            group_name = m3u_escape(
                group
            )

            epg_id = m3u_escape(
                channel["epg_id"]
            )

            attributes = [
                f'group-title="{group_name}"',
                f'tvg-name="{name}"'
            ]

            if epg_id:

                attributes.append(
                    f'tvg-id="{epg_id}"'
                )

            lines.append(

                "#EXTINF:-1 "
                + " ".join(attributes)
                + f",{name}"
            )

            lines.append(channel["url"])

            lines.append("")

    path = OUTPUT_DIR / "live.m3u"

    path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print(f"已生成：{path}")


# =============================
# 生成统计报告
# =============================

def generate_report(result):

    now = datetime.now(
        BEIJING
    ).strftime("%Y-%m-%d %H:%M:%S")

    groups = result["groups"]

    lines = [

        "# LuTV 直播源统计报告",

        "",

        f"- 更新时间：{now}（北京时间）",

        f"- 原始频道数：{result['total_channels']}",

        f"- 原始地址数：{result['total_urls']}",

        f"- 提取直接流地址：{result['direct_urls']}",

        f"- 跳过非直接流地址：{result['skipped_urls']}",

        f"- 重复地址：{result['duplicate_urls']}",

        f"- 有效分类数：{len(groups)}",

        "",

        "## 分类统计",

        "",

        "| 分类 | 线路数量 |",

        "|---|---:|"

    ]

    for group, channels in groups.items():

        lines.append(
            f"| {group} | {len(channels)} |"
        )

    lines.extend([

        "",

        "## 说明",

        "",

        "- 仅提取明确的视频流格式。",

        "- 普通网页地址不参与导出。",

        "- 提取成功不代表实际播放成功。",

        "- 未绕过登录或 DRM 限制。",

        "- 节目单编号沿用原始配置。"

    ])

    path = OUTPUT_DIR / "report.md"

    path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print("\n".join(lines))


# =============================
# 主程序
# =============================

def main():

    print("============================")

    print(" LuTV Converter V1.0")

    print("============================")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    config = fetch_config()

    result = parse_channels(config)

    generate_txt(result["groups"])

    generate_m3u(
        result["groups"],
        config
    )

    generate_report(result)

    print("\n全部处理完成！")


if __name__ == "__main__":

    main()
