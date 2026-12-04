#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成第 1 周 ER 图：docs/er-v1.png / docs/er-v1.svg

只依赖 matplotlib。图形内容来自下方 ENTITIES/LINKS 声明，
改表结构时同步修改这里并重新运行即可。
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

HEADER = "#1F4E5F"
BODY = "#F8FAFC"
BORDER = "#94A3B8"
LINE = "#64748B"
TEXT = "#1E293B"
MUTED = "#64748B"
KEY_COLORS = {"PK": "#B45309", "FK": "#1D4ED8", "UK": "#7C3AED"}

ROW_H = 0.25
HEADER_H = 0.42
PAD = 0.12

ENTITIES = {
    "user": {
        "label": "user  账号",
        "x": 0.6, "top": 9.8, "w": 3.5,
        "rows": [
            ("id", "BIGINT UNSIGNED", "PK"),
            ("username", "VARCHAR(64)", "UK"),
            ("password_hash", "VARCHAR(255)", ""),
            ("display_name", "VARCHAR(64)", ""),
            ("role", "VARCHAR(16)", ""),
            ("student_no", "VARCHAR(32)", "UK"),
            ("status", "VARCHAR(16)", ""),
        ],
    },
    "problem": {
        "label": "problem  题目",
        "x": 5.2, "top": 9.8, "w": 3.6,
        "rows": [
            ("id", "BIGINT UNSIGNED", "PK"),
            ("title", "VARCHAR(128)", ""),
            ("difficulty", "VARCHAR(16)", ""),
            ("time_limit_ms", "INT UNSIGNED", ""),
            ("memory_limit_mb", "INT UNSIGNED", ""),
            ("is_published", "TINYINT(1)", ""),
            ("created_by", "BIGINT UNSIGNED", "FK"),
        ],
    },
    "tag": {
        "label": "tag  知识点",
        "x": 9.8, "top": 9.8, "w": 3.2,
        "rows": [
            ("id", "BIGINT UNSIGNED", "PK"),
            ("name", "VARCHAR(32)", "UK"),
        ],
    },
    "test_case": {
        "label": "test_case  测试点",
        "x": 5.2, "top": 6.9, "w": 3.6,
        "rows": [
            ("id", "BIGINT UNSIGNED", "PK"),
            ("problem_id", "BIGINT UNSIGNED", "FK"),
            ("case_no", "INT UNSIGNED", "UK*"),
            ("input_data", "MEDIUMTEXT", ""),
            ("expected_output", "MEDIUMTEXT", ""),
            ("is_sample", "TINYINT(1)", ""),
        ],
    },
    "problem_tag": {
        "label": "problem_tag  题目-标签",
        "x": 9.8, "top": 7.4, "w": 3.2,
        "rows": [
            ("problem_id", "BIGINT UNSIGNED", "PK,FK"),
            ("tag_id", "BIGINT UNSIGNED", "PK,FK"),
        ],
    },
    "submission": {
        "label": "submission  提交",
        "x": 0.6, "top": 5.6, "w": 3.5,
        "rows": [
            ("id", "BIGINT UNSIGNED", "PK"),
            ("user_id", "BIGINT UNSIGNED", "FK"),
            ("problem_id", "BIGINT UNSIGNED", "FK"),
            ("language", "VARCHAR(16)", ""),
            ("status", "VARCHAR(16)", ""),
            ("score", "INT UNSIGNED", ""),
            ("source_code", "MEDIUMTEXT", ""),
            ("submitted_at", "DATETIME(3)", ""),
            ("judged_at", "DATETIME(3)", ""),
        ],
    },
}

LINKS = [
    # from, to, polyline, label, label position
    ("user", "problem", [(4.1, 9.1), (5.2, 9.1)], "1 : N 创建", None),
    ("user", "submission", [(2.35, 7.4), (2.35, 5.6)], "1 : N 提交", None),
    ("problem", "test_case", [(7.0, 7.68), (7.0, 6.9)], "1 : N 包含", None),
    ("problem", "submission",
     [(5.2, 8.6), (4.55, 8.6), (4.55, 5.2), (4.1, 5.2)], "1 : N 被提交", None),
    ("problem", "problem_tag", [(8.8, 9.1), (9.8, 7.0)], "1 : N 标注", None),
    ("tag", "problem_tag", [(11.4, 8.86), (11.4, 7.4)], "1 : N", None),
]


def box_height(entity):
    return HEADER_H + len(entity["rows"]) * ROW_H + PAD


def draw_entity(ax, key, ent):
    x, top, w = ent["x"], ent["top"], ent["w"]
    h = box_height(ent)
    bottom = top - h
    body_h = h - HEADER_H

    ax.add_patch(Rectangle((x, bottom), w, body_h, facecolor=BODY,
                           edgecolor=BORDER, linewidth=1.0, zorder=2))
    ax.add_patch(Rectangle((x, top - HEADER_H), w, HEADER_H, facecolor=HEADER,
                           edgecolor=HEADER, linewidth=1.0, zorder=3))
    ax.text(x + 0.12, top - HEADER_H / 2, ent["label"], color="white",
            fontsize=10.5, fontweight="bold", va="center", ha="left", zorder=4)

    for i, (name, typ, key) in enumerate(ent["rows"]):
        y = top - HEADER_H - PAD / 2 - (i + 0.5) * ROW_H
        ax.text(x + 0.12, y, name, color=TEXT, fontsize=8.2,
                va="center", ha="left", zorder=4)
        ax.text(x + w - 1.08, y, typ, color=MUTED, fontsize=6.8,
                va="center", ha="right", zorder=4)
        if key:
            color = KEY_COLORS[key.split(",")[0].replace("*", "")]
            ax.text(x + w - 0.10, y, key, color=color, fontsize=6.6,
                    fontweight="bold", va="center", ha="right", zorder=4)

    return bottom


def draw_link(ax, poly, label, label_pos=None):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    ax.plot(xs, ys, color=LINE, linewidth=1.4, zorder=1,
            solid_capstyle="round", solid_joinstyle="round")

    if label:
        if label_pos is None:
            # 取最长一段的中点，避免标签压在实体框上
            lengths = [((poly[i + 1][0] - poly[i][0]) ** 2 +
                        (poly[i + 1][1] - poly[i][1]) ** 2) for i in range(len(poly) - 1)]
            idx = max(range(len(lengths)), key=lengths.__getitem__)
            mx = (poly[idx][0] + poly[idx + 1][0]) / 2
            my = (poly[idx][1] + poly[idx + 1][1]) / 2
        else:
            mx, my = label_pos
        ax.text(mx, my, label, fontsize=7.2, color="#334155",
                ha="center", va="center", zorder=5,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="white",
                          edgecolor="none", alpha=0.92))


def main():
    fig, ax = plt.subplots(figsize=(14, 10.6))
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 13.8)
    ax.set_ylim(2.2, 10.6)
    ax.axis("off")

    ax.text(0.4, 10.42, "OJ 在线评测系统 · 实体关系图（V1 · 第 1 周）",
            fontsize=17, fontweight="bold", color=TEXT, ha="left", va="top")
    ax.text(0.4, 10.12,
            "第 1 周核心：账号、题目、测试点、提交；标签表为第 3 周“同标签推荐”预留",
            fontsize=9.2, color=MUTED, ha="left", va="top")

    bottoms = {}
    for key, ent in ENTITIES.items():
        bottoms[key] = draw_entity(ax, key, ent)

    for src, dst, poly, label, pos in LINKS:
        draw_link(ax, poly, label, pos)

    ax.text(0.4, 2.55,
            "PK 主键   FK 外键   UK 唯一约束（UK* 表示与 problem_id 联合唯一）      连线均为 1 : N",
            fontsize=8.4, color=MUTED, ha="left", va="bottom")
    ax.text(0.4, 2.32,
            "后续迁移：V2 班级/成员/作业，V3 错题/诊断/题解，V4 下架处理记录；均以本图主键为外键锚点。",
            fontsize=8.4, color=MUTED, ha="left", va="bottom")

    DOCS.mkdir(parents=True, exist_ok=True)
    png = DOCS / "er-v1.png"
    svg = DOCS / "er-v1.svg"
    fig.savefig(png, dpi=200, bbox_inches="tight", facecolor="white")
    fig.savefig(svg, bbox_inches="tight", facecolor="white")
    print(f"written: {png}")
    print(f"written: {svg}")


if __name__ == "__main__":
    main()
