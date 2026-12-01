# -*- coding: utf-8 -*-
"""
李瑞翔_C4D_map_gen.py
=====================
C4D 挑战 Level 2 交付：用本地 Gemma 4 E4B 生成的地点数据，渲染一张交互式地图。

数据来源：在 LM Studio（Bionic）中载入本地模型 google/gemma-4-e4b (Q4_K_M)，
用提示词要求模型以结构化 JSON 输出「郑州西亚斯学院及周边地点」。
本脚本读取该模型输出（见 data 变量），生成基于 Leaflet.js 的交互式 HTML 地图。

底图说明：默认使用「高德矢量地图」（国内可直连、不需梯子）。
高德底图为 GCJ-02 坐标系，而模型输出的经纬度为 WGS-84，
因此脚本内含标准 WGS-84 -> GCJ-02 转换，保证标记点与底图对齐。
另附 OpenStreetMap 图层供切换。

运行：python 李瑞翔_C4D_map_gen.py  ->  生成 李瑞翔_C4D_map.html
依赖：仅标准库（无需第三方包）。
"""

import json
import math
import html as html_mod

# --- 1. 模型输出数据（来自本地 Gemma 4 E4B 的结构化输出，原样保留，WGS-84）---
data = [
    {"name": "SIAS University", "name_zh": "郑州西亚斯学院", "latitude": 34.40, "longitude": 113.73, "description": "该校是位于河南新郑的一所综合性大学。"},
    {"name": "Main Gate", "name_zh": "主校门", "latitude": 34.405, "longitude": 113.728, "description": "进入校园的主要通道和标志点。"},
    {"name": "University Library", "name_zh": "学校图书馆", "latitude": 34.406, "longitude": 113.731, "description": "提供学术资源和学习环境的中心馆藏建筑。"},
    {"name": "Central Cafeteria", "name_zh": "中央食堂", "latitude": 34.404, "longitude": 113.729, "description": "学生日常用餐的主要场所，提供各类餐食。"},
    {"name": "Sports Stadium", "name_zh": "体育馆/运动场", "latitude": 34.403, "longitude": 113.735, "description": "用于举办体育活动和户外锻炼的设施。"},
    {"name": "Science Lab Building", "name_zh": "科学实验楼", "latitude": 34.407, "longitude": 113.726, "description": "存放各类专业实验室设备和教学实践的建筑。"},
    {"name": "Nearby Bus Stop", "name_zh": "附近公交站", "latitude": 34.402, "longitude": 113.725, "description": "为师生提供的便捷公共交通站点。"},
    {"name": "Local Commercial Area", "name_zh": "周边的商业区", "latitude": 34.398, "longitude": 113.733, "description": "校外与校园连接的购物和餐饮便利区域。"},
    {"name": "Student Dormitories", "name_zh": "学生宿舍楼", "latitude": 34.405, "longitude": 113.729, "description": "为在校学生提供的住宿居住单元。"},
]

MODEL_NAME = "Gemma 4 E4B (google/gemma-4-e4b, Q4_K_M, 本地 LM Studio / Bionic 运行)"
CENTER = [34.40, 113.73]


# --- 2. 标准 WGS-84 -> GCJ-02 转换（用于对齐高德底图）---
def wgs84_to_gcj02(lng, lat):
    a = 6378245.0
    ee = 0.00669342162296594323

    def transform_lat(x, y):
        ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
        ret += (160.0 * math.sin(y / 12.0 * math.pi) + 320 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
        return ret

    def transform_lng(x, y):
        ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
        ret += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
        return ret

    dlat = transform_lat(lng - 105.0, lat - 35.0)
    dlng = transform_lng(lng - 105.0, lat - 35.0)
    radlat = lat / 180.0 * math.pi
    magic = math.sin(radlat)
    magic = 1 - ee * magic * magic
    sqrtmagic = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((a * (1 - ee)) / (magic * sqrtmagic) * math.pi)
    dlng = (dlng * 180.0) / (a / sqrtmagic * math.cos(radlat) * math.pi)
    return lng + dlng, lat + dlat


TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>郑州西亚斯学院周边交互式地图 — 本地 Gemma 4 E4B 生成</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<style>
  html, body { margin:0; height:100%; font-family: "Microsoft YaHei", system-ui, sans-serif; }
  #map { height: 100%; width: 100%; }
  #panel {
    position: absolute; z-index: 1000; top: 12px; left: 12px; right: 12px;
    background: rgba(255,255,255,0.94); padding: 12px 16px; border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.2); max-width: 580px;
  }
  #panel h1 { font-size: 18px; margin: 0 0 6px; }
  #panel p { font-size: 13px; margin: 4px 0; color: #333; }
  .tag { display:inline-block; background:#2563eb; color:#fff; border-radius:6px; padding:1px 6px; font-size:12px; }
</style>
</head>
<body>
<div id="panel">
  <h1>郑州西亚斯学院周边交互式地图</h1>
  <p><span class="tag">本地生成</span> 数据由 <b>__MODEL__</b> 以结构化 JSON 输出，共 __N__ 个标记点。</p>
  <p>可缩放、可拖动；点击标记查看地点名称与简介。坐标已由 WGS-84 转换为 GCJ-02 以对齐底图。</p>
</div>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const markers = [
__MARKERS__
];
const map = L.map('map').setView([__LAT__, __LNG__], 16);

// 高德矢量底图（国内直连）
const amap = L.tileLayer('https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}', {
  subdomains: ['1','2','3','4'],
  maxZoom: 18,
  attribution: '&copy; 高德地图 GS(2023)1314号'
});
// OpenStreetMap 备选底图
const osm = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 19,
  attribution: '&copy; OpenStreetMap'
});
amap.addTo(map);
L.control.layers({'高德地图': amap, 'OpenStreetMap': osm}, null, {position:'topright'}).addTo(map);

markers.forEach(function (m) {
  L.marker([m.lat, m.lng]).addTo(map)
    .bindTooltip(m.name)
    .bindPopup('<b>' + m.name_zh + '</b><br>' + m.desc + '<br><small>' + m.name + '</small>');
});
</script>
</body>
</html>
"""


def build_html(data, model_name, center):
    markers_js = []
    for m in data:
        lng_gcj, lat_gcj = wgs84_to_gcj02(m["longitude"], m["latitude"])
        markers_js.append(
            "  {name: %s, name_zh: %s, lat: %.6f, lng: %.6f, desc: %s}"
            % (
                json.dumps(m["name"]),
                json.dumps(m["name_zh"]),
                lat_gcj,
                lng_gcj,
                json.dumps(m["description"]),
            )
        )
    lng_c, lat_c = wgs84_to_gcj02(center[1], center[0])

    out = TEMPLATE
    out = out.replace("__MODEL__", html_mod.escape(model_name))
    out = out.replace("__N__", str(len(data)))
    out = out.replace("__MARKERS__", ",\n".join(markers_js))
    out = out.replace("__LAT__", "%.6f" % lat_c)
    out = out.replace("__LNG__", "%.6f" % lng_c)
    return out


if __name__ == "__main__":
    out = build_html(data, MODEL_NAME, CENTER)
    with open("李瑞翔_C4D_map.html", "w", encoding="utf-8") as f:
        f.write(out)
    print("已生成 李瑞翔_C4D_map.html，标记点数量：", len(data))
    print("示例坐标转换：SIAS 34.40,113.73 ->", wgs84_to_gcj02(113.73, 34.40))