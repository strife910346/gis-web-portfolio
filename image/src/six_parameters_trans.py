import numpy as np

def affine_fit(ground_pts, pic_pts):
    q = ground_pts
    p = pic_pts
    if len(q) != len(p) or len(q) < 3 or len(p) < 3:
        print("輸入陣列點數不相同")
        return "輸入陣列點數不相同"
    else:
        return True


def affine(ground_pts, pic_pts, trans_pts):
    # 測試
    trans = affine_fit(ground_pts, pic_pts)
    if trans:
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
    # print('a:', a)
    # print('l:', l)
    # print('at:', at)
    # print('atl:', atl)
    # print('ata:', ata)
    # print('n_1:', n_1)

    return result


if __name__ == "__main__":
    ground_pts = [[108, 22], [112, 22], [110, 18]]
    pic_pts = [[1776, 1506], [4690, 1500], [3250, 4217]]
    test_pts = [[1787, 1596], [4650, 1420], [3200, 4200]]
    result = affine(ground_pts, pic_pts, test_pts)
    print('result:', result)
    print('result_A:', result[0])
    print('result_B:', result[1])
    print('result_C:', result[2])
    print('result_D:', result[3])
    print('result_E:', result[4])
    print('result_F:', result[5])
    a = np.zeros((len(test_pts)*2, 6), dtype='float')
    for i in range(len(test_pts)):
        a[2*i][2] = a[2*i+1][5] = 1.0
        a[2*i][0] = a[2*i+1][3] = test_pts[i][0]
        a[2*i][1] = a[2*i+1][4] = test_pts[i][1]
    final_pts = []
    for i in range(len(test_pts)*2):
        final = 0.0
        for j in range(len(result)):
            final += a[i][j]*result[j]
        final_pts.append(final)
    print(final_pts)
    