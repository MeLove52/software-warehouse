#!/usr/bin/env python3
import csv
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "software.csv"
README_PATH = ROOT / "README.md"

STATUS_ORDER = [
    "在用",
    "试用中",
    "待复评",
    "已卸载",
    "永久弃用",
    "暂不考虑",
]

STATUS_EMOJI = {
    "在用": "🟢",
    "试用中": "🟡",
    "待复评": "🟠",
    "已卸载": "🔴",
    "永久弃用": "⚫",
    "暂不考虑": "⚪",
}

SCORE_FIELDS = [
    "function_score",
    "stability_score",
    "ux_score",
    "sync_score",
    "price_score",
    "privacy_score",
]


def read_software():
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def safe_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def average(values):
    values = [v for v in values if v is not None]
    if not values:
        return "—"
    return f"{sum(values) / len(values):.2f}"


def escape_md(text):
    return str(text).replace("|", "\\|").replace("\n", "<br>")


def build_stats(rows):
    total = len(rows)

    status_counter = Counter(row["status"] for row in rows)
    category_counter = Counter(row["category"] for row in rows)

    category_status = defaultdict(Counter)
    for row in rows:
        category_status[row["category"]][row["status"]] += 1

    overall_scores = [safe_float(row.get("overall_score")) for row in rows]

    retest_rows = [
        row for row in rows
        if row.get("status") == "待复评"
    ]

    abandoned_rows = [
        row for row in rows
        if row.get("status") == "永久弃用"
    ]

    lines = []

    lines.append("### 按状态统计")
    lines.append("")
    lines.append("| 状态 | 数量 | 占比 |")
    lines.append("|---|---:|---:|")

    for status in STATUS_ORDER:
        count = status_counter.get(status, 0)
        percent = f"{count / total * 100:.1f}%" if total else "0.0%"
        emoji = STATUS_EMOJI.get(status, "⚪")
        lines.append(f"| {emoji} {status} | {count} | {percent} |")

    other_statuses = set(status_counter) - set(STATUS_ORDER)
    for status in sorted(other_statuses):
        count = status_counter[status]
        percent = f"{count / total * 100:.1f}%" if total else "0.0%"
        lines.append(f"| ⚪ {escape_md(status)} | {count} | {percent} |")

    lines.append(f"| **合计** | **{total}** | **100.0%** |")
    lines.append("")

    lines.append("### 按分类统计")
    lines.append("")
    lines.append("| 分类 | 总数 | 在用 | 试用中 | 待复评 | 已卸载 | 永久弃用 | 暂不考虑 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")

    for category, count in category_counter.most_common():
        counts = category_status[category]
        lines.append(
            "| "
            f"{escape_md(category)} | {count} | "
            f"{counts.get('在用', 0)} | "
            f"{counts.get('试用中', 0)} | "
            f"{counts.get('待复评', 0)} | "
            f"{counts.get('已卸载', 0)} | "
            f"{counts.get('永久弃用', 0)} | "
            f"{counts.get('暂不考虑', 0)} |"
        )

    lines.append("")

    lines.append("### 评分概览")
    lines.append("")
    lines.append("| 指标 | 平均分 |")
    lines.append("|---|---:|")

    for field in SCORE_FIELDS:
        label = {
            "function_score": "功能匹配",
            "stability_score": "稳定性",
            "ux_score": "操作体验",
            "sync_score": "跨端同步",
            "price_score": "价格/广告",
            "privacy_score": "隐私安全",
        }[field]

        scores = [safe_float(row.get(field)) for row in rows]
        lines.append(f"| {label} | {average(scores)} |")

    lines.append(f"| **综合评分** | **{average(overall_scores)}** |")
    lines.append("")

    lines.append("### 待复评软件")
    lines.append("")

    if retest_rows:
        lines.append("| 软件名称 | 分类 | 最近版本 | 复测条件 | 替代软件 |")
        lines.append("|---|---|---|---|---|")

        for row in retest_rows:
            lines.append(
                "| "
                f"{escape_md(row['name'])} | "
                f"{escape_md(row['category'])} | "
                f"{escape_md(row.get('version', ''))} | "
                f"{escape_md(row.get('retest_condition', ''))} | "
                f"{escape_md(row.get('alternative', ''))} |"
            )
    else:
        lines.append("暂无待复评软件。")

    lines.append("")

    lines.append("### 永久弃用软件")
    lines.append("")

    if abandoned_rows:
        lines.append("| 软件名称 | 分类 | 永久弃用原因 | 替代软件 |")
        lines.append("|---|---|---|---|")

        for row in abandoned_rows:
            lines.append(
                "| "
                f"{escape_md(row['name'])} | "
                f"{escape_md(row['category'])} | "
                f"{escape_md(row.get('abandon_reason', ''))} | "
                f"{escape_md(row.get('alternative', ''))} |"
            )
    else:
        lines.append("暂无永久弃用软件。")

    return "\n".join(lines)


def update_readme(stats_markdown):
    content = README_PATH.read_text(encoding="utf-8")

    start_marker = "<!-- STATS:START -->"
    end_marker = "<!-- STATS:END -->"

    if start_marker not in content or end_marker not in content:
        raise SystemExit(
            "README.md 中必须包含 <!-- STATS:START --> 和 <!-- STATS:END --> 标记。"
        )

    before, rest = content.split(start_marker, 1)
    _, after = rest.split(end_marker, 1)

    new_content = (
        before
        + start_marker
        + "\n\n"
        + stats_markdown
        + "\n\n"
        + end_marker
        + after
    )

    README_PATH.write_text(new_content, encoding="utf-8")


def main():
    rows = read_software()
    stats_markdown = build_stats(rows)
    update_readme(stats_markdown)
    print("Statistics generated successfully.")


if __name__ == "__main__":
    main()
