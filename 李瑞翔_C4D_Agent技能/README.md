# SIAS 本地大模型 Agent 技能包

C4D 挑战 · Level 3「完整 Agent 技能包」交付物。

用**本地运行**的开源模型（Gemma 4，LM Studio / Bionic）驱动一个真正会调用工具的 Agent：
它能通过 function calling 增/删/改地图标记、查询天气、导出交互式（中英双语）地图。

## 能力清单

| 能力 | 说明 |
|---|---|
| 多轮对话 Agent | 会话中持续增/删/改地图标记，Agent 记住当前地图状态 |
| 多工具调用 | `get_weather` / `add_marker` / `remove_marker` / `list_markers` / `export_map` |
| 结构化输出 | 工具参数由模型以 JSON 生成，非手写 |
| 多语言地图 | 每个标记含中英文名称与简介 |

## 目录结构

```
李瑞翔_C4D_agent-skill/
├── sias_agent.py      # 主程序：多轮 function calling 循环 + 交互式会话
├── tools.py           # 工具层：坐标转换 / 标记存储 / 5 个工具 / 地图渲染
├── benchmark.py       # Level 4：模型与量化对比数据采集
├── requirements.txt   # 仅需 requests
└── README.md          # 本说明
```

## 环境要求

- Python 3.9+ 与 `requests`
- 本地已安装 LM Studio（新版界面 Bionic），并下载了 Gemma 4（建议 **E4B**）
- **开启本地服务器**：Bionic →「设置」→「本地模型 API」→ 打开右上角「本地 API 服务器」开关。
  端口**不一定**是 1234（新版 Bionic 会自动分配，本机实测为 **1235**）。
  脚本会自动探测 `1234 / 1235 / 8080 / 8000`，连上后会打印实际地址，无需手动指定。

## 安装

```bash
pip install -r requirements.txt
```

## 运行

**① 离线自检**（不需要模型服务器；验证工具层与地图渲染是否正常）

```bash
python sias_agent.py --self-test
```

**② 与本地模型对话**（Agent 真实调用工具）

```bash
python sias_agent.py
# 你> 在西亚斯学院附近加一个"西亚斯图书馆"标记
# 你> 再给我查一下新郑的天气
# 你> 把当前地图导出成 HTML
```

**③ 一次性指令**

```bash
python sias_agent.py --prompt "添加 3 个西亚斯周边地点并导出地图"
```

指定自定义模型或地址：

```bash
python sias_agent.py --base-url http://localhost:1234/v1 --model google/gemma-4-e4b
```

## 复现要点

1. 装好 LM Studio 并下载 Gemma 4 E4B；
2. 开启「本地模型 API」服务器，记下它显示的端口（脚本会自动探测，无需手填）；
3. `pip install requests`；
4. 运行 `python sias_agent.py --self-test` 确认工具链正常；
5. 运行 `python sias_agent.py`，按上面的示例提问；
6. 说「导出地图」，会生成 `李瑞翔_C4D_map.html`，双击即可在浏览器中查看交互式地图。

## 演示录屏

交付物 **`李瑞翔_C4D_演示录屏.mp4`**（110 秒）记录了同一次会话的连续实操：
启动并自动探测端口 → 连接 `google/gemma-4-e4b` → 模型自主调用 `add_marker`×2 →
`list_markers` → `export_map` → 导出成功。屏幕上每一次 `[工具调用]` 都是模型自己发起的。
录屏仅做黑边裁剪与体积压缩，未加速、未删改任何输出内容。
该次运行实际生成的地图为 **`李瑞翔_C4D_agent_map.html`**（2 个标记点）。

## 说明与边界

- `get_weather` 是**演示桩**，返回固定模拟数据（返回值中 `simulated: true` 标注）。
  真实项目可替换为任意天气 API，其余工具均为真实生效逻辑。
- 地图默认使用**高德矢量底图**（国内直连、无需梯子）；模型输出的经纬度为 WGS-84，
  代码内置标准 **WGS-84 → GCJ-02** 转换以对齐高德底图，右上角可切换 OpenStreetMap。
- 所有推理都在本机完成，数据不出设备。
- 访问本机回环地址时强制绕过系统代理（`requests.Session.trust_env = False`）：
  否则系统代理会把 `localhost` 请求转走，服务器返回 `502 Bad Gateway`。
- `export_map` 的输出路径由程序（`--out`）决定，不采纳模型自拟的文件名，避免文件散落。
- 已在模型系统提示词中固定地理基准（西亚斯中心约 34.40, 113.73），
  并把坐标约束在 34.38~34.42 / 113.70~113.76 内，防止模型编造出其他城市的坐标。
- 实测环境：联想 Legion R9000P（AMD Ryzen 9 8945HX / 32GB / Windows 11 25H2），
  Gemma 4 E4B 生成速度约 **48~59 tokens/s**。
