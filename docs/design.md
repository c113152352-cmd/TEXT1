# 領域模型與 UML

以「停車處所」為查詢單位。「容量」是資料列出的小型車位數。「占比」只比較此次篩選出的處所。採用輕量 DDD，將容量區間設為不可變值物件，讓邊界規則能獨立測試。臨時處所使用唯讀 CSV，以 Pandas 分組。即時停車場來自市府地圖服務，依場站編號追蹤。兩種來源各自統計。

## 類別與依賴

~~~mermaid
classDiagram
class CapacityRange {
  +int minimum
  +int maximum
  +includes(int spots) bool
}
class parking_service {
  <<module>>
  +filter_parking_data()
  +district_report()
}
class data_loader {
  <<module>>
  +load_parking_data()
}
class ui {
  <<module>>
  +run_app()
}
ui ..> data_loader
ui ..> parking_service
ui ..> CapacityRange
parking_service ..> CapacityRange
ui ..> location
ui ..> display
ui ..> live
live ..> nearby
~~~

## 查詢循序圖

~~~mermaid
sequenceDiagram
actor Driver as 駕駛
participant UI as Streamlit
participant CSV as data_loader
participant Service as parking_service
Driver->>UI: 選擇行政區與容量
UI->>CSV: 取得資料（可使用快取）
CSV-->>UI: 停車處所
UI->>Service: 篩選與排序
Service-->>UI: 符合條件的處所
alt 查無資料
UI-->>Driver: 提示調整條件
else 找到處所
UI->>Service: 依行政區統計
Service-->>UI: 行政區報表
UI-->>Driver: 清單、地圖搜尋與下載
end
~~~

## 使用情境與驗收

|版本|使用者需求|驗收方式|
|---|---|---|
|1.1|駕駛想找指定規模的場地|篩選 10 到 84 位，由多到少排序，查岡山國中有 84 位，重設回 121 處|
|1.2|駕駛想核對停車處所位置|選岡山國中，地圖搜尋含高雄市、岡山區、岡燕路238號及處所名|
|1.3|報告者想比較各區容量|清空篩選，核對 22 區、121 處、3,573 位，再下載報表|
