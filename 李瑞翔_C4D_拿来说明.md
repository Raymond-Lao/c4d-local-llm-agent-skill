# C4D 拿来说明 —— 用了哪些库 / 工具 / 参考资料

## 一、运行工具 / 平台

| 名称 | 用途 |
|---|---|
| LM Studio（新版界面 Bionic） | 本地大模型的图形化下载与运行 |
| Gemma 4 E4B（google/gemma-4-e4b，Q4_K_M） | 本地推理模型，支持原生 function calling |
| WorkBuddy | AI 协作助手：需求分析、代码撰写、文档整理（全过程见 AI 日志） |

## 二、代码库 / 依赖

| 依赖 | 说明 |
|---|---|
| Python 3.9+ | 运行 Agent 与地图生成脚本 |
| `requests` | 调用本地 LM Studio 的 OpenAI 兼容接口 |
| Leaflet.js 1.9.4（CDN: unpkg.com） | 前端交互式地图渲染（缩放、标记、弹窗） |
| 高德地图瓦片服务 | 默认底图（国内可直连） |
| OpenStreetMap 瓦片服务 | 备选底图（可在图层控件切换） |
| 标准库 `json` / `math` / `argparse` / `html` | 数据处理与 CLI |

> 说明：地图生成脚本 `map_gen.py`、`tools.py` 仅使用 Python 标准库，无需额外安装即可产出地图 HTML。

## 三、关键算法

| 算法 | 用途 | 出处 |
|---|---|---|
| WGS-84 → GCJ-02 坐标转换 | 让模型输出的 GPS 坐标对齐高德底图 | 公开的标准坐标转换算法（火星坐标），业界通用实现 |
| OpenAI 兼容 function calling 协议 | 让模型以 JSON 形式调用工具 | LM Studio 提供的 OpenAI 兼容接口规范 |

## 四、参考资料

| 资料 | 链接 |
|---|---|
| Ollama Gemma 4 模型页 | https://ollama.com/library/gemma4 |
| Gemma 4 官方博客 | https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/ |
| LM Studio 官网 | https://lmstudio.ai/ |
| Leaflet.js 文档 | https://leafletjs.com/ |
| 挑战资料包内文档 | CHALLENGE.md、rubric.json、C4D 补充说明.pdf |

## 五、边界与诚实声明

- `get_weather` 工具为**演示桩**，返回固定模拟数据并在返回值中标注 `simulated: true`，
  用于演示"多工具调用"能力；真实项目应替换为天气 API。其余工具均为真实逻辑。
- 地图上的地点数据**全部来自本地 Gemma 4 的输出**（见模型输出日志），未做手写补充；
  仅对坐标系做了一次 WGS-84 → GCJ-02 转换以便对齐底图。
- **演示录屏**（`李瑞翔_C4D_演示录屏.mp4`）由本人录制，内容为**同一次会话的两段连续录屏**
  （第一段 15:33 起：启动并连接本地服务器、交互式添加 2 个标记；
  第二段 15:37 起：继续同一会话，列出标记并导出地图）。两段之间未重启程序、未重开会话。
  为便于观看，仅做了三项**非内容性**处理：① 裁去窗口外的黑色桌面区域；
  ② 去除音轨（录屏时未开启麦克风，原音轨为纯静音，实测 -91 dB）；③ 转码压缩体积（227MB → 1.39MB）。
  **未做加速、未删除或改写任何命令行输出**；视频中每一次工具调用与导出结果均为程序实时打印的原始内容。
