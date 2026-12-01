# C4D 挑战 Level 2 —— 模型输出日志

本日志记录「用本地 Gemma 4 生成结构化地点数据 → 渲染交互式地图」全过程，
证明地图上的地点数据确实由**本地模型**生成，而非手写。

## 一、运行环境

| 项 | 值 |
|---|---|
| 模型 | Gemma 4 E4B（google/gemma-4-e4b） |
| 量化 | Q4_K_M（6.33GB） |
| 运行工具 | LM Studio（Bionic），本地离线推理 |
| 设备 | 联想 Legion R9000P / AMD 锐龙 9 8945HX / 32GB 内存 / Win11 25H2 |

## 二、给模型的提示词（用户输入，本地模型）

```
请只输出一个 JSON 数组，不要任何解释、不要 markdown 代码块符号。列出郑州西亚斯学院（SIAS University，位于河南新郑，中心经纬度约 34.40, 113.73）及周边 8 个有意义的地点（如校门、图书馆、食堂、体育馆、附近景点等）。每个元素必须包含以下字段：
- name（英文地名）
- name_zh（中文地名）
- latitude（数字，纬度）
- longitude（数字，经度）
- description（一句话中文简介）
格式示例：[{"name":"...","name_zh":"...","latitude":34.40,"longitude":113.73,"description":"..."}]
```

## 三、模型原始输出（Gemma 4 E4B 结构化 JSON）

```json
[{"name":"SIAS University","name_zh":"郑州西亚斯学院","latitude":34.40,"longitude":113.73,"description":"该校是位于河南新郑的一所综合性大学。"},{"name":"Main Gate","name_zh":"主校门","latitude":34.405,"longitude":113.728,"description":"进入校园的主要通道和标志点。"},{"name":"University Library","name_zh":"学校图书馆","latitude":34.406,"longitude":113.731,"description":"提供学术资源和学习环境的中心馆藏建筑。"},{"name":"Central Cafeteria","name_zh":"中央食堂","latitude":34.404,"longitude":113.729,"description":"学生日常用餐的主要场所，提供各类餐食。"},{"name":"Sports Stadium","name_zh":"体育馆/运动场","latitude":34.403,"longitude":113.735,"description":"用于举办体育活动和户外锻炼的设施。"},{"name":"Science Lab Building","name_zh":"科学实验楼","latitude":34.407,"longitude":113.726,"description":"存放各类专业实验室设备和教学实践的建筑。"},{"name":"Nearby Bus Stop","name_zh":"附近公交站","latitude":34.402,"longitude":113.725,"description":"为师生提供的便捷公共交通站点。"},{"name":"Local Commercial Area","name_zh":"周边的商业区","latitude":34.398,"longitude":113.733,"description":"校外与校园连接的购物和餐饮便利区域。"},{"name":"Student Dormitories","name_zh":"学生宿舍楼","latitude":34.405,"longitude":113.729,"description":"为在校学生提供的住宿居住单元。"}]
```

## 四、生成地图

- 用脚本 `李瑞翔_C4D_map_gen.py` 读取上述 JSON，生成交互式地图 `李瑞翔_C4D_map.html`（Leaflet.js，可缩放/可点击标记，含名称+描述+坐标）。
- 脚本仅用 Python 标准库，地点数据全部来自上方模型输出，未做任何手写补充。

## 五、验证要点

- 标记点数量：9（≥5，含西亚斯学院本体），每个点均有 name / name_zh / 经纬度 / 描述。
- 交互性：可拖动缩放，点击标记弹出名称与简介。
- 数据溯源：全部字段可对照第三节的模型原始输出。

## 六、底图与坐标系说明

- 默认底图为**高德矢量地图**（`webrd0{s}.is.autonavi.com`），国内可直连、无需梯子；右上角图层控件可切换到 OpenStreetMap。
- 模型输出的经纬度为 **WGS-84** 坐标系，而高德底图使用 **GCJ-02** 坐标系。因此脚本 `map_gen.py` 内置了标准的 WGS-84 → GCJ-02 转换函数 `wgs84_to_gcj02()`，对模型给出的坐标做了一次坐标系转换，以保证标记点与底图对齐。
  - 示例：西亚斯学院 `34.40, 113.73`（WGS-84）→ `34.398707, 113.736150`（GCJ-02）。
- 该转换仅改变坐标系表达，**不修改模型原始输出的任何地点信息**；第三节的原始 JSON 保持模型输出一字未改。