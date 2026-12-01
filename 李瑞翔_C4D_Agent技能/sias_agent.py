# -*- coding: utf-8 -*-
"""
sias_agent.py —— SIAS 本地 Agent 技能包 · 主程序
================================================
C4D 挑战 Level 3「完整 Agent 技能包」。

能力（对应 Level 3 扩展方向）：
  · 多轮对话 Agent   —— 用户在会话里不断增/删/改地图标记，Agent 记住当前状态
  · 多工具调用       —— get_weather / add_marker / remove_marker / list_markers / export_map
  · 多语言地图       —— 每个标记含中英文名称与简介
  · 结构化输出       —— 工具参数由模型以 JSON 生成

运行环境：本地 LM Studio（Bionic）的 OpenAI 兼容服务器。
  LM Studio 中：左侧「本地模型」→ 开启 Local Server（默认 http://localhost:1234/v1）。

用法：
  # 1) 离线自检（不需要模型服务器，验证工具层与地图渲染）
  python sias_agent.py --self-test
  # 2) 与本地模型多轮对话（交互式）
  python sias_agent.py
  # 3) 一次性指令
  python sias_agent.py --prompt "在新郑附近加一个'西亚斯图书馆'标记并导出地图"

依赖：pip install requests
"""

import argparse
import json
import sys

from tools import MarkerStore, TOOL_SPECS, dispatch

# LM Studio 的本地服务器默认端口是 1234；新版 Bionic 会自动分配端口
# （实测本机为 1235），因此这里支持自动探测，免去手动指定。
DEFAULT_BASE_URL = "http://localhost:1234/v1"
CANDIDATE_PORTS = (1234, 1235, 8080, 8000)
DEFAULT_MODEL = "google/gemma-4-e4b"
OUT_MAP = "李瑞翔_C4D_map.html"

SYSTEM_PROMPT = (
    "你是一个本地地图助手 Agent。用户会用中文提出与郑州西亚斯学院（SIAS University）"
    "及周边地点有关的需求。"
    "【地理基准，必须遵守】郑州西亚斯学院位于河南省新郑市，中心经纬度约为 纬度 34.40、经度 113.73"
    "（WGS-84）。你添加的任何标记，纬度必须落在 34.38~34.42、经度必须落在 113.70~113.76 之间；"
    "严禁使用其他城市或凭空编造的坐标。"
    "【工具规则】添加地点必须调用 add_marker，并给出中英文名称与简介（英文名用 SIAS 指代学校）；"
    "删除地点调用 remove_marker；查看现有标记调用 list_markers；"
    "导出地图调用 export_map（不要传文件名，输出路径由程序决定）；查天气调用 get_weather。"
    "回答用中文，简洁。"
)


# ------------------------------------------------------------
# 本地模型客户端（OpenAI 兼容）
# ------------------------------------------------------------
class LocalLLM:
    def __init__(self, base_url, model, timeout=180):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._session = None

    def _http(self):
        # 关键：本机回环地址必须绕过系统代理，否则请求会被代理拐走并返回 502。
        if self._session is None:
            import requests
            s = requests.Session()
            s.trust_env = False
            self._session = s
        return self._session

    def chat(self, messages, tools=None):
        payload = {"model": self.model, "messages": messages, "temperature": 0.2}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        r = self._http().post(self.base_url + "/chat/completions",
                              json=payload, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def ping(self):
        # 必须校验状态码：代理返回的 502 也是"有响应"，不能算连通。
        try:
            r = self._http().get(self.base_url + "/models", timeout=5)
            return r.status_code == 200
        except Exception:
            return False


# ------------------------------------------------------------
# Agent：多轮工具调用循环
# ------------------------------------------------------------
class SiasAgent:
    def __init__(self, llm, store=None, out_map=OUT_MAP, verbose=True):
        self.llm = llm
        self.store = store or MarkerStore()
        self.out_map = out_map
        self.verbose = verbose
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.trace = []          # 记录每一步工具调用（用于演示录屏/日志）

    def _log(self, *a):
        if self.verbose:
            print(*a)
            sys.stdout.flush()

    def step(self, user_text, max_rounds=6):
        """处理一轮用户输入，允许模型连续调用多个工具。"""
        self.messages.append({"role": "user", "content": user_text})
        for _ in range(max_rounds):
            resp = self.llm.chat(self.messages, tools=TOOL_SPECS)
            msg = resp["choices"][0]["message"]
            tool_calls = msg.get("tool_calls")

            if not tool_calls:
                content = msg.get("content") or ""
                self.messages.append({"role": "assistant", "content": content})
                return content

            self.messages.append(msg)   # 保留模型的 assistant 消息（含 tool_calls）
            for call in tool_calls:
                fn = call["function"]["name"]
                try:
                    args = json.loads(call["function"]["arguments"] or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = dispatch(fn, args, self.store, self.out_map)
                self.trace.append({"tool": fn, "args": args, "result": result})
                self._log("  [工具调用] %s(%s) -> %s" % (fn, json.dumps(args, ensure_ascii=False),
                                                         json.dumps(result, ensure_ascii=False)))
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": call.get("id", fn),
                    "content": json.dumps(result, ensure_ascii=False),
                })
        return "（已达到单轮工具调用上限）"


# ------------------------------------------------------------
# 离线自检：不依赖模型服务器，验证工具层 + 地图渲染
# ------------------------------------------------------------
SEED = [
    ("郑州西亚斯学院", "SIAS University", 34.400, 113.730, "本地模型生成的地点。", "A university in Xinzheng."),
    ("学校图书馆", "University Library", 34.406, 113.731, "学术资源与学习中心。", "Academic resources center."),
    ("中央食堂", "Central Cafeteria", 34.404, 113.729, "学生日常用餐场所。", "Main dining hall."),
    ("体育馆", "Sports Stadium", 34.403, 113.735, "体育活动与锻炼设施。", "Sports facility."),
    ("学生宿舍楼", "Student Dormitories", 34.405, 113.729, "在校学生住宿单元。", "On-campus housing."),
]


def self_test(out_map=OUT_MAP):
    print("== 离线自检：验证工具层 ==")
    store = MarkerStore()
    for zh, en, lat, lng, dz, de in SEED:
        print(" add_marker ->", store.add(zh, lat, lng, dz, en, de))
    print(" list_markers -> count =", len(store.as_list()))
    print(" remove_marker(中央食堂) ->", store.remove("中央食堂"))
    print(" add 同名更新 ->", store.add("学校图书馆", 34.4065, 113.7315, "更新后的简介。", "University Library", "Updated."))
    print(" 最终标记数 =", len(store.as_list()))
    print("== 验证地图渲染 ==")
    from tools import export_map
    print(" export_map ->", export_map(store, out_map))
    print("自检完成：工具层与地图渲染均正常。地图文件：", out_map)


# ------------------------------------------------------------
# 命令行
# ------------------------------------------------------------
def detect_base_url():
    """未显式指定 --base-url 时，自动探测本机常见的本地服务器端口。"""
    for port in CANDIDATE_PORTS:
        url = "http://localhost:%d/v1" % port
        if LocalLLM(url, DEFAULT_MODEL, timeout=5).ping():
            if port != CANDIDATE_PORTS[0]:
                print("（自动探测到本地服务器端口：%d）" % port)
            return url
    return DEFAULT_BASE_URL


def main():
    ap = argparse.ArgumentParser(description="SIAS 本地 Agent 技能包（C4D Level 3）")
    ap.add_argument("--base-url", default=None, help="本地模型 OpenAI 兼容地址（不给则自动探测端口）")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="模型名称")
    ap.add_argument("--prompt", default=None, help="单次指令（不给则进入交互模式）")
    ap.add_argument("--out", default=OUT_MAP, help="导出的地图 HTML 路径")
    ap.add_argument("--self-test", action="store_true", help="离线自检（不需要模型服务器）")
    args = ap.parse_args()

    if args.self_test:
        self_test(args.out)
        return

    base_url = args.base_url or detect_base_url()
    llm = LocalLLM(base_url, args.model)
    if not llm.ping():
        print("!! 无法连接本地模型服务器：%s" % base_url)
        print("   已尝试端口：%s" % "、".join(str(p) for p in CANDIDATE_PORTS))
        print("   请先在 LM Studio / Bionic 中开启「本地模型 API」服务器；或用 --self-test 做离线自检。")
        sys.exit(2)

    agent = SiasAgent(llm, out_map=args.out)
    print("已连接 %s（模型 %s）。输入需求，输入 exit 退出。" % (base_url, args.model))

    if args.prompt:
        print(">>", args.prompt)
        print(agent.step(args.prompt))
        return

    while True:
        try:
            text = input("\n你> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in ("exit", "quit", "q", ""):
            break
        print("Agent>", agent.step(text))


if __name__ == "__main__":
    main()
