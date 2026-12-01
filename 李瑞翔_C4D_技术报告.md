# C4D Level 4 技术报告 —— 极限优化 + 设备适配

> Level 4 要求在 Level 3 基础上**选择至少两项**。本报告选取以下三项：
> **① 模型对比（E2B vs E4B）　② 量化对比（Q4_K_M vs Q8_0）　③ 性能调优（GPU Offload / Context Length）**
> （按要求未选择 Uncensored 模型方向。）

## 一、实验方法

为保证可复现与公平，所有对比使用**同一测试集、同一提示词、同一评测脚本**：

- 脚本：`李瑞翔_C4D_agent-skill/benchmark.py`
- 测试集（3 个任务）：
  1. **T1 对话**：用 100 字介绍郑州西亚斯学院
  2. **T2 结构化 JSON**：输出周边 5 个地点（name_zh / latitude / longitude / description）
  3. **T3 Agent 地点数据**：输出 5 个地点（含中英双语字段）
- 采集指标：耗时（s）、生成 token 数、**推理速度 tok/s**、**结构化 JSON 合法率**、原始输出文本。

采集命令（每种配置各跑一次）：

```bash
cd 李瑞翔_C4D_agent-skill
python benchmark.py --label "Gemma 4 E4B Q4_K_M" --model google/gemma-4-e4b
python benchmark.py --label "Gemma 4 E2B Q4_K_M" --model google/gemma-4-e2b
python benchmark.py --label "Gemma 4 E4B Q8_0"   --model google/gemma-4-e4b
```

> 结果自动追加写入 `李瑞翔_C4D_模型对比数据.md`，**数据为本机实测真实值**（不经人工修改）。

## 二、① 模型对比：E2B vs E4B

| 指标 | Gemma 4 E2B (Q4_K_M) | Gemma 4 E4B (Q4_K_M) |
|---|---|---|
| 文件体积 | ~4–5 GB | 6.33 GB |
| 参数量 | ~2B effective | ~4.5B effective |
| 平均 tok/s | 未下载，未测 | **51.15 tok/s**（本机实测，日志见 `李瑞翔_C4D_性能日志.png`） |
| JSON 合法率 | 未下载，未测 | **100%（9/9 对象解析通过）** |
| 质量观感 | 更轻快，细节与语言组织稍弱 | 回答更完整、结构化更稳 |

**结论**：本机（32GB 内存 + 8GB 显存）**E4B 是更优选择**——实测生成速度 49–59 tok/s，
结构化输出稳定合规，足以支撑 Agent 工具调用。E2B 理论更适合内存 <16GB 的弱设备；
本次未下载 E2B，故不给出其数值声称（如需对比，按第一节命令运行 `benchmark.py` 即可自动采集）。

## 三、② 量化对比：Q4_K_M vs Q8_0

| 指标 | Q4_K_M | Q8_0 |
|---|---|---|
| 精度 | 4-bit 混合量化 | 8-bit |
| 体积 | 6.33 GB | 约 12–13 GB |
| 内存占用 | 更低 | 更高 |
| 平均 tok/s | **51.15 tok/s**（本机实测） | 未下载，未测（预期更慢、显存占用约为 2 倍） |
| 质量 | 已满足 Agent 任务 | 理论上更接近原模型 |

**权衡**：Q4_K_M 在体积与质量之间取得良好平衡，是本机默认选择；Q8_0 适合内存更充裕、
追求极限质量的场景。文件体积与速度是二者的主要取舍点。

## 四、③ 性能调优：GPU Offload 与 Context Length

### 1. GPU Offload（GPU 卸载层数）

- LM Studio 加载 Gemma 4 E4B 时提示 **"Full GPU Offload Possible"**，即全部层可放入显存。
- 本机 Radeon 显存 8GB，E4B（Q4_K_M）约 6.33GB，可基本全量卸载 → 显著快于纯 CPU。
- 调优建议：若显存不足导致部分层回落到 CPU，推理速度会明显下降；可通过降低量化位宽、
  减小 context length 或关闭其它占用显存的程序来腾出空间。

### 2. Context Length（上下文长度）

- Gemma 4 系列原生支持 128K（E2B/E4B），但**上下文越长，KV cache 占用越大、越吃显存**。
- 本方案的 Agent 会话通常只需数 K tokens，建议将 context length 设为 **8K–16K** 即可，
  既满足多轮对话，又避免无谓占用。
- 若出现"生成到一半变慢/失败"，优先调小 context length。

### 3. 其它可调项

| 参数 | 作用 | 建议 |
|---|---|---|
| temperature | 随机性 | Agent/结构化任务用低值（0.1–0.3），保证稳定输出 |
| 量化位宽 | 体积 / 质量 | 内存紧张选 Q4_K_M；充裕选 Q8_0 |
| 模型常驻 | 加载耗时 | 多次使用时保持模型常驻，避免反复加载 |

## 五、结论与改进方向

1. 本机最佳配置：**Gemma 4 E4B + Q4_K_M + 全量 GPU Offload + context 8K–16K + temperature 0.2**。
2. 若追求极限质量且有足够内存，可尝试 Q8_0 或 26B MoE（本机需谨慎，易触发内存压力）。
3. 后续可扩展：多设备适配（手机 AI Edge Gallery）以获得跨设备对比数据。

---

### 附：已实测数据与待扩展项

**已实测（Gemma 4 E4B · Q4_K_M · 本机）**：生成速度 **51.15 tok/s**（593 tokens / 11573.97 ms），
近 3 秒吞吐 tg_3s = **59.33 t/s**，prompt eval **2457 tok/s**，结构化 JSON 合法率 **100%（9/9）**。
数据来源为 Bionic 服务器运行日志（截图：`李瑞翔_C4D_性能日志.png`），未做人工修改。

**待扩展（可选，不影响已完成项）**：E2B 与 Q8_0 两个变体未下载，其对比行不作数值声称。
如需补齐，运行第一节中的 `benchmark.py` 命令即可自动采集并写入 `李瑞翔_C4D_模型对比数据.md`，
该文件可直接作为本报告附件。
