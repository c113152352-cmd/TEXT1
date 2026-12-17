"""Streamlit 畫面與互動控制。"""

from pathlib import Path

import streamlit as st

from text1.display import capacity_chart, theme_switch
from text1.live import show_live
from text1.location import place_card
from text1.domain import CapacityRange
from text1.data_loader import load_parking_data
from text1.parking_service import (
    DISPLAY_COLUMNS,
    DISTRICT_COLUMN,
    SPOTS_COLUMN,
    filter_parking_data,
    get_district_capacity,
    district_report,
)


DATA_FILE = Path(__file__).resolve().parent.parent / "parking_lots.csv"
DATASET_URL = "https://data.kcg.gov.tw/DataSet/Detail/a35d8a8f-557f-4fc7-bf21-f5b2afa99f8c"


@st.cache_data
def _get_parking_data(file_path: Path, modified_ns: int):
    return load_parking_data(file_path)


def run_app() -> None:
    """建立 Streamlit 查詢頁面。"""
    st.set_page_config(page_title="TEXT1｜高雄停車場查詢", page_icon="🅿️", layout="wide")
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.title("高雄市停車場查詢", width="content")
        theme_switch()
    mode = st.segmented_control("查詢模式", ["臨時停車處所", "即時車位地圖"],
                                default="臨時停車處所", selection_mode="single", required=True)
    if mode == "即時車位地圖":
        show_live()
        return
    st.caption("臨時停車處所使用獨立的市府清單。一般停車場空位請切換到「即時車位地圖」。")

    if not DATA_FILE.exists():
        st.error("找不到 parking_lots.csv，請將資料檔放在 app.py 同一個資料夾。")
        st.stop()

    try:
        data = _get_parking_data(DATA_FILE, DATA_FILE.stat().st_mtime_ns)
    except (OSError, ValueError) as error:
        st.error(f"讀取資料時發生問題：{error}")
        st.stop()

    with st.sidebar:
        st.header("查詢條件")
        if st.button("重設查詢"):
            for key in ("keyword", "areas", "limits", "order"):
                st.session_state.pop(key, None)
        keyword = st.text_input("處所或地址", placeholder="例如：岡山國中", key="keyword", persist_state="session")
        districts = sorted(data[DISTRICT_COLUMN].dropna().unique())
        selected_districts = st.multiselect("行政區（留空搜尋全市）", districts, key="areas", persist_state="session")
        maximum = max(1, int(data[SPOTS_COLUMN].max()))
        limits = st.slider("小型車位數", 0, maximum, (0, maximum), key="limits", persist_state="session")
        order = st.radio("車位排序", ["原始順序", "由多到少", "由少到多"], key="order", persist_state="session")

    filtered = filter_parking_data(
        data, keyword, selected_districts or None, CapacityRange(*limits), order
    )

    left, middle, right = st.columns(3)
    left.metric("符合條件的停車處所", f"{len(filtered)} 處")
    middle.metric("符合條件的車位總數", f"{filtered[SPOTS_COLUMN].sum():,} 個")
    right.metric("涵蓋行政區", f"{filtered[DISTRICT_COLUMN].nunique()} 區")

    st.caption("資料列出臨時停車容量，無即時剩餘車位或開放狀態。")
    st.subheader("各行政區小型車位總數")
    if filtered.empty:
        st.info("沒有符合條件的資料，請調整左側篩選條件。")
        return
    capacity_chart(get_district_capacity(filtered))
    with st.expander("比較行政區與下載報表"):
        report = district_report(filtered)
        st.caption("占比以本次查詢的車位總數為分母，四捨五入至小數點後兩位。")
        st.dataframe(report, hide_index=True, width="stretch")
        st.download_button("下載行政區報表", report.to_csv(index=False, encoding="utf-8-sig"),
                           "districts.csv", "text/csv")

    st.subheader("停車處所清單")
    st.dataframe(filtered[DISPLAY_COLUMNS], width="stretch", hide_index=True)
    st.download_button(
        "下載目前篩選結果（CSV）",
        data=filtered[DISPLAY_COLUMNS].to_csv(index=False, encoding="utf-8-sig"),
        file_name="kaohsiung_parking_filtered.csv",
        mime="text/csv",
    )

    st.subheader("查找位置")
    labels = {index: f"{area} · {name} ｜ {address}" for index, area, name, _, address
              in filtered[DISPLAY_COLUMNS].itertuples(name=None)}
    choice = st.selectbox("選擇停車處所", list(labels), format_func=labels.__getitem__)
    area, name, spots, address = filtered.loc[choice, DISPLAY_COLUMNS]
    st.html(place_card(area, name, address, spots))
    st.caption("依公開地址搜尋，請核對地圖結果。車位數是資料所列容量，非即時空位。")

    with st.expander("資料來源與欄位說明"):
        st.markdown(
            f"資料集：**停車場資訊**（高雄市政府交通局）  \n"
            f"來源：[高雄市政府資料開放平台]({DATASET_URL})"
        )
        st.write(
            "資料提供高雄市各行政區停車場資訊；本系統使用行政區、臨時停車處所、"
            "可提供小型車停車位及地址欄位。"
        )
        st.caption(f"目前資料檔共 {len(data)} 筆；資料內容以專案附帶的下載檔為準。")
