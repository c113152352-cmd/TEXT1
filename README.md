# TEXT1｜高雄市停車場查詢系統

選修課小型專題：使用 Python、Streamlit 與 Pandas 製作的高雄市停車場資料查詢工具。

[三版更新紀錄](CHANGELOG.md) · [DDD、UML 與驗收情境](docs/design.md) · [CI 執行紀錄](https://github.com/c113152352-cmd/TEXT1/actions)

## 功能

- 車位升降排序及一鍵重設，行政區留空可查全市。
- 在清單下方選取場地，由地址開啟 Google 地圖搜尋。資料只有容量，請另外確認是否開放。
- 展開行政區比較，下載含處所數、總容量、平均及占比的報表。

- 依處所名稱或地址搜尋停車場。
- 依行政區及小型車位範圍篩選資料。
- 顯示符合條件的處所數、車位總數與行政區數。
- 以長條圖比較各行政區的小型車位總數。
- 查看停車場清單，並下載目前篩選結果為 CSV。

## 資料來源

- 資料集名稱：停車場資訊
- 提供機關：高雄市政府交通局
- 用途：提供高雄市轄內各行政區停車場資訊。
- 官方資料集頁面：[高雄市政府資料開放平台－停車場資訊](https://data.kcg.gov.tw/DataSet/Detail/a35d8a8f-557f-4fc7-bf21-f5b2afa99f8c)
- 官方頁面標示下載格式：CSV、JSON。
- 系統使用欄位：行政區、臨時停車處所、可提供小型車停車位、地址（原始檔另含 Seq）。
- 本專案附帶 `parking_lots.csv`，是從使用者提供的下載檔複製而來；此檔案有 121 筆資料。資料會隨資料來源更新，請以官方平台及附帶檔案的實際內容為準。

## 啟動方式

請先安裝 Python 3.10 或 3.11。於本資料夾開啟終端機後執行：

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit 啟動後會在瀏覽器開啟本機頁面。停止程式可在終端機按 `Ctrl+C`。

## 專案檔案

- `app.py`：程式入口，啟動 Streamlit 畫面。
- `text1/data_loader.py`：讀取 CSV、檢查欄位並整理車位數。
- `text1/parking_service.py`：處理關鍵字、行政區、車位範圍篩選及行政區統計。
- `text1/ui.py`：顯示查詢條件、指標、圖表、清單與下載功能。
- `text1/__init__.py`：讓 Python 將 `text1` 識別為模組套件。
- `parking_lots.csv`：資料集 CSV 原始資料副本（UTF-8 with BOM）。
- `requirements.txt`：必要 Python 套件。
- `README.md`：專題說明及操作方式。

資料處理和查詢邏輯已從畫面拆開，方便之後分別修改或增加功能；目前仍維持精簡的 Python 套件結構，沒有額外資料庫或服務。

## 開發與展示

一般使用只需要上面的 Python 步驟。從根目錄執行 `python -m unittest discover -s tests -v`，涵蓋領域規則、AppTest 互動、地圖及報表。

若已安裝 Docker Desktop，執行 `docker compose up --build`，開啟 http://localhost:8501 。停止後執行 `docker compose down`。

展示元件時使用 Node.js 24，依序執行 `npm ci`、`npm run storybook`，開啟 http://localhost:6006 。選擇地點卡片，使用 Controls 調整文字，透過 Accessibility 面板檢視問題。Storybook 與 Python 共用 `text1/place.html`，各自填入範例或查詢資料。

GitHub Actions 會在推送與 PR 時執行 Python 測試、建置 Storybook 靜態檔和檢查 Docker 健康狀態。可在成功的工作流程頁下載 storybook 成品。

## v1.4.0 即時車位地圖

在專案根目錄執行 `python -m streamlit run app.py`。預設深色，可在右上角選單的 Settings → Theme 選擇淺色。若已啟動，請停止後重開以套用設定。

選「即時車位地圖」，選行政區、輸入場名或地址，勾選只顯示有空位的停車場。拖曳、縮放並指向圓點查看資訊。清單按空位排序，點「查看位置」開啟 Google 地圖。

資料取自[高雄市公有停車場服務資訊網](https://kpp.tbkc.gov.tw/ParkingLocation/ParkingLocation)的公開地圖請求 `POST /ParkingLocation/ParkingLotPost`，底圖由 CARTO 提供。需連網，無需申請金鑰。只列有有效座標及正小型車容量的場地。小型車空位為 0 表示已滿，負值、缺漏或超過容量顯示未提供，不納入空位加總。每分鐘重新查詢，可按立即更新。擷取時間不代表各場回報時間，請以現場為準。市府網站若變更介面，可能需要調整 `text1/live.py`。

原本的臨時停車 CSV 不含即時資訊，網路中斷時仍可切回使用。
