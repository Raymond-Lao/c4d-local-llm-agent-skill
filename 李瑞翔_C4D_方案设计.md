# C4D 方案设计

## 一、目标

在**完全本地、不依赖任何云端 API** 的前提下，跑通开源大模型 Gemma 4，并让它作为 Agent
驱动一个「地图技能」：模型通过 function calling 生成/维护地点数据，最终产出可交互的网页地图。
追求三个 C4D 核心价值：**数据主权**（数据不出设备）、**零成本**（无 API 费用）、**离线可用**。

## 二、设备信息

| 项 | 值 |
|---|---|
| 主机名 | LAPTOP-JMNIUMTO |
| 型号 | 联想 Legion R9000P ADR10 |
| 处理器 | AMD Ryzen 9 8945HX |
| 显卡 | AMD Radeon Graphics（显存 8GB） |
| 内存 | 32.0 GB |
| 硬盘 | 954 GB（已用 660 GB） |
| 操作系统 | Windows 11 家庭版 25H2（26200.8246） |
| 运行工具 | LM Studio（新版界面 Bionic）**v1.1.4（内部版本 10）**，稳定版通道 |
| 本地推理端口 | `http://localhost:1235/v1`（OpenAI 兼容接口） |

## 三、模型选型与理由

| 候选 | 参数量 | 4-bit 最低内存 | 结论 |
|---|---|---|---|
| Gemma 4 E2B | ~2B | ~5 GB | 更轻，但能力偏弱，作为**对比基线** |
| **Gemma 4 E4B** | ~4.5B | ~5 GB | ✅ **选用**：官方推荐入门、适配普通笔记本、支持原生 function calling |
| Gemma 4 26B MoE | 26B total | ~18 GB | 内存吃紧、纯 CPU 推理慢，暂不选 |
| Gemma 4 31B Dense | 31B | ~20 GB | 超出本机舒适区，暂不选 |

**最终选用：Gemma 4 E4B，Q4_K_M 量化（文件 6.33 GB）**。理由：
1. 体积与内存占用适合 32GB 内存的消费级笔记本；
2. LM Studio 加载时提示 "Full GPU Offload Possible"，推理可接受；
3. 四款 Gemma 4 均支持原生函数调用、结构化 JSON 输出，满足 Agent 需要。

## 四、技术架构

```
        ┌──────────────────────── 本机（离线） ────────────────────────┐
        │                                                              │
用户 ──▶│  sias_agent.py（Agent 主循环）                                │
        │        │  system prompt + 对话历史（记忆）                     │
        │        ▼                                                     │
        │  LM Studio Local Server   ◀──▶  Gemma 4 E4B（本地推理）        │
        │        │  tools 声明（5 个工具）                              │
        │        │  返回 tool_calls（JSON）                             │
        │        ▼                                                     │
        │  tools.py ── MarkerStore（地图状态）                           │
        │        ├── get_weather / add_marker / remove_marker          │
        │        ├── list_markers / export_map                         │
        │        └── WGS-84 → GCJ-02 坐标转换                           │
        │        ▼                                                     │
        │  李瑞翔_C4D_map.html（Leaflet 交互式地图，高德底图）             │
        └──────────────────────────────────────────────────────────────┘
```

- **Agent 能力**：模型自主决定何时调用哪个工具；工具结果回填后模型继续推理（多步）。
- **记忆**：对话历史（messages）+ 地图状态（MarkerStore）共同构成 Agent 的上下文。
- **地图数据来源**：全部由本地模型生成，代码不做任何手写补充。

## 五、交付物对照

| CHALLENGE.md 要求 | 对应文件 |
|---|---|
| 方案设计.md | 本文件 |
| agent-skill/ | `李瑞翔_C4D_agent-skill/`（sias_agent.py / tools.py / benchmark.py / README.md） |
| map.html | `李瑞翔_C4D_map.html` |
| output_screenshots/ | **`李瑞翔_C4D_output_screenshots/`**（内含运行截图、SIAS 介绍截图、运行工具版本、设备信息、性能日志、工具调用关键帧、地图截图与弹窗截图共 8 张，逐张说明见该目录 README.md） |
| 验证报告.md | `李瑞翔_C4D_验证报告.md` |
| 教学说明.md | `李瑞翔_C4D_教学说明.md` |
| AI日志.md | `李瑞翔_C4D_AI日志.md` |
| 拿来说明.md | `李瑞翔_C4D_拿来说明.md` |
