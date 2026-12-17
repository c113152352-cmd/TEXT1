"""查詢頁的外觀控制與固定零點的容量圖。"""
from html import escape
from pathlib import Path

import streamlit as st


def theme_switch():
    st.html(Path(__file__).with_name("theme.html"), unsafe_allow_javascript=True, width="content")


def capacity_chart(totals):
    """所有長條共用零點與最大值，無平移或縮放行為。"""
    maximum = max(1, int(totals.max()))
    rows = []
    for district, spots in totals.items():
        width = 100 * max(0, int(spots)) / maximum
        rows.append(f"""
          <li><span>{escape(str(district))}</span>
            <div class="track"><div style="width:{width}%"></div></div>
            <strong>{spots:,}</strong></li>""")
    st.html("""
    <style>
      .capacity {padding:0!important;margin:0!important;list-style:none}
      .capacity li {display:grid;grid-template-columns:4em 1fr 4em;
        gap:10px;align-items:center;margin:0;padding:4px 0;font-size:15px}
      .capacity strong {text-align:right;font-variant-numeric:tabular-nums}
      .capacity .track {background:#8197ad28;border-radius:4px}
      .capacity .track div {height:13px;background:var(--st-primary-color,#129a88);border-radius:4px}
    </style>
    <ol class="capacity" aria-label="各行政區小型車位數，由多到少">
    """ + "".join(rows) + "</ol>")
