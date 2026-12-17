# TEXT1 v2.0 需求與驗收規格

## 使用者故事與驗收條件

| 編號 | 使用者故事 | 通過條件 |
| --- | --- | --- |
| US-01 | 作為夜間使用者，我想一次點擊就切換外觀，保留手上的搜尋。 | 滑鼠或空白鍵可切換。連點後沒有殘留選單，按鈕狀態符合頁面配色。切換模式再切回，搜尋仍在。 |
| US-02 | 作為駕駛，我想並排查看候選停車場的空位和費率。 | 最多選三個場地，可移除、只看收藏和清除篩選。重新排序不改變收藏對象，市府移除場地時提示。 |
| US-03 | 作為駕駛，我想在原定場地已滿時找到鄰近選項。 | 排除原場、未知與零空位。僅列直線距離不超過 2,000 公尺的場地，依距離升序最多三場。沒有候選時提供說明。 |
| US-04 | 作為使用者，我需要知道資料是否過期，才能決定要不要前往。 | 更新失敗時顯示上次成功時間並停用推薦。資料滿五分鐘或首次失敗時，不顯示舊車位。可重新查詢或切回離線清單。 |

## 使用案例圖

~~~mermaid
flowchart LR
  driver["駕駛"]
  city["高雄市停車資訊網"]
  subgraph TEXT1
    appearance(["UC-01 切換外觀"])
    compare(["UC-02 收藏與比較"])
    nearby(["UC-03 查找附近場地"])
    refresh(["UC-04 更新空位"])
    local(["查詢臨時停車處所"])
  end
  driver --- appearance
  driver --- compare
  driver --- nearby
  driver --- refresh
  driver --- local
  compare -.->|讀取最近資料| refresh
  nearby -.->|需要有效資料| refresh
  refresh --- city
~~~

## 操作規格

| 案例 | 前置條件與主流程 | 例外或替代流程 |
| --- | --- | --- |
| UC-01 | 搜尋岡山國中，按深色開關，結果仍為 84 位。以空白鍵切回。 | 若框架更新導致控制項不可用，提示使用原生選單。 |
| UC-02 | 進入即時地圖，搜尋並選取不同場地，再勾選只看收藏。切換查詢模式後回到地圖確認收藏。 | 無收藏時停用只看收藏。重新整理分頁不保證保留。 |
| UC-03 | 選取中心場地，對照附近清單的距離與空位。搜尋中心受篩選限制，推薦範圍採全市。 | 清除篩選會重設中心。過期資料不提供推薦。 |
| UC-04 | 進入即時地圖後由系統每分鐘查詢，亦可手動更新。 | 以模擬逾時與時鐘驗證失敗、復原及五分鐘界線，不依賴市府服務持續可用。 |

## 需求追溯矩陣（RTM）

| 需求與案例 | GitHub Issue | 實作 | 回歸驗證 |
| --- | --- | --- | --- |
| US-01 / UC-01 | [#1](https://github.com/c113152352-cmd/TEXT1/issues/1) | text1/theme.html、display.py、ui.py | e2e/check_ui.py、test_compare_and_restore |
| US-02 / UC-02 | [#2](https://github.com/c113152352-cmd/TEXT1/issues/2) | live.compare_lots、nearby.filter_lots | test_compare_and_restore、test_feed_changes |
| US-03 / UC-03 | [#2](https://github.com/c113152352-cmd/TEXT1/issues/2) | nearby.alternatives、live.nearby_panel | test_nearby、test_no_alternative_and_filters |
| US-04 / UC-04 | [#3](https://github.com/c113152352-cmd/TEXT1/issues/3) | live.current_snapshot、live.parse_lots | test_offline_recovery、test_bad_feed、test_live_filter_and_outage |

## 驗證範圍

Coverage.py 計算 text1 套件的 Python 敘述及分支，CI 門檻為 90%。JavaScript、瀏覽器繪圖及外部服務不計入該百分比。Playwright 以 Chromium 檢查主題、鍵盤、連點、搜尋和重設。AppTest 以固定回應驗證即時資料例外。實際車位依市府回報與現場狀況為準。
