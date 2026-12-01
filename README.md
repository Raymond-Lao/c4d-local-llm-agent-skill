# C4D 本地大模型 Agent 技能 —— SIAS 校园地图 Agent

EdUseed 挑战 **C4D 本地大模型 Agent 技能**（challenge_id: `ch-20260717031455-uzqs9k`）交付仓库。
全部推理在本地运行，不调用任何云端 API。

- 模型：`google/gemma-4-e4b`（Ollama 本地部署）
- 量化：`Q4_K_M`，模型文件 6.33 GB，参数约 7.9B
- 设备：联想 Legion R9000P / AMD Ryzen 9 8945HX / 32 GB / Windows 11 25H2
- 本地端口：`1235`（自动探测 1234 / 1235 / 8080 / 8000）
- 实测生成速度：48~59 tokens/s

## 交付物对应关系

| 要求（required_deliverables） | 本仓库位置 |
| --- | --- |
| `*Agent技能*` | [`李瑞翔_C4D_Agent技能/`](李瑞翔_C4D_Agent技能) —— 技能源码包（sias_agent.py / tools.py / benchmark.py / requirements.txt / README.md） |
| `*demo*` | `李瑞翔_C4D_demo_演示录屏.mp4` —— 110 秒实机演示录屏 |
| `*AI日志*` | `李瑞翔_C4D_AI日志.md` + `李瑞翔_C4D_模型输出日志.md` |
| `*AAR*` | `李瑞翔_C4D_AAR.md` —— 课后复盘（七维） |

## 目录结构

```
李瑞翔_C4D_Agent技能/     Agent 技能包（可独立安装运行，含自身 README）
李瑞翔_C4D_demo_演示录屏.mp4
李瑞翔_C4D_AI日志.md       多轮 AI 协作日志
李瑞翔_C4D_模型输出日志.md  本地 Gemma 4 原始输出记录
李瑞翔_C4D_AAR.md
李瑞翔_C4D_方案设计.md
李瑞翔_C4D_技术报告.md
李瑞翔_C4D_验证报告.md
李瑞翔_C4D_教学说明.md
李瑞翔_C4D_拿来说明.md
李瑞翔_C4D_map_gen.py      地图生成脚本（调用本地模型产出标记点）
李瑞翔_C4D_map.html        Level 2 生成结果（9 个标记）
李瑞翔_C4D_agent_map.html  Agent 会话生成结果（2 个标记）
李瑞翔_C4D_output_screenshots/  8 张运行/验证截图 + 说明
CHALLENGE.md               原挑战说明（对照用）
```

## 快速开始

```bash
pip install -r 李瑞翔_C4D_Agent技能/requirements.txt
ollama pull gemma4:e4b          # 或导入本地 GGUF
python 李瑞翔_C4D_Agent技能/sias_agent.py
```

技能提供 5 个工具：`get_weather`、`add_marker`、`remove_marker`、`list_markers`、`export_map`；
地图基于 Leaflet 1.9.4 渲染，标记点由本地 Gemma 4 通过函数调用生成，坐标为真实地理范围
（纬度 34.38~34.42，经度 113.70~113.76，中心约 34.40, 113.73，SIAS 郑州校区）。

## 说明

- 本仓库不含模型权重文件（6.33 GB），仅含代码、日志、报告与演示材料。
- 缺陷与未完成项已在 `李瑞翔_C4D_AAR.md` 中如实记录，未做美化。
