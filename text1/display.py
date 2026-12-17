"""查詢頁的外觀控制與固定零點的容量圖。"""
from html import escape

import streamlit as st


def theme_switch():
    # 沿用 Streamlit 1.65 的原生主題選項，讓地圖、表格與選單同步。
    st.html("""
    <div id="text1-theme" style="display:flex;align-items:center;gap:8px">
      <strong>外觀</strong>
      <button type="button" data-mode="Light">☀ 淺色</button>
      <button type="button" data-mode="Dark">☾ 深色</button>
      <span role="status"></span>
    </div>
    <style>
      #text1-theme button {font:inherit;color:inherit;background:transparent;
        border:1px solid currentColor;border-radius:9px;padding:5px 15px;cursor:pointer}
      #text1-theme button:hover {background:#15ad9930}
    </style>
    <script>
    {
      const panel = document.getElementById("text1-theme");
      panel.onclick = async event => {
        const mode = event.target.dataset.mode;
        if (!mode) return;
        const menu = document.querySelector('[data-testid="stMainMenuButton"]');
        const status = panel.querySelector('[role="status"]');
        status.textContent = "";
        if (menu?.getAttribute("aria-expanded") === "false") menu.click();
        for (let i = 0; i < 20; i++) {
          await new Promise(resolve => setTimeout(resolve, 25));
          const options = document.querySelectorAll('[data-testid="stThemeSwitcher"] button');
          const option = Array.from(options).find(el => el.textContent.includes(mode));
          if (option) {
            option.click();
            setTimeout(() => {
              document.querySelector('[data-testid="stMainMenuButton"][aria-expanded="true"]')?.click();
            }, 100);
            return;
          }
        }
        status.textContent = "請重新啟動服務並重新整理頁面。";
      };
    }
    </script>
    """, unsafe_allow_javascript=True)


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
