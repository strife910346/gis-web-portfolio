# Map Frame Identification

[English](README.md) | [日本語](README.ja.md) | [繁體中文](README.tw.md)

這是一個以 Python 與 OpenCV 開發的地圖圖框自動辨識系統，主要用於從歷史地圖影像中自動偵測矩形網格圖框，並進行缺漏圖框補足、影像座標轉換及 GeoJSON 輸出，以應用於 GIS 相關工作。

## 專案概要

本專案使用電腦視覺技術，辨識歷史索引地圖中的矩形網格圖框。

目前的辨識演算法主要針對黑色、規則的矩形圖框進行開發。

完成圖框辨識與缺漏補足後，可將影像座標轉換為地理座標，並輸出為 GeoJSON 格式，供後續 GIS 應用使用。

## 主要功能

- **影像前處理**：將地圖影像轉換為灰階及黑白二值化影像，提高圖框辨識效果。
- **圖框辨識**：使用 OpenCV 自動偵測矩形網格圖框。
- **圖框篩選**：依據圖形幾何特徵篩選辨識結果。
- **缺漏圖框補足**：參考鄰近圖框的位置及尺寸，推算並補足缺漏圖框。
- **座標轉換**：使用六參數轉換法，將影像座標轉換為地理座標。
- **GeoJSON 輸出**：將完成座標轉換的圖框輸出為 GeoJSON 格式。

## 使用技術

- Python
- OpenCV
- Docker
- GeoJSON

## 處理流程

### 1. 影像前處理

首先將原始彩色地圖影像轉換為灰階影像，降低色彩變化的影響。

接著使用 OpenCV 的 `cv2.adaptiveThreshold` 進行自適應二值化，讓圖框邊界更加明顯，以利後續辨識。

### 2. 地圖圖框辨識

使用 OpenCV 的 `findContours()` 偵測前處理後影像中的輪廓。

將偵測到的輪廓轉換為外接矩形，並依據幾何特徵進行篩選。

Extent 值的計算方式如下：

`Extent = Contour Area / Bounding Rectangle Area`

保留 Extent 大於 0.9 的輪廓，作為可能的矩形網格圖框。

此外，系統也會參考相鄰圖框的平均寬高及相對位置，推算並補足缺漏的網格圖框。

### 3. 座標轉換與 GeoJSON 輸出

完成圖框辨識與補足後，使用六參數轉換法將影像座標轉換為地理座標。

座標轉換需要提供三組控制點，分別對應原始影像座標與目標地理座標。

完成轉換後，即可將圖框輸出為 GeoJSON 格式，供後續 GIS 應用使用。

## 目前的技術限制

**目前的辨識演算法主要支援完整封閉的矩形圖框。**

圖框的邊界線必須完整連接並形成封閉輪廓，才能較穩定地進行辨識。

如果圖框邊線有中斷、缺角，或是無法形成完整封閉的輪廓，系統可能無法正確偵測該圖框，導致辨識失敗。

其他限制包括：

- 目前以黑色矩形圖框的辨識效果較佳。
- 河流、行政區界線等複雜背景線條可能干擾辨識結果。
- 對於非矩形圖框，目前尚無法有效辨識。
- 紅色圖框目前無法穩定辨識。
- 當地圖背景較複雜時，缺漏圖框補足可能產生誤差。

因此，目前的系統較適合用於具有清晰黑色矩形網格圖框的歷史索引地圖。

## 測試圖片

測試圖片可放置於以下目錄：

`image/test_images/`

建議包含以下測試案例：

| 測試案例 | 說明 |
|---|---|
| Complete Frame | 完整封閉的矩形圖框 |
| Incomplete Frame | 部分邊線中斷的圖框 |
| Open Frame | 邊框未封閉或缺角的圖框 |

透過不同測試案例，可以展示目前系統的辨識能力與技術限制。

## 專案執行方式

### 執行環境

- Ubuntu
- Docker

### 啟動方式

在專案根目錄執行以下指令：

```bash
sudo bash cmd.sh
```

`cmd.sh` 會自動執行 Docker Image 建置與 Container 啟動流程。

腳本內使用的 Docker 指令如下：

```bash
docker build -t mapframeidentify image

docker run \
  -it --rm \
  -v $PWD/image/src:/src \
  -p 20000:20010 \
  mapframeidentify
```

## 系統網頁操作流程

本系統提供網頁操作介面，使用者可以透過網頁完成地圖圖框自動辨識、地理控制點設定、座標轉換及 GIS 資料視覺化。

### Step 1. 啟動 Web Application

於專案根目錄執行以下指令：

```bash
sudo bash cmd.sh
```

待 Docker Container 啟動完成後，透過瀏覽器開啟以下網址：

```text
http://localhost:20000
```

![Image Upload](docs/system_img/01.png)

### Step 2. 上傳索引地圖影像

點擊檔案選擇按鈕，選擇欲進行辨識的索引地圖（Index Map）影像。

上傳後的影像將顯示於網頁介面，並傳送至 Flask 後端進行自動圖框辨識。

![Image Upload](docs/system_img/02.png)

### Step 3. 確認圖框辨識結果

後端透過 OpenCV 進行矩形圖框辨識，並取得各圖框的影像座標。

辨識完成後，系統將以紅色框線標示原始影像中的辨識結果，供使用者確認圖框辨識情形。

![Check Frame](docs/system_img/03.png)

### Step 4. 設定地理控制點（GCP）

於影像上選擇三個地理控制點，並分別輸入各控制點所對應的地理座標。

- X：經度（Longitude）
- Y：緯度（Latitude）

輸入範例：

| 控制點 | 經度（X） | 緯度（Y） |
|---|---:|---:|
| Point 1 | 108 | 22 |
| Point 2 | 112 | 22 |
| Point 3 | 110 | 18 |

三個控制點必須為非共線點，才能進行六參數仿射轉換。

![Set Point](docs/system_img/04.png)

### Step 5. 執行六參數仿射轉換

完成三組控制點設定後，點擊送出按鈕進行座標轉換。

後端根據影像座標與地理座標的對應關係，計算六參數仿射轉換係數，並將所有已辨識圖框的影像座標轉換為地理座標。

![Set Point](docs/system_img/05.png)

### Step 6. 產生 GeoJSON 向量圖資

將完成座標轉換的圖框建構為多邊形（Polygon）向量圖資，並透過後端 API 回傳 GeoJSON FeatureCollection 格式資料。

產生的 GeoJSON 資料可供 GIS 軟體或其他 Web GIS 系統使用。

### Step 7. Web GIS 圖資視覺化

透過 Leaflet 將產生的 GeoJSON 向量圖資套疊於網頁底圖。

使用者可以比較轉換後的圖框與地理底圖，初步確認座標轉換結果及空間位置的正確性。

透過上述操作流程，可將歷史索引地圖影像轉換為具有地理座標資訊的向量圖資。

![Results](docs/system_img/07.png)

### Docker 參數說明

| 參數 | 說明 |
|---|---|
| `-it` | 執行 Container。 |
| `--rm` | Container 結束後自動刪除。 |
| `-v` | 將系統程式上傳至至 Container。 |
| `-p 20000:20010` | 將主機的 20000 Port 對應至 Container 的 20010 Port。 |

## 專案目錄結構

```text
mapframeidentify/
├── image/
│   ├── Dockerfile
│   ├── src/
│   │   ├── static/
│   │   │   ├── uploads/
│   │   │   └── output/
│   │   └── ...
│   └── test_images/
│       └── sample_images/
├── cmd.sh
├── .gitignore
├── README.md
├── README.ja.md
└── README.zh-TW.md
```

※ 以上為目錄結構示意，實際內容可能依專案實作而有所不同。

## 未來改善方向

- 改善複雜背景線條對圖框辨識造成的影響。
- 增加對不同顏色圖框的支援。
- 擴充非矩形圖框的辨識能力。
- 改善缺漏圖框的推算與補足邏輯。
- 增加可辨識的歷史地圖類型。