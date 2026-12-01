# -*- coding: utf-8 -*-
"""
benchmark.py —— C4D Level 4「模型 / 量化对比」数据采集
=====================================================
在**本机**用同一组固定提示词，对指定的本地模型做一次可复现的测试，采集：
  · 首字/整体耗时（秒）
  · 生成 token 数（若服务端返回 usage）
  · 推理速度 tok/s
  · 结构化输出是否合法（JSON 可解析率）
  · 回答文本（供人工评估质量）

采集结果写入 `李瑞翔_C4D_模型对比数据.md`（追加，可按模型多次运行）。

用法（每种配置跑一次）：
  python benchmark.py --label "Gemma 4 E4B Q4_K_M"   --model google/gemma-4-e4b
  python benchmark.py --label "Gemma 4 E2B Q4_K_M"   --model google/gemma-4-e2b
  python benchmark.py --label "Gemma 4 E4B Q8_0"     --model google/gemma-4-e4b@q8

前置：LM Studio 中开启 Local Server（默认 http://localhost:1234/v1），并先载入对应模型。
依赖：pip install requests
"""

import argparse
import json
import time
import os

DEFAULT_BASE_URL = "http://localhost:1234/v1"
REPORT = "李瑞翔_C4D_模型对比数据.md"

# 固定测试集：3 个任务（对话 / 结构化输出 / Agent 式地点数据）
TASKS = [
    {
        "id": "T1-对话",
        "kind": "text",
        "prompt": "用 100 字介绍一下郑州西亚斯学院。",
    },
    {
        "id": "T2-结构化JSON",
        "kind": "json",
        "prompt": ("请只输出 JSON 数组，不要解释。列出郑州西亚斯学院（约 34.40,113.73）"
                   "周边 5 个地点，每个含 name_zh、latitude、longitude、description 四个字段。"),
    },
    {
        "id": "T3-Agent地点数据",
        "kind": "json",
        "prompt": ("你是地理助手。只输出 JSON 数组：郑州西亚斯学院校园内 5 个地点，"
                   "字段 name_zh / name_en / latitude / longitude / description。"),
    },
]


def call_model(base_url, model, prompt, timeout=300):
    import requests
    t0 = time.time()
    r = requests.post(base_url.rstrip("/") + "/chat/completions",
                      json={"model": model, "temperature": 0.2,
                            "messages": [{"role": "user", "content": prompt}]},
                      timeout=timeout)
    r.raise_for_status()
    dt = time.time() - t0
    data = r.json()
    text = data["choices"][0]["message"].get("content", "") or ""
    usage = data.get("usage") or {}
    ctok = usage.get("completion_tokens")
    return {"latency_s": dt, "tokens": ctok, "text": text}


def is_valid_json(text):
    s = text.strip()
    if s.startswith("```"):
        s = s.strip("`")
        s = s.split("\n", 1)[1] if "\n" in s else s
    i, j = s.find("["), s.rfind("]")
    if i != -1 and j != -1:
        s = s[i:j + 1]
    try:
        json.loads(s)
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser(description="本地模型 / 量化对比数据采集")
    ap.add_argument("--label", required=True, help="这次测试的配置名，如 'Gemma 4 E4B Q4_K_M'")
    ap.add_argument("--model", required=True, help="服务端模型名，如 google/gemma-4-e4b")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--report", default=REPORT)
    args = ap.parse_args()

    rows = []
    print("正在测试配置：%s（模型 %s）" % (args.label, args.model))
    for t in TASKS:
        print("  - %s ..." % t["id"], end="", flush=True)
        try:
            res = call_model(args.base_url, args.model, t["prompt"])
        except Exception as e:
            print(" 失败：%s" % e)
            rows.append({"task": t["id"], "ok": False, "error": str(e), "text": ""})
            continue
        speed = (res["tokens"] / res["latency_s"]) if res["tokens"] else None
        ok_json = is_valid_json(res["text"]) if t["kind"] == "json" else None
        rows.append({"task": t["id"], "latency": res["latency_s"], "tokens": res["tokens"],
                     "speed": speed, "json_ok": ok_json, "text": res["text"]})
        print(" 完成（%.1fs%s）" % (res["latency_s"],
              "，%.1f tok/s" % speed if speed else "，服务端未返回 token 数"))

    speeds = [r["speed"] for r in rows if r.get("speed")]
    avg_speed = sum(speeds) / len(speeds) if speeds else None
    json_rows = [r for r in rows if r.get("json_ok") is not None]
    json_rate = (sum(1 for r in json_rows if r["json_ok"]) / len(json_rows) * 100) if json_rows else None

    with open(args.report, "a", encoding="utf-8") as f:
        if not os.path.exists(args.report) or os.path.getsize(args.report) == 0:
            f.write("# C4D Level 4 · 模型 / 量化对比数据\n\n"
                    "> 本文件由 `benchmark.py` 在本机自动采集，同一测试集、同一提示词，结果可复现。\n\n")
        f.write("## 配置：%s\n\n" % args.label)
        f.write("| 指标 | 数值 |\n|---|---|\n")
        f.write("| 服务端模型名 | `%s` |\n" % args.model)
        f.write("| 平均推理速度 | %s |\n" % ("%.2f tok/s" % avg_speed if avg_speed else "服务端未返回 token 数"))
        f.write("| 结构化 JSON 合法率 | %s |\n" % ("%.0f%%" % json_rate if json_rate is not None else "n/a"))
        f.write("| 测试时间 | %s |\n\n" % time.strftime("%Y-%m-%d %H:%M"))
        f.write("| 任务 | 耗时(s) | token 数 | tok/s | JSON 合法 |\n|---|---|---|---|---|\n")
        for r in rows:
            if not r.get("ok", True) and "error" in r:
                f.write("| %s | - | - | - | 调用失败：%s |\n" % (r["task"], r["error"]))
            else:
                f.write("| %s | %.2f | %s | %s | %s |\n" % (
                    r["task"], r.get("latency", 0),
                    r.get("tokens") or "-",
                    ("%.2f" % r["speed"]) if r.get("speed") else "-",
                    ("✓" if r.get("json_ok") else "✗") if r.get("json_ok") is not None else "-"))
        f.write("\n<details><summary>各任务原始输出</summary>\n\n")
        for r in rows:
            f.write("**[%s]**\n\n```\n%s\n```\n\n" % (r["task"], r.get("text", "")))
        f.write("</details>\n\n---\n\n")

    print("\n数据已写入：%s" % args.report)
    if avg_speed:
        print("平均速度：%.2f tok/s；JSON 合法率：%s" % (avg_speed, json_rate))


if __name__ == "__main__":
    main()
