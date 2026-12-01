# -*- coding: utf-8 -*-
"""
tools.py —— SIAS 本地 Agent 技能包 · 工具层
==========================================
C4D 挑战 Level 3「完整 Agent 技能包」的组成部分。

本模块提供：
  1. 坐标系转换  wgs84_to_gcj02()      —— 对齐高德底图（GCJ-02）
  2. 标记存储    MarkerStore            —— Agent 多轮对话中被增/删/改/查的地图数据
  3. 工具函数    get_weather / add_marker / remove_marker / list_markers / export_map
  4. 工具协议    TOOL_SPECS + dispatch() —— OpenAI 兼容的 function calling 定义

诚实性说明：
  get_weather 为**演示桩**，返回固定模拟数据，并在返回值中显式标注 "simulated": true，
  真实项目可替换为任意天气 API。其余工具（增删标记、导出地图）均为真实生效逻辑。
"""

import json
import math

# ============================================================
# 1. 坐标系转换：WGS-84 -> GCJ-02（高德/腾讯底图坐标系）
# ============================================================
def wgs84_to_gcj02(lng, lat):
    """标准 WGS-84 经纬度转换为 GCJ-02，用于与高德底图对齐。"""
    a = 6378245.0
    ee = 0.00669342162296594323

    def _t_lat(x, y):
        ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
        ret += (160.0 * math.sin(y / 12.0 * math.pi) + 320 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
        return ret

    def _t_lng(x, y):
        ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
        ret += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
        return ret

    dlat = _t_lat(lng - 105.0, lat - 35.0)
    dlng = _t_lng(lng - 105.0, lat - 35.0)
    radlat = lat / 180.0 * math.pi
    magic = 1 - ee * math.sin(radlat) ** 2
    sqrtmagic = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((a * (1 - ee)) / (magic * sqrtmagic) * math.pi)
    dlng = (dlng * 180.0) / (a / sqrtmagic * math.cos(radlat) * math.pi)
    return lng + dlng, lat + dlat


# ============================================================
# 2. 标记存储：被 Agent 多轮增删改查的"地图状态"（即 Agent 的记忆）
# ============================================================
class MarkerStore:
    """保存当前地图上的地点标记。同名（name_zh）视为同一地点，执行更新。"""

    def __init__(self):
        self._markers = []

    def add(self, name_zh, latitude, longitude, description,
            name_en="", description_en=""):
        for m in self._markers:
            if m["name_zh"] == name_zh:
                m.update({
                    "latitude": latitude, "longitude": longitude,
                    "description": description,
                    "name_en": name_en or m.get("name_en", ""),
                    "description_en": description_en or m.get("description_en", ""),
                })
                return {"ok": True, "action": "updated", "name_zh": name_zh,
                        "count": len(self._markers)}
        self._markers.append({
            "name_zh": name_zh, "name_en": name_en,
            "latitude": latitude, "longitude": longitude,
            "description": description, "description_en": description_en,
        })
        return {"ok": True, "action": "added", "name_zh": name_zh,
                "count": len(self._markers)}

    def remove(self, name_zh):
        for m in self._markers:
            if m["name_zh"] == name_zh:
                self._markers.remove(m)
                return {"ok": True, "action": "removed", "name_zh": name_zh,
                        "count": len(self._markers)}
        return {"ok": False, "error": "未找到该地点", "name_zh": name_zh,
                "count": len(self._markers)}

    def as_list(self):
        return list(self._markers)

    def center(self):
        if not self._markers:
            return (34.40, 113.73)
        return (sum(m["latitude"] for m in self._markers) / len(self._markers),
                sum(m["longitude"] for m in self._markers) / len(self._markers))


# ============================================================
# 3. 工具函数
# ============================================================
def get_weather(city, city_en=""):
    """演示桩：返回固定模拟天气数据（simulated=true），真实项目替换为天气 API。"""
    table = {
        "新郑": {"condition": "多云", "condition_en": "Cloudy", "temp_c": 21, "wind": "东北风 2 级"},
        "郑州": {"condition": "晴", "condition_en": "Sunny", "temp_c": 23, "wind": "南风 3 级"},
    }
    info = table.get(city, {"condition": "晴", "condition_en": "Sunny", "temp_c": 22, "wind": "微风"})
    info = dict(info)
    info.update({"city": city, "city_en": city_en, "simulated": True})
    return info


def add_marker(store, name_zh, latitude, longitude, description,
               name_en="", description_en=""):
    return store.add(name_zh, float(latitude), float(longitude), description,
                     name_en, description_en)


def remove_marker(store, name_zh):
    return store.remove(name_zh)


def list_markers(store):
    return {"ok": True, "count": len(store.as_list()), "markers": store.as_list()}


def export_map(store, out_path="李瑞翔_C4D_map.html", title="郑州西亚斯学院周边交互式地图"):
    """把当前标记渲染为交互式（中英双语）Leaflet 地图并写入 HTML 文件。"""
    markers = store.as_list()
    rows = []
    for m in markers:
        lng, lat = wgs84_to_gcj02(m["longitude"], m["latitude"])
        rows.append(
            "  {name_zh: %s, name_en: %s, lat: %.6f, lng: %.6f, desc: %s, desc_en: %s}"
            % (json.dumps(m["name_zh"]), json.dumps(m.get("name_en", "")), lat, lng,
               json.dumps(m["description"]), json.dumps(m.get("description_en", "")))
        )
    c_lng, c_lat = wgs84_to_gcj02(*store.center()[::-1])
    html = _HTML_TEMPLATE
    html = html.replace("__TITLE__", title)
    html = html.replace("__N__", str(len(markers)))
    html = html.replace("__MARKERS__", ",\n".join(rows) if rows else "")
    html = html.replace("__LAT__", "%.6f" % c_lat)
    html = html.replace("__LNG__", "%.6f" % c_lng)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return {"ok": True, "action": "export_map", "path": out_path, "count": len(markers)}


# ============================================================
# 4. 工具协议（OpenAI 兼容 function calling 定义）
# ============================================================
TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询某个城市的天气（演示桩，返回模拟数据）",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市中文名，如 新郑"},
                    "city_en": {"type": "string", "description": "城市英文名，可选"},
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_marker",
            "description": "在地图上添加或更新一个地点标记",
            "parameters": {
                "type": "object",
                "properties": {
                    "name_zh": {"type": "string"},
                    "name_en": {"type": "string"},
                    "latitude": {"type": "number"},
                    "longitude": {"type": "number"},
                    "description": {"type": "string", "description": "中文简介"},
                    "description_en": {"type": "string", "description": "英文简介"},
                },
                "required": ["name_zh", "latitude", "longitude", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remove_marker",
            "description": "删除地图上某个已存在的标记（按中文名）",
            "parameters": {
                "type": "object",
                "properties": {"name_zh": {"type": "string"}},
                "required": ["name_zh"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_markers",
            "description": "列出当前地图上的全部标记",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "export_map",
            "description": "把当前地图导出为可交互的 HTML 文件（输出文件名由程序指定，无需传参）",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def dispatch(name, args, store, out_path="李瑞翔_C4D_map.html"):
    """把模型的 function call 分发到具体工具函数。"""
    args = args or {}
    if name == "get_weather":
        return get_weather(args.get("city", ""), args.get("city_en", ""))
    if name == "add_marker":
        return add_marker(store, args.get("name_zh"), args.get("latitude"),
                          args.get("longitude"), args.get("description", ""),
                          args.get("name_en", ""), args.get("description_en", ""))
    if name == "remove_marker":
        return remove_marker(store, args.get("name_zh"))
    if name == "list_markers":
        return list_markers(store)
    if name == "export_map":
        # 输出路径由程序（--out）决定，不采纳模型自拟的文件名，避免文件散落到意料之外的位置。
        return export_map(store, out_path)
    return {"ok": False, "error": "unknown tool: %s" % name}


_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__TITLE__</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<style>
  html, body { margin:0; height:100%; font-family: "Microsoft YaHei", system-ui, sans-serif; }
  #map { height: 100%; width: 100%; }
  #panel { position:absolute; z-index:1000; top:12px; left:12px; right:12px;
    background:rgba(255,255,255,0.94); padding:12px 16px; border-radius:10px;
    box-shadow:0 2px 10px rgba(0,0,0,0.2); max-width:580px; }
  #panel h1 { font-size:18px; margin:0 0 6px; }
  #panel p { font-size:13px; margin:4px 0; color:#333; }
</style>
</head>
<body>
<div id="panel">
  <h1>__TITLE__</h1>
  <p>由本地大模型 Agent 通过工具调用（function calling）生成，共 __N__ 个标记点。</p>
  <p>Bilingual labels · 可缩放 / 可拖动 / 点击标记查看中英文信息。</p>
</div>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const markers = [
__MARKERS__
];
const map = L.map('map').setView([__LAT__, __LNG__], 16);
const amap = L.tileLayer('https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}', {
  subdomains:['1','2','3','4'], maxZoom:18, attribution:'&copy; 高德地图 GS(2023)1314号'});
const osm = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom:19, attribution:'&copy; OpenStreetMap'});
amap.addTo(map);
L.control.layers({'高德地图': amap, 'OpenStreetMap': osm}, null, {position:'topright'}).addTo(map);
markers.forEach(function (m) {
  L.marker([m.lat, m.lng]).addTo(map)
    .bindTooltip(m.name_zh + ' / ' + m.name_en)
    .bindPopup('<b>' + m.name_zh + '</b> <i>' + (m.name_en || '') + '</i><br>' +
               m.desc + '<br><small>' + (m.desc_en || '') + '</small>');
});
</script>
</body>
</html>
"""
