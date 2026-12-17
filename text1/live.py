"""高雄市公有停車場服務資訊網的公開地圖資料。"""
from datetime import datetime, timedelta, timezone
from math import isfinite

import requests
import streamlit as st
import pydeck as pdk

SOURCE = "https://kpp.tbkc.gov.tw/ParkingLocation/ParkingLocation"
ENDPOINT = "https://kpp.tbkc.gov.tw/ParkingLocation/ParkingLotPost"


def parse_lots(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get("parkingLots"), list):
        raise ValueError("資料格式變更")
    lots = []
    for item in payload["parkingLots"]:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        try:
            lat, lon = float(item["lat"]), float(item["lng"])
            capacity = int(item["volumnAuto"])
        except (TypeError, ValueError, KeyError):
            continue
        if not (22 < lat < 24 and 120 < lon < 121.2 and capacity > 0):
            continue
        try:
            free = int(str(item.get("smallcarVacancy")))
            if not 0 <= free <= capacity or int(item["leftspace"]) < 0:
                free = None
        except (TypeError, ValueError, KeyError):
            free = None
        status = "未提供" if free is None else ("已滿" if free == 0 else f"剩 {free} 位")
        lots.append(dict(name=item["name"], area=item.get("areaname") or "未分區",
                         address=item.get("location") or "未提供地址", lat=lat, lon=lon,
                         free=free, status=status, capacity=capacity,
                         color=[148, 163, 184] if free is None else
                               ([247, 117, 88] if free == 0 else [16, 185, 147])))
    if not lots:
        raise ValueError("沒有可用的停車場座標")
    return sorted(lots, key=lambda lot: lot["free"] if lot["free"] is not None else -1,
                  reverse=True)


@st.cache_data(ttl=60, show_spinner=False)
def fetch_lots():
    response = requests.post(ENDPOINT, timeout=(4, 10))
    response.raise_for_status()
    lots = parse_lots(response.json())
    return lots, datetime.now(timezone(timedelta(hours=8)))


def parking_map(lots, dark):
    view = pdk.data_utils.compute_view([[lot["lon"], lot["lat"]] for lot in lots],
                                       view_proportion=0.85) if len(lots) > 1 else None
    if view is None or not isfinite(view.zoom):
        view = pdk.ViewState(latitude=lots[0]["lat"], longitude=lots[0]["lon"], zoom=15)
    view.zoom = min(15, view.zoom)
    points = pdk.Layer("ScatterplotLayer", lots, id="parking", pickable=True,
                       get_position="[lon, lat]", get_fill_color="color",
                       radius_min_pixels=7, radius_max_pixels=14, get_radius=24,
                       stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=1)
    return pdk.Deck(layers=[points], initial_view_state=view, map_provider="carto",
                    map_style="dark" if dark else "light",
                    tooltip={"text": "{name} • {status}\n{area} {address}\n小型車容量 {capacity} 位"})


@st.fragment(run_every=60)
def show_live():
    if st.button("立即更新"):
        fetch_lots.clear()
    try:
        with st.spinner("讀取市府停車資訊…"):
            lots, fetched = fetch_lots()
    except (requests.RequestException, ValueError):
        st.warning("暫時無法取得市府資料，請稍後按「立即更新」，或改用臨時停車查詢。")
        st.link_button("開啟市府停車資訊網", SOURCE)
        return

    st.caption(f"臺灣時間 {fetched:%m/%d %H:%M:%S} 擷取 · 每分鐘重新查詢 · "
               f"[市府來源]({SOURCE}) 未提供各場回報時間，實際空位以現場為準。")
    left, right = st.columns(2)
    area = left.selectbox("行政區", ["全市"] + sorted({x["area"] for x in lots}))
    keyword = right.text_input("搜尋停車場或地址", placeholder="例如：美術館").strip().casefold()
    only_free = st.checkbox("只顯示有空位的停車場")
    results = [x for x in lots if (area == "全市" or area == x["area"])
               and keyword in (x["name"] + x["address"]).casefold()
               and (not only_free or x["free"])]
    if not results:
        st.info("查無符合的停車場，請調整篩選條件。")
        return

    a, b, c = st.columns(3)
    a.metric("符合條件", f"{len(results):,} 場")
    b.metric("已回報空位合計", f"{sum(x['free'] or 0 for x in results):,} 位")
    c.metric("未提供空位數", f"{sum(x['free'] is None for x in results)} 場")
    st.caption("🟢 有空位　🔴 已滿　⚪ 未提供　｜　拖曳或縮放地圖，指向圓點查看場名與空位。")
    st.pydeck_chart(parking_map(results, st.context.theme.type == "dark"), height=440)
    st.dataframe([{"停車場": x["name"], "小型車空位": x["status"], "容量": x["capacity"],
                   "行政區": x["area"], "地址": x["address"],
                   "地圖": f"https://www.google.com/maps/search/?api=1&query={x['lat']},{x['lon']}"}
                  for x in results], hide_index=True, width="stretch",
                 column_config={"地圖": st.column_config.LinkColumn(display_text="查看位置")})
