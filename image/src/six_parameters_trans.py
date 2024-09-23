import numpy as np
import geojson

def affine_fit(ground_pts, pic_pts):
    q = ground_pts
    p = pic_pts
    if len(q) != len(p) or len(q) < 3 or len(p) < 3:
        print("輸入陣列點數不相同")
        return "輸入陣列點數不相同"
    else:
        a = np.zeros((len(pic_pts)*2, 6), dtype='float')
        l = np.zeros(len(pic_pts)*2, dtype='float')
        for i in range(len(ground_pts)):
            a[2*i][2] = a[2*i+1][5] = 1.0
            a[2*i][0] = a[2*i+1][3] = pic_pts[i][0]
            a[2*i][1] = a[2*i+1][4] = pic_pts[i][1]
            l[2*i] = ground_pts[i][0]
            l[2*i+1] = ground_pts[i][1]
        # 轉置A矩陣 AT矩陣(6*2n)
        at = np.zeros((6, len(pic_pts)*2), dtype='float')
        for j in range(len(pic_pts)*2):
            for k in range(6):
                at[k][j] = a[j][k]
        # 計算AT*L  ATL(6*1)
        atl = np.zeros(6, dtype='float')
        for i in range(6):
            atl[i] = 0.0
            for j in range(len(pic_pts)*2):
                atl[i] += at[i][j]*l[j]
        # 計算AT*A ATA(6*6)
        ata = np.zeros((6, 6), dtype='float')
        for j in range(6):
            for k in range(6):
                ata[j][k] = 0.0
                for n in range(len(pic_pts)*2):
                    ata[j][k] += at[j][n]*a[n][k]
        # 計算 ATA的反矩陣
        n_1 = np.zeros((6, 6), dtype='float')
        n_1 = np.linalg.inv(ata)
        result = np.zeros(6, dtype='float')
        # 計算（ATA）_1*(ATL)
        for i in range(6):
            for j in range(6):
                result[i] += n_1[i][j]*atl[j]
        return result

def block_pts_trans(block_pts, six_trans):
    mapframes_a = np.zeros((len(block_pts)*2, 6), dtype='float')
    for i in range(len(block_pts)):
        mapframes_a[2*i][2] = mapframes_a[2*i+1][5] = 1.0
        mapframes_a[2*i][0] = mapframes_a[2*i+1][3] = block_pts[i][0]
        mapframes_a[2*i][1] = mapframes_a[2*i+1][4] = block_pts[i][1]
    trans = []
    for i in range(len(block_pts)*2):
        final = 0.0
        for j in range(len(six_trans)):
            final += mapframes_a[i][j]*six_trans[j]
        trans.append(float(final))
    trans_xy = []
    for i in range(0, len(trans),2):
        xy = [trans[i], trans[i+1]]
        trans_xy.append(xy)
    # print(trans_xy)
    return trans_xy


def trans_frames(mapframes_pts, six_trans):
    mapframes_trans = []
    for i in mapframes_pts:
        block_trans = block_pts_trans(i, six_trans)
        mapframes_trans.append(block_trans)
    return mapframes_trans


def affine(ground_pts, pic_pts, mapframes_pts):
    # 測試
    six_trans = affine_fit(ground_pts, pic_pts)
    mapframes_trans = trans_frames(mapframes_pts, six_trans)
    mapframes_geojson = { 
        "type": "FeatureCollection",
        "features": []
    }
    count = 0
    for i in mapframes_trans:
        each_frame = {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [i]
            },
            "properties": {
                "prop0": count,
            }
        }
        count += 1
        mapframes_geojson["features"].append(each_frame)
    return mapframes_geojson


if __name__ == "__main__":
    ground_pts = [[108, 22], [112, 22], [110, 18]]
    pic_pts = [[1776, 1506], [4690, 1500], [3250, 4217]]
    test_pts = [[1787, 1596], [4650, 1420], [3200, 4200]]
    result = affine(ground_pts, pic_pts, test_pts)
    
    