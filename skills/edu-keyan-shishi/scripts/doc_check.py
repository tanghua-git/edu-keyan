#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
doc_check.py — 课题文本的确定性合规检查（PASS / WARN / FAIL）

用法：
  python3 doc_check.py --doc-type shenbaoshu --file 申报书.md
  python3 doc_check.py --doc-type kaiti --file 开题报告.md --huoye
  python3 doc_check.py --doc-type jieti --file 结题报告.md --name "……"
  python3 doc_check.py --list

doc-type: shenbaoshu | shenbaoshu_micro | fangan | kaiti | jieti | jieti_micro | huoye
检查项：字数 / 名称长度与禁用词 / 活页匿名 / 参考文献条数与近5年占比 / 结构关键词 / 目标-内容-成果粗略映射
退出码：0 = 无 FAIL；1 = 有 FAIL
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TH_PATH = os.path.join(HERE, "..", "references", "shared", "thresholds.json")


def load_thresholds():
    with open(TH_PATH, encoding="utf-8") as f:
        return json.load(f)


def cjk_count(text):
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def load_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


HEAD_RE = re.compile(r"^(#|（[一二三四五六七八九十]+）|\([一二三四五六七八九十]+\)|[一二三四五六七八九十]+、)")
ITEM_RE = re.compile(r"^(\d+[\.、\)]|（\d+）|\(\d+\)|[-*+]|·)\s*")


def _is_heading(s, keys):
    if s.startswith("#"):
        return any(k in s for k in keys)
    if len(s) <= 30 and any(k in s for k in keys) and not s.endswith(("。", "；", "：", "，")) and not s.startswith("|"):
        return True
    return False


def section_items(text, keys):
    """粗略：找到含 key 的标题（markdown # 或纯文本“（三）研究目标”），统计其下条目数。
    有编号/列表项时按项计；没有时按段落（>=15 个汉字）计。"""
    lines = text.splitlines()
    idx = None
    for i, ln in enumerate(lines):
        s = ln.strip()
        if _is_heading(s, keys):
            idx = i
            break
    if idx is None:
        return None
    items, paras = 0, 0
    for ln in lines[idx + 1:]:
        s = ln.strip()
        if not s:
            continue
        if s.startswith("#") or (HEAD_RE.match(s) and len(s) <= 30):
            break
        if ITEM_RE.match(s) and cjk_count(s) >= 4:
            items += 1
        elif cjk_count(s) >= 15 and not s.endswith("："):
            paras += 1
    return items if items else paras


def check_name(name, T):
    res = []
    n = len(re.sub(r"\s", "", name))
    if n > T["name"]["hard_max"]:
        res.append(("FAIL", "名称长度", f"{n} 字 > {T['name']['hard_max']}（最多 25 字）"))
    elif n > T["name"]["recommended_max"]:
        res.append(("WARN", "名称长度", f"{n} 字 > 建议值 {T['name']['recommended_max']} 字"))
    else:
        res.append(("PASS", "名称长度", f"{n} 字（建议 ≤{T['name']['recommended_max']}）"))
    bad = [w for w in T["forbidden_name_words"] if w in name]
    if bad:
        res.append(("FAIL", "名称禁用词", "、".join(bad)))
    else:
        res.append(("PASS", "名称禁用词", "无"))
    return res


def check_refs(text, T):
    res = []
    lines = text.splitlines()
    refs = []
    in_ref = False
    for ln in lines:
        s = ln.strip()
        if re.match(r"^#+\s*参考文献", s):
            in_ref = True
            continue
        if in_ref and s.startswith("#"):
            break
        if in_ref and s:
            refs.append(s)
    # 也支持没有“参考文献”标题时的编号条目（形如 [1] ...）
    if not refs:
        refs = [s for s in (l.strip() for l in lines) if re.match(r"^\[\d+\]", s)]
    n = len(refs)
    if n == 0:
        res.append(("WARN", "参考文献", "未识别到参考文献（若文档不需要请忽略）"))
        return res
    if n < T["reference"]["min_count"]:
        res.append(("WARN", "参考文献条数", f"{n} 条 < {T['reference']['min_count']}（若表格写明“限填 X 项”，以表格为准）"))
    else:
        res.append(("PASS", "参考文献条数", f"{n} 条"))
    years = []
    for r in refs:
        ys = re.findall(r"(?:19|20)\d{2}", r)
        years += [int(y) for y in ys]
    if years:
        recent = sum(1 for y in years if y >= 2021)
        ratio = recent / len(years)
        target = T["reference"]["recent5y_ratio"]
        if ratio >= target:
            res.append(("PASS", "近5年文献占比", f"{ratio:.0%}（≥{target:.0%}）"))
        else:
            res.append(("WARN", "近5年文献占比", f"{ratio:.0%} < {target:.0%}（按 2021 年及以后粗略统计）"))
    return res


def check_anonymity(text, T):
    hits = [w for w in T["anonymity_words"] if w in text]
    if hits:
        return [("FAIL", "活页匿名", "出现：" + "、".join(hits))]
    return [("PASS", "活页匿名", "未发现“我校/本单位”等字样（请再人工确认姓名、单位、自引）")]


def check_structure(text, doc_type):
    need = {
        "shenbaoshu": ["研究目标", "研究内容", "研究方法", "预期成果"],
        "shenbaoshu_micro": ["研究目标", "研究内容", "研究方法"],
        "fangan": ["研究目标", "研究内容", "研究方法"],
        "kaiti": ["研究目标", "研究内容", "研究措施", "预期成果"],
        "jieti": ["研究过程", "研究成果", "成效"],
        "jieti_micro": ["研究过程", "研究成果"],
        "huoye": ["选题", "研究内容", "研究方法"],
    }.get(doc_type, [])
    miss = [k for k in need if k not in text]
    if miss:
        return [("WARN", "结构关键词", "未出现：" + "、".join(miss))]
    return [("PASS", "结构关键词", "齐全：" + "、".join(need))]


def check_mapping(text):
    g = section_items(text, ["研究目标", "目标"])
    c = section_items(text, ["研究内容", "内容"])
    o = section_items(text, ["预期成果", "成果"])
    res = []
    if g is None or c is None:
        return [("WARN", "目标-内容映射", "未能定位“研究目标/研究内容”小节，请人工核对")]
    msg = f"目标 {g} 条 / 内容 {c} 条"
    if o is not None:
        msg += f" / 成果 {o} 条"
    if not (3 <= g <= 5):
        res.append(("WARN", "目标条数", msg + f"；建议目标 3—5 条"))
    elif c is not None and abs(g - c) > 1:
        res.append(("WARN", "目标-内容映射", msg + "；两者数量差距 >1，建议一一对应"))
    else:
        res.append(("PASS", "目标-内容映射", msg))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc-type", default=None)
    ap.add_argument("--file", default=None)
    ap.add_argument("--name", default=None)
    ap.add_argument("--huoye", action="store_true", help="按论证活页口径检查匿名")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    T = load_thresholds()
    if a.list:
        print("doc-type:", ", ".join(["shenbaoshu", "shenbaoshu_micro", "fangan", "kaiti", "jieti", "jieti_micro", "huoye"]))
        print("字数区间:", json.dumps(T["word_count"], ensure_ascii=False))
        return 0
    if not a.file or not a.doc_type:
        ap.print_help()
        return 2
    text = load_text(a.file)
    results = []
    wc = cjk_count(text)
    if a.doc_type == "huoye":
        lo, hi = 0, T["word_count"].get("huoye_max", 7000)
    else:
        wc_key = {"shenbaoshu": "shenbaoshu_plan", "jieti": "jieti_plan"}.get(a.doc_type, a.doc_type)
        lo, hi = T["word_count"].get(wc_key, [0, 10 ** 9])
    if wc < lo:
        results.append(("WARN", "字数", f"{wc} 字 < 建议下限 {lo}"))
    elif wc > hi:
        results.append(("WARN", "字数", f"{wc} 字 > 建议上限 {hi}"))
    else:
        results.append(("PASS", "字数", f"{wc} 字（建议 {lo}—{hi}）"))

    name = a.name
    if not name:
        m = re.search(r"^#\s+(.+)$", text, re.M)
        name = m.group(1).strip() if m else ""
    if name:
        results += check_name(name, T)
    results += check_structure(text, a.doc_type)
    results += check_mapping(text)
    results += check_refs(text, T)
    if a.huoye or a.doc_type == "huoye":
        results += check_anonymity(text, T)

    fails = [r for r in results if r[0] == "FAIL"]
    if a.json:
        print(json.dumps({"file": a.file, "doc_type": a.doc_type, "word_count": wc,
                          "results": [{"level": r[0], "item": r[1], "detail": r[2]} for r in results]},
                         ensure_ascii=False, indent=1))
    else:
        print(f"doc_check · {a.doc_type} · {a.file}")
        for lv, item, detail in results:
            print(f"[{lv}] {item}: {detail}")
        print(f"→ 结论：{'FAIL' if fails else 'PASS/WARN'}（FAIL {len(fails)} 项）")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
