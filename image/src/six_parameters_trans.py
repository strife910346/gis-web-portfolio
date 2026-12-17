import json
import numpy as np


# =========================================================
# 1. 輸入資料驗證
# =========================================================

def validate_points(points, name="points", min_count=1):

    try:
        points = np.asarray(points, dtype=np.float64)
    except (TypeError, ValueError) as e:
        raise ValueError(f"{name} 必須是數值座標資料") from e

    if points.ndim != 2 or points.shape[1] != 2:
        raise ValueError(f"{name} 格式必須為 N x 2")

    if len(points) < min_count:
        raise ValueError(f"{name} 至少需要 {min_count} 個點")

    if not np.all(np.isfinite(points)):
        raise ValueError(f"{name} 包含 NaN 或 Inf")

    return points


# =========================================================
# 2. 計算控制點誤差
# =========================================================

def calculate_residuals(ground_pts, predicted):

    earth_radius = 6371008.8

    lat1 = np.radians(ground_pts[:, 1])
    lat2 = np.radians(predicted[:, 1])

    dlat = lat2 - lat1
    dlng = np.radians(predicted[:, 0] - ground_pts[:, 0])

    haversine = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2)
        * np.sin(dlng / 2) ** 2
    )

    haversine = np.clip(haversine, 0.0, 1.0)

    distances = (
        2 * earth_radius
        * np.arcsin(np.sqrt(haversine))
    )

    return distances


# =========================================================
# 3. 六參數仿射轉換
# =========================================================

def affine_fit(ground_pts, pic_pts, return_info=False):
    """
    六參數仿射轉換。

    ground_pts: [longitude, latitude]
    pic_pts:    [pixel_x, pixel_y]

    X = a*x + b*y + c
    Y = d*x + e*y + f

    回傳：
    [a, b, c, d, e, f]

    return_info=True：
    回傳 (six_trans, diagnostics)
    """

    ground_pts = validate_points(
        ground_pts, "ground_pts", min_count=3
    )

    pic_pts = validate_points(
        pic_pts, "pic_pts", min_count=3
    )

    if len(ground_pts) != len(pic_pts):
        raise ValueError("控制點數量不一致")

    n = len(pic_pts)

    # -----------------------------------------------------
    # A. 像素座標正規化
    # -----------------------------------------------------

    center = np.mean(pic_pts, axis=0)

    scale = np.sqrt(
        np.mean((pic_pts - center) ** 2, axis=0)
    )

    if np.any(scale <= np.finfo(float).eps):
        raise ValueError(
            "控制點在某個像素座標方向分布不足"
        )

    normalized_pts = (pic_pts - center) / scale

    # -----------------------------------------------------
    # B. 建立設計矩陣
    # -----------------------------------------------------

    A = np.column_stack((
        normalized_pts,
        np.ones(n)
    ))

    # -----------------------------------------------------
    # C. 最小平方法
    # -----------------------------------------------------

    coeff, residuals, rank, singular_values = np.linalg.lstsq(
        A,
        ground_pts,
        rcond=None
    )

    if rank < 3:
        raise ValueError(
            "控制點共線或分布不足，無法進行六參數仿射轉換"
        )

    # -----------------------------------------------------
    # D. 還原原始像素座標參數
    # -----------------------------------------------------

    matrix = coeff[:2] / scale[:, None]

    intercept = coeff[2] - center @ matrix

    six_trans = np.array([
        matrix[0, 0],
        matrix[1, 0],
        intercept[0],
        matrix[0, 1],
        matrix[1, 1],
        intercept[1]
    ])

    # -----------------------------------------------------
    # E. 控制點殘差分析
    # -----------------------------------------------------

    predicted = A @ coeff

    errors = ground_pts - predicted

    residuals_meter = calculate_residuals(
        ground_pts,
        predicted
    )

    rmse_degree = np.sqrt(np.mean(errors ** 2))

    rmse_lnglat = np.sqrt(
        np.mean(errors ** 2, axis=0)
    )

    rmse_meter = np.sqrt(
        np.mean(residuals_meter ** 2)
    )

    # -----------------------------------------------------
    # F. 異常控制點提示（Median + MAD）
    # -----------------------------------------------------

    median_error = np.median(residuals_meter)

    mad = np.median(
        np.abs(residuals_meter - median_error)
    )

    robust_sigma = 1.4826 * mad

    threshold = median_error + max(
        3 * robust_sigma, 1e-6
    )

    # 三個控制點只能精確解出模型，沒有獨立的
    # 冗餘資訊可以可靠判斷異常點。
    if n >= 4:
        outlier_indices = np.where(
            residuals_meter > threshold
        )[0].tolist()
    else:
        outlier_indices = []

    # -----------------------------------------------------
    # G. 診斷資訊
    # -----------------------------------------------------

    diagnostics = {
        "control_points": n,

        "rank": int(rank),

        "condition_number": float(
            singular_values[0] / singular_values[-1]
        ),

        "rmse_degree": float(rmse_degree),

        "rmse_longitude": float(rmse_lnglat[0]),

        "rmse_latitude": float(rmse_lnglat[1]),

        "rmse_meter": float(rmse_meter),

        "max_error_meter": float(
            np.max(residuals_meter)
        ),

        "residuals_meter": residuals_meter.tolist(),

        "outlier_indices": outlier_indices,

        "outlier_threshold_meter": float(threshold)
    }

    if return_info:
        return six_trans, diagnostics

    return six_trans


# =========================================================
# 4. 單一圖框座標轉換
# =========================================================

def block_pts_trans(block_pts, six_trans):
    """
    將圖片像素座標轉換為經緯度。
    """

    block_pts = validate_points(
        block_pts, "block_pts"
    )

    six_trans = np.asarray(
        six_trans, dtype=np.float64
    )

    if six_trans.shape != (6,):
        raise ValueError(
            "six_trans 必須包含六個參數"
        )

    if not np.all(np.isfinite(six_trans)):
        raise ValueError(
            "six_trans 包含 NaN 或 Inf"
        )

    a, b, c, d, e, f = six_trans

    x = block_pts[:, 0]
    y = block_pts[:, 1]

    lng = a * x + b * y + c
    lat = d * x + e * y + f

    return np.column_stack((
        lng, lat
    )).tolist()


# =========================================================
# 5. 多圖框批次座標轉換
# =========================================================

def trans_frames(mapframes_pts, six_trans):
    """
    合併所有圖框座標進行向量化運算，
    再依照原本圖框長度拆分。
    """

    if len(mapframes_pts) == 0:
        return []

    frames = [
        validate_points(
            frame,
            f"frame_{i}",
            min_count=1
        )
        for i, frame in enumerate(mapframes_pts)
    ]

    lengths = [len(frame) for frame in frames]

    # 合併所有圖框
    all_points = np.concatenate(
        frames,
        axis=0
    )

    # 一次轉換全部座標
    all_transformed = np.asarray(
        block_pts_trans(all_points, six_trans)
    )

    # 依原本圖框數量拆分
    split_indices = np.cumsum(lengths)[:-1]

    results = np.split(
        all_transformed,
        split_indices
    )

    return [
        frame.tolist()
        for frame in results
    ]


# =========================================================
# 6. 計算圖框中心點
# =========================================================

def get_avg(lnglat_lst):
    """
    計算圖框頂點平均座標。

    如果首尾座標相同，自動排除重複的最後一點。
    """

    points = validate_points(
        lnglat_lst,
        "lnglat_lst",
        min_count=1
    )

    if len(points) > 1 and np.allclose(
        points[0],
        points[-1],
        rtol=0,
        atol=1e-12
    ):
        points = points[:-1]

    if len(points) == 0:
        raise ValueError("圖框沒有有效頂點")

    return np.mean(
        points,
        axis=0
    ).tolist()


# =========================================================
# 7. 計算地圖圖幅編號
# =========================================================

def get_frame_num(mapframes_trans):

    index_num = []

    quadrant = {
        (2, 2): "I",
        (2, 1): "II",
        (1, 1): "III",
        (1, 2): "IV"
    }

    for frame in mapframes_trans:

        lng, lat = get_avg(frame)

        # -------------------------------------------------
        # 1/100,000 圖幅編號
        # -------------------------------------------------

        x = 1 + int(
            np.floor((lng - 75.5) / 0.5)
        )

        y = 1 + int(
            np.floor((lat - 46 / 3) * 3)
        )

        xy_num = f"{x:02d}{y:02d}"

        # -------------------------------------------------
        # 1/50,000 圖幅編號
        # -------------------------------------------------

        rom_x = 1 + int(
            np.floor(
                ((lng - 75.5) - (x - 1) * 0.5)
                / 0.25
            )
        )

        rom_y = 1 + int(
            np.floor(
                (
                    (lat - 46 / 3)
                    - (y - 1) / 3
                ) / (1 / 6)
            )
        )

        roman = quadrant.get(
            (rom_x, rom_y)
        )

        if roman is None:
            raise ValueError(
                f"無效圖幅象限：{rom_x}, {rom_y}；"
                f"中心座標：{lng}, {lat}"
            )

        index_num.append(
            f"{xy_num}-{roman}"
        )

    return index_num


# =========================================================
# 8. 獨立精度評估
# =========================================================

def affine_diagnostics(
    ground_pts,
    pic_pts,
    six_trans
):
    """
    使用指定的六參數計算控制點轉換誤差。
    """

    ground_pts = validate_points(
        ground_pts,
        "ground_pts",
        min_count=1
    )

    pic_pts = validate_points(
        pic_pts,
        "pic_pts",
        min_count=1
    )

    six_trans = np.asarray(
        six_trans,
        dtype=np.float64
    )

    if len(ground_pts) != len(pic_pts):
        raise ValueError("控制點數量不一致")

    if six_trans.shape != (6,):
        raise ValueError("six_trans 必須包含六個參數")

    if not np.all(np.isfinite(six_trans)):
        raise ValueError("six_trans 包含 NaN 或 Inf")

    a, b, c, d, e, f = six_trans

    predicted = np.column_stack((
        a * pic_pts[:, 0] + b * pic_pts[:, 1] + c,
        d * pic_pts[:, 0] + e * pic_pts[:, 1] + f
    ))

    errors = ground_pts - predicted

    distances = calculate_residuals(
        ground_pts,
        predicted
    )

    # 異常值提示
    outlier_indices = []

    if len(distances) >= 4:

        median = np.median(distances)

        mad = np.median(
            np.abs(distances - median)
        )

        threshold = median + max(
            3 * 1.4826 * mad,
            1e-6
        )

        outlier_indices = np.where(
            distances > threshold
        )[0].tolist()

    return {
        "rmse_degree": float(
            np.sqrt(np.mean(errors ** 2))
        ),

        "rmse_longitude": float(
            np.sqrt(np.mean(errors[:, 0] ** 2))
        ),

        "rmse_latitude": float(
            np.sqrt(np.mean(errors[:, 1] ** 2))
        ),

        "rmse_meter": float(
            np.sqrt(np.mean(distances ** 2))
        ),

        "max_error_meter": float(
            np.max(distances)
        ),

        "residuals_meter": distances.tolist(),

        "outlier_indices": outlier_indices
    }


# =========================================================
# 9. 主程式：仿射轉換與 GeoJSON 輸出
# =========================================================

def affine(ground_pts, pic_pts, mapframes_pts):

    # 計算六參數
    six_trans = affine_fit(
        ground_pts,
        pic_pts
    )

    # 批次轉換圖框座標
    mapframes_trans = trans_frames(
        mapframes_pts,
        six_trans
    )

    # 計算圖幅編號
    index_num = get_frame_num(
        mapframes_trans
    )

    features = []

    for count, (frame, frame_num) in enumerate(
        zip(mapframes_trans, index_num)
    ):

        if len(frame) < 3:
            raise ValueError(
                f"第 {count} 個圖框少於三個頂點"
            )

        # 確保 Polygon Ring 閉合
        if not np.allclose(
            frame[0],
            frame[-1],
            rtol=0,
            atol=1e-12
        ):
            frame = frame + [frame[0]]

        each_frame = {
            "type": "Feature",

            "geometry": {
                "type": "Polygon",
                "coordinates": [frame]
            },

            "properties": {
                "prop0": count,
                "index_num": frame_num
            }
        }

        features.append(each_frame)

    return {
        "type": "FeatureCollection",
        "features": features
    }


# =========================================================
# 10. 測試與執行
# =========================================================

if __name__ == "__main__":

    ground_pts = [
        [108, 22],
        [112, 22],
        [110, 18]
    ]

    pic_pts = [
        [1776, 1506],
        [4690, 1500],
        [3250, 4217]
    ]

    test_pts = [
        [1787, 1596],
        [4650, 1420],
        [3200, 4200]
    ]

    # -----------------------------------------------------
    # A. 計算六參數與精度
    # -----------------------------------------------------

    six_trans, info = affine_fit(
        ground_pts,
        pic_pts,
        return_info=True
    )

    print("六參數：")
    print(six_trans)

    print("\n控制點精度分析：")

    for key, value in info.items():
        print(f"{key}: {value}")

    # -----------------------------------------------------
    # B. 產生 GeoJSON
    # -----------------------------------------------------

    result = affine(
        ground_pts,
        pic_pts,
        [test_pts]
    )

    print("\nGeoJSON：")
    print(json.dumps(
        result,
        ensure_ascii=False,
        indent=4
    ))

    # -----------------------------------------------------
    # C. 儲存 GeoJSON
    # -----------------------------------------------------

    with open(
        "affine_result.geojson",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            result,
            f,
            ensure_ascii=False,
            indent=4
        )

    print("\nGeoJSON 已輸出：affine_result.geojson")
