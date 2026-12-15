#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rubric_score.py — 课题评审 rubric 打分器（自评 / 他评通用）

用法：
  python3 rubric_score.py --list
  python3 rubric_score.py --rubric shenbaoshu_10 --scores "选题价值=1.2,选题创新=1.3,目标明确=0.9,内容具体=1.2,方法适切=0.8,逻辑严密=0.4,创新可行=0.4,成果明确=0.4,前期积累=0.8,条件保障=0.9"
  python3 rubric_score.py --rubric lixiang_100 --scores "选题价值性=26,方案可行性=34,成果创新性=25"
  python3 rubric_score.py --rubric zhongqi_6  --scores "研究方案执行=9,研究条件=13,研究过程=17,课题资料=17,阶段成果=13,研究效果=17"
  python3 rubric_score.py --rubric jieti_sichuan_100 --scores "选题价值=17,科学性=9,研究过程=25,研究结果=25,规范性=9"
  python3 rubric_score.py --tool xuanti_diag_25 --score 21
各维度不填时按 0 计并提示。输出总分、占比、缺项、等级。
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TH_PATH = os.path.join(HERE, "..", "references", "shared", "thresholds.json")


def load():
    with open(TH_PATH, encoding="utf-8") as f:
        return json.load(f)


def band_of(bands, value):
    for name, (lo, hi) in bands.items():
        if lo <= value <= hi:
            return name
    return "-"


def parse_scores(s):
    out = {}
    if not s:
        return out
    for part in s.replace("，", ",").split(","):
        if "=" not in part and ":" not in part:
            continue
        k, v = part.replace("=", ":").split(":", 1)
        try:
            out[k.strip()] = float(v.strip())
        except ValueError:
            pass
    return out


def score_rubric(T, name, scores):
    rub = T["rubrics"].get(name)
    if not rub:
        print("未知 rubric：", name)
        return 2
    dims = rub.get("dimensions") or {}
    total_max = sum(dims.values())
    got, missing, over = 0.0, [], []
    for k, mx in dims.items():
        v = scores.get(k)
        if v is None:
            missing.append(k)
            v = 0.0
        if v > mx:
            over.append(f"{k}({v}>{mx})")
        got += min(v, mx)
    pct = got / total_max if total_max else 0
    print(f"== {rub['label']} ==")
    print(f"总分：{got:.1f} / {total_max}（{pct:.0%}）")
    if missing:
        print("未打分（按 0 计）：", "、".join(missing))
    if over:
        print("超过该项满分的项：", "、".join(over))
    if name == "zhongqi_6":
        b = band_of(T["rubrics"]["grades_zhongqi"], got)
        print("等级：", b)
    if name == "shenbaoshu_10":
        print("说明：10 分制为自评尺，≥8 分视为可提交的参考线（对应 100 分制的 80）。")
    for k in rub.get("veto", []):
        print("一票否决项（须逐条确认）：", k)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--rubric", default=None)
    ap.add_argument("--scores", default=None)
    ap.add_argument("--tool", default=None)
    ap.add_argument("--score", type=float, default=None)
    a = ap.parse_args()
    T = load()
    if a.list:
        for k, v in T["rubrics"].items():
            if "dimensions" in v:
                print(f"{k}: {v['label']} -> " + ", ".join(f"{d}={m}" for d, m in v["dimensions"].items()))
            elif "items" in v:
                print(f"{k}: {v['label']} -> " + ", ".join(v["items"]))
        print("tools:", ", ".join(T["rubrics"]["tools"].keys()))
        return 0
    if a.tool:
        t = T["rubrics"]["tools"].get(a.tool)
        if not t:
            print("未知 tool：", a.tool); return 2
        if a.score is None:
            print("请给 --score"); return 2
        print(f"{a.tool}: {a.score} → {band_of(t['bands'], a.score)}")
        return 0
    if not a.rubric:
        ap.print_help(); return 2
    return score_rubric(T, a.rubric, parse_scores(a.scores))


if __name__ == "__main__":
    sys.exit(main())
