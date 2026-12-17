"""高雄市公有停車場服務資訊網的公開地圖資料。"""
from datetime import datetime, timedelta, timezone
from math import isfinite

import requests
import streamlit as st
import pydeck as pdk

from text1.nearby import alternatives, filter_lots, map_url

SOURCE = "https://kpp.tbkc.gov.tw/ParkingLocation/ParkingLocation"
ENDPOINT = "https://kpp.tbkc.gov.tw/ParkingLocation/ParkingLotPost"


TAIWAN = timezone(timedelta(hours=8))


def field(item, key, fallback="未提供"):
    value = item.get(key)
    return value.strip() if isinstance(value, str) and value.strip() else fallback


def parse_lots(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get("parkingLots"), list):
        raise ValueError("資料格式變更")
    lots = []
    seen = set()
    for item in payload["parkingLots"]:
        if not isinstance(item, dict) or not field(item, "name", ""):
            continue
        try:
            lat, lon = float(item["lat"]), float(item["lng"])
            capacity = int(str(item["volumnAuto"]))
        except (TypeError, ValueError, KeyError, OverflowError):
            continue
        if not (22 < lat < 24 and 120 < lon < 121.2 and 0 < capacity <= 2**31 - 1):
            continue
        try:
            free = int(str(item.get("smallcarVacancy")))
            if not 0 <= free <= capacity or int(str(item["leftspace"])) < 0:
                free = None
        except (TypeError, ValueError, KeyError, OverflowError):
            free = None
        status = "未提供" if free is None else ("已滿" if free == 0 else f"剩 {free} 位")
        name = field(item, "name")
        lot_id = field(item, "id", f"{name}|{lat}|{lon}")
        if lot_id in seen:
            continue
        seen.add(lot_id)
        area = field(item, "areaname", "未分區")
        address = field(item, "location", "未提供地址")
        full_address = address if area in address or area == "未分區" else area + address
        lots.append(dict(id=lot_id, name=name, area=area, full_address=full_address,
                         address=address, lat=lat, lon=lon,
                         hours=field(item, "businesshours"), fee=field(item, "chargeway"),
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
    return lots, datetime.now(TAIWAN)


def parking_map(lots):
    view = pdk.data_utils.compute_view([[lot["lon"], lot["lat"]] for lot in lots],
                                       view_proportion=0.85) if len(lots) > 1 else None
    if view is None or not isfinite(view.zoom):
        view = pdk.ViewState(latitude=lots[0]["lat"], longitude=lots[0]["lon"], zoom=15)
    view.zoom = min(15, view.zoom)
    markers = [{key: lot[key] for key in ("name", "full_address", "lat", "lon", "status", "capacity", "color")}
               for lot in lots]
    points = pdk.Layer("ScatterplotLayer", markers, id="parking", pickable=True,
                       get_position="[lon, lat]", get_fill_color="color",
                       radius_min_pixels=7, radius_max_pixels=14, get_radius=24,
                       stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=1)
    return pdk.Deck(layers=[points], initial_view_state=view, map_provider="carto",
                    map_style=None,
                    tooltip={"text": "{name} • {status}\n{full_address}\n小型車容量 {capacity} 位"})


def current_snapshot():
    """斷線時只保留本次連線最近五分鐘內的成功結果。"""
    try:
        with st.spinner("讀取市府停車資訊…"):
            snapshot = fetch_lots()
        st.session_state["last_snapshot"] = snapshot
        return snapshot, False
    except (requests.RequestException, ValueError):
        previous = st.session_state.get("last_snapshot")
        if previous and datetime.now(TAIWAN) - previous[1] < timedelta(minutes=5):
            st.warning(f"更新失敗。以下為 {previous[1]:%H:%M:%S} 的舊資料，暫停推薦附近空位。")
            return previous, True
        st.session_state.pop("last_snapshot", None)
        st.warning("目前無法取得近期資料。請按「立即更新」重試，或切換到臨時停車處所。")
        st.link_button("開啟市府停車資訊網", SOURCE)
        return None, True


def compare_lots(lots):
    lookup = {x["id"]: x for x in lots}
    ids = sorted(lookup, key=lambda key: (lookup[key]["area"], lookup[key]["name"], key))
    # 使用固定識別碼，避免空位排序變更時選錯場地。
    saved = st.session_state.get("watch", [])
    valid = [key for key in saved if key in lookup]
    if saved != valid:
        st.session_state["watch"] = valid
        st.info("部分場地已不在市府清單，已移出本次比較。")
    selected = st.multiselect(
        "收藏與比較（本次連線最多 3 場）", ids,
        format_func=lambda key: f'{lookup[key]["area"]} · {lookup[key]["name"]} ｜ {lookup[key]["address"]}',
        placeholder="輸入場名或地址，從全市選取", max_selections=3,
        key="watch", persist_state="session", select_all=False,
    )
    if selected:
        for column, key in zip(st.columns(len(selected)), selected):
            lot = lookup[key]
            with column.container(border=True):
                st.text(lot["name"])
                st.metric("小型車", lot["status"], help=f'總容量 {lot["capacity"]} 位')
                st.text(lot["full_address"])
                st.text("營業時間　" + lot["hours"])
                st.text("收費方式　" + lot["fee"])
                st.link_button("查看位置", map_url(lot), key="map_" + key)
    return selected


def nearby_panel(results, lots):
    lookup = {x["id"]: x for x in results}
    if st.session_state.get("origin") not in lookup:
        st.session_state.pop("origin", None)
    origin = st.selectbox(
        "以哪個停車場為中心？", list(lookup), index=None, key="origin",
        format_func=lambda key: f'{lookup[key]["name"]} ｜ {lookup[key]["full_address"]}',
        placeholder="從查詢結果選擇停車場", persist_state="session",
    )
    if origin not in lookup:
        return
    closest = alternatives(lookup[origin], lots)
    if not closest:
        st.info("兩公里內沒有其他回報有空位的場地。")
        return
    st.caption("從全市找出兩公里內最近的三個有空位場地。直線距離不含實際繞行路程。")
    st.dataframe([{"停車場": x["name"], "直線距離（公尺）": round(distance),
                   "空位": x["free"], "地址": x["full_address"], "地圖": map_url(x)}
                  for distance, x in closest], hide_index=True, width="stretch",
                 column_config={"地圖": st.column_config.LinkColumn(display_text="查看位置")})


def reset_live_filters():
    for key in ("live_area", "live_query", "available", "only_saved", "origin"):
        st.session_state.pop(key, None)


@st.fragment(run_every=60)
def show_live():
    with st.container(horizontal=True):
        if st.button("立即更新", icon=":material/refresh:"):
            fetch_lots.clear()
        st.button("清除地圖篩選", on_click=reset_live_filters)

    snapshot, stale = current_snapshot()
    if snapshot is None:
        return
    lots, fetched = snapshot
    st.caption(f"臺灣時間 {fetched:%m/%d %H:%M:%S} 擷取 · 每分鐘重新查詢 · "
               f"[市府來源]({SOURCE}) 未提供各場回報時間，實際空位以現場為準。")

    selected = compare_lots(lots)
    areas = ["全市"] + sorted({x["area"] for x in lots})
    if st.session_state.get("live_area") not in areas:
        st.session_state.pop("live_area", None)
    left, right = st.columns(2)
    area = left.selectbox("行政區", areas, key="live_area", persist_state="session")
    keyword = right.text_input("搜尋停車場或地址", placeholder="例如：美術館",
                               key="live_query", persist_state="session")
    only_free = left.checkbox("只顯示有空位的停車場", key="available", persist_state="session")
    if not selected:
        st.session_state.pop("only_saved", None)
    saved_only = right.checkbox("只看收藏", disabled=not selected,
                                key="only_saved", persist_state="session")
    results = filter_lots(lots, area, keyword, only_free, selected if saved_only else None)
    if not results:
        st.info("查無符合的停車場，請調整篩選條件。")
        return

    a, b, c = st.columns(3)
    a.metric("符合條件", f"{len(results):,} 場")
    reported = [x["free"] for x in results if x["free"] is not None]
    b.metric("已回報空位合計" if not stale else "上次回報空位",
             f"{sum(reported):,} 位" if reported else "未提供")
    c.metric("未提供空位數", f"{len(results) - len(reported)} 場")
    if not stale:
        nearby_panel(results, lots)
    st.caption("🟢 有空位　🔴 已滿　⚪ 未提供　｜　拖曳或縮放地圖，指向圓點查看場名與空位。")
    st.pydeck_chart(parking_map(results), height=440)
    st.dataframe([{"停車場": x["name"], "小型車空位": x["status"], "容量": x["capacity"],
                   "行政區": x["area"], "地址": x["address"], "地圖": map_url(x)}
                  for x in results], hide_index=True, width="stretch",
                 column_config={"地圖": st.column_config.LinkColumn(display_text="查看位置")})
