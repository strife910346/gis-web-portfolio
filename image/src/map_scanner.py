import numpy as np
import cv2
import matplotlib.pyplot as plt
import statistics
import math


def readpic(picname):
    # 讀取圖片
    img = cv2.imread('static/uploads/' + picname)
    img2 = cv2.imread('static/uploads/' + picname)
    return img, img2  

def image_pre(img):
    # 影像前處理，包含影像對比度和亮度調整（突顯邊緣線）
    # 高斯模糊，並做影像二值化處理

    # 第一步先進行對比度和亮度調整
    # 設定對比度和亮度調整參數
    contrast = 20
    brightness = 50
    # 根據設定的對比度和亮度進行影像轉換
    # 公式：new_image = (old_image) × (contrast/127 + 1) - contrast + brightness
    img = img * (contrast/127 + 1) - contrast + brightness
    # 根據公式調整後的數值大多為浮點數，且可能會小於 0 或大於 255
    # 為了保持像素色彩區間為 0～255 的整數，所以再使用 np.clip() 和 np.uint8() 進行轉換
    img = np.clip(img, 0, 255)
    img = np.uint8(img)

    # 轉換為灰度圖，用意是灰度圖的各像素色階為單一值，便於進行二值化轉換
    gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # 高斯模糊，用於去除影像雜質
    grayGauss = cv2.GaussianBlur(gray_img, (3, 3), 0)   # 指定區域單位為 (3, 3)

    # 進行影像二值化處理
    # 自適應閾值二值化
    dst_mean = cv2.adaptiveThreshold(
        grayGauss, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 163, 23)
    # 影像膨脹處理來減少邊緣線之間的縫隙
    # 設定轉換區域單位
    kernel = np.ones((3, 3), np.uint8)
    # invert the image
    invert = cv2.bitwise_not(dst_mean)
    morph_gradient = cv2.morphologyEx(invert, cv2.MORPH_CLOSE, kernel)
    dst_mean = morph_gradient

    # 最後回傳輸出轉換後二值化影像
    return dst_mean


def make_square(x, y, w, h):
    # 將網格資料轉換為GeoJSON儲存格式
    # 小矩形的組成順序: 左上為起點，順時針
    square = [None] * 5
    square[0] = [x, y]
    square[1] = [x + w, y]
    square[2] = [x + w, y + h]
    square[3] = [x, y + h]
    square[4] = square[0].copy()

    return square


def get_max_contour(contours):
    # 最大外框辨識
    max_area = 0
    max_contour = None
    for contour in contours:
        area = cv2.contourArea(contour)
        if area > max_area:
            max_area = area
            max_contour = contour
    return max_contour


def map_contours(contours, max_contour):
    x_y_w_h = []  # 記錄範圍內且為矩形的網格起始座標和長寬資訊
    out_contours = []  # 記錄範圍外或非矩形框線的資訊，可供後續處理避免出現遺漏
    count = 0  # 給予編號，以利後續重新排序後的座標轉換
    # 找出最大外框內的輪廓
    for c in contours:
        # 藉由計算solidity比例判斷標出來的外框是不是矩形
        # 圖框理論上會是接近矩形的方格
        # 因此面積和外接擬合矩形最接近的圖形就視為網格
        area = cv2.contourArea(c)  # 計算每個外框面積
        x, y, w, h = cv2.boundingRect(c)  # 取得外框矩形
        # 計算擬合矩形四個頂點和中心點是否位於最大外框線內
        # 大於或等於0，表示點位於線內或線上
        test_inside1 = cv2.pointPolygonTest(max_contour, (x, y), False)  # 左上頂點
        test_inside2 = cv2.pointPolygonTest(
            max_contour, (x+w, y), False)  # 右上頂點
        test_inside3 = cv2.pointPolygonTest(
            max_contour, (x+w, y+h), False)  # 右下頂點
        test_inside4 = cv2.pointPolygonTest(
            max_contour, (x, y+h), False)  # 左下頂點
        test_inside5 = cv2.pointPolygonTest(
            max_contour, (x+w/2, y+h/2), False)  # 矩形中心點
        test_inside6 = cv2.pointPolygonTest(
            max_contour, (x+w/2, y), False)  # 矩形上方中心點
        if test_inside1 >= 0 and test_inside2 >= 0 and test_inside3 >= 0 and test_inside4 >= 0 and test_inside5 >= 0 and test_inside6 >= 0:
            # 計算每個圖形面積和圖形外接矩形面積比值
            extent = area / float(w*h)
            # 比值>0.85則將其視為網格記錄下來
            if extent > 0.85:
                x_y_w_h.append([x, y, w, h, count])
                count += 1
        else:
            # 記錄範圍外或非矩形框線的資訊
            out_contours.append(c)

    return x_y_w_h, out_contours

def xy_count(pt_lst):
    for i in range(len(pt_lst)):
        pt_lst[i].append(i)
    return pt_lst

def xy_sorted(x_y_w_h):
    # 備份，以利後續把y座標改回來
    x_y_w_h_origin = []
    for i in x_y_w_h:
        add = i.copy()
        x_y_w_h_origin.append(add)

    # 根據xy座標排序網格順序
    # 先統整y座標為同一個值再來進行排序
    for i in range(len(x_y_w_h)):
        if i >= 1:
            if abs(x_y_w_h[i][1] - x_y_w_h[i-1][1]) <= 25:
                x_y_w_h[i][1] = x_y_w_h[i-1][1]
    # 排序
    x_y_w_h_sorted = sorted(
        x_y_w_h, key=lambda coord: [-coord[1], coord[0]])

    # 再把y座標改回來
    for i in range(len(x_y_w_h_sorted)):
        for a in x_y_w_h_origin:
            # 每個網格在第五個值有紀錄編號，根據編號來改回原本的y座標
            if x_y_w_h_sorted[i][4] == a[4]:
                x_y_w_h_sorted[i][1] = a[1]
    return x_y_w_h_sorted


def dissolve_point(point_lst):
    # 處理邊緣共點
    point_lst = point_lst.copy()
    x_y_w_h_remove = []
    x_y_w_h_add = []
    for i in range(len(point_lst)):
        if i >= 1:
            if (abs(point_lst[i][0] - point_lst[i-1][0]) < 10) and (abs(point_lst[i][1] - point_lst[i-1][1]) < 5) and (abs(point_lst[i][2] - point_lst[i-1][2]) < 30) and (abs(point_lst[i][3] - point_lst[i-1][3]) < 10):
                x_y_w_h_remove.append(point_lst[i].copy())
                x_y_w_h_remove.append(point_lst[i-1].copy())
                new_x = int((point_lst[i][0] + point_lst[i-1][0])/2)
                new_y = int((point_lst[i][1] + point_lst[i-1][1])/2)
                new_w = int((point_lst[i][2] + point_lst[i-1][2])/2)
                new_h = int((point_lst[i][3] + point_lst[i-1][3])/2)
                x_y_w_h_add.append([new_x, new_y, new_w, new_h])
    for i in x_y_w_h_remove:
        if i in point_lst:
            point_lst.remove(i)
    for i in x_y_w_h_add:
        point_lst.append(i)

    # 切齊Y坐標
    # x_y_w_h_remove = []
    # x_y_w_h_add = []
    
    return point_lst


def remove_smaller_bigger(point_lst, block_area):
    # 移除與眾數面積差距過大的網格
    block_mode = statistics.mode(block_area)  # 計算面積眾數
    # 移除與眾數面積差距過大的網格
    remove_over_block = []
    for i in point_lst:
        if i[2]*i[3] < block_mode-4000 or i[2]*i[3] > block_mode+5000:
            remove_over_block.append(i)
            # cv2.rectangle(img10, (i[0], i[1]),
            #               (i[0]+i[2], i[1]+i[3]), (0, 0, 255), 3)
    for i in remove_over_block:
        point_lst.remove(i)
    return point_lst


def width_height_mode(point_lst):
    # 計算width和height的眾數
    block_width = []
    block_height = []
    for i in point_lst:
        block_width.append(i[2])
        block_height.append(i[3])
    width_mode = statistics.mode(block_width)
    height_mode = statistics.mode(block_height)

    return width_mode, height_mode


def add_lost_point(point_lst):
    # 處理缺漏補點
    # 由於影像底圖可能切割網格導致網格破碎無法被辨識出來
    # 缺漏部分則以補點方式處理
    # 兩種補點，第一種是計算網格間距，若中間有空格則補
    add_point = []
    for i in range(len(point_lst)):
        if i >= 1:
            # 計算前後兩個網格差距超過一格的點
            if (point_lst[i][0] - point_lst[i-1][0] > point_lst[i-1][2]+20 and abs(point_lst[i][2] - point_lst[i-1][2]) < 20 and abs(point_lst[i][3] - point_lst[i-1][3]) < 75):
                # 計算差距幾格
                divide_cnt = round(
                    (point_lst[i][0] - point_lst[i-1][0])/point_lst[i-1][2])
                # 計算理論的網格寬度
                width = round(
                    (point_lst[i][0] - point_lst[i-1][0])/(divide_cnt))
                # 找出缺漏網格點及寬高
                for a in range(1, divide_cnt):
                    if a < divide_cnt-1:
                        add_point.append(
                            [point_lst[i-1][0] + point_lst[i-1][2], point_lst[i-1][1], width, point_lst[i][3]])
                    else:
                        add_point.append(
                            [point_lst[i-1][0] + point_lst[i-1][2] + (a-1)*width, point_lst[i][1], point_lst[i][0]-(point_lst[i-1][0] + point_lst[i-1][2] + (a-1)*width), point_lst[i][3]])
    # 確認補點是否包含在已存在網格內（以網格中心點確認）
    in_x_y_origin = []
    for i in add_point:
        for p in point_lst:
            check_block = np.array([[p[0], p[1]], [p[0]+p[2], p[1]],
                                    [p[0]+p[2], p[1]+p[3]], [p[0], p[1]+p[3]]])
            check_midpoint = cv2.pointPolygonTest(
                check_block, (i[0] + i[2]/2, i[1] + i[3]/2), False)
            if check_midpoint > 0 and i[0] != p[0] and i[1] != p[1]:
                in_x_y_origin.append(i.copy())
    # # 移除重複的補點網格
    for i in in_x_y_origin:
        if i in add_point:
            add_point.remove(i)

    # 第二種補點，切割過大的網格進行補點
    # 取得網格寬高眾數
    width_mode, height_mode = width_height_mode(point_lst)
    big_block = []  # 紀錄大網格資訊
    for i in point_lst:
        # 先檢查寬度
        if i[2] > width_mode+20 and i[2] < width_mode*10:
            big_block.append(i.copy())
            count = round(i[2]/width_mode)
            each_width = round(i[2]/count)
            for c in range(count):
                if c == (count-1):
                    add_point.append(
                        [i[0]+c*each_width, i[1], i[2]-c*each_width, i[3]])
                else:
                    add_point.append(
                        [i[0]+c*each_width, i[1], each_width, i[3]])
        elif i[3] > height_mode+20 and i[3] < height_mode*10:
            big_block.append(i.copy())
            count = round(i[3]/height_mode)
            each_height = round(i[3]/count)
            for c in range(count):
                if c == (count-1):
                    add_point.append(
                        [i[0], i[1] + c * each_height, i[2], i[3]-c*each_height])
                else:
                    add_point.append(
                        [i[0], i[1] + c * each_height, i[2], each_height])
    for i in big_block:
        point_lst.remove(i)

    for i in add_point:
        point_lst.append(i.copy())
    # print(point_lst)
    return point_lst


def block_detection(point_lst, max_contour):
    # 檢查網格是否都在外框內
    not_in_max = []
    all_area = []
    for i in point_lst:
        mid_point = (i[0]+i[2]/2, i[1]+i[3]/2)
        testInside = cv2.pointPolygonTest(max_contour, (i[0], i[1]), False)
        testInside2 = cv2.pointPolygonTest(
            max_contour, (i[0]+i[2], i[1]), False)
        testInside3 = cv2.pointPolygonTest(
            max_contour, (i[0]+i[2], i[1]+i[3]), False)
        testInside4 = cv2.pointPolygonTest(
            max_contour, (i[0], i[1]+i[3]), False)
        testInside5 = cv2.pointPolygonTest(max_contour, mid_point, False)
        if testInside >= 0 and testInside2 >= 0 and testInside3 >= 0 and testInside4 >= 0 and testInside5 >= 0:
            continue
        else:
            not_in_max.append(i.copy())
    # 移除不在框內的網格
    for i in not_in_max:
        point_lst.remove(i)
    for i in point_lst:
        all_area.append(i[2]*i[3])
    return point_lst, all_area


def overlap_remove(map_frames):
    # 移除重疊的網格
    remove_inside = []
    for i in map_frames:
        for a in map_frames:
            rectangle = np.array([i])
            pt = ((a[0][0]+a[1][0]+a[2][0]+a[3][0])/4,
                  (a[0][1]+a[1][1]+a[2][1]+a[3][1])/4)
            pt2 = ((i[0][0]+i[1][0]+i[2][0]+i[3][0])/4,
                   (i[0][1]+i[1][1]+i[2][1]+i[3][1])/4)
            test_point = cv2.pointPolygonTest(rectangle, pt, False)
            if pt != pt2 and test_point > 0:
                remove_inside.append(a.copy())
    if len(remove_inside) != len(map_frames):
        for i in remove_inside:
            if i in map_frames:
                map_frames.remove(i)
    # 順便對齊前後網格端點
    # for i in range(len(map_frames)):
    #     if i > 0:
    #         if abs(map_frames[i][0][0] - map_frames[i-1][1][0]) < 50 and abs(map_frames[i][0][1] - map_frames[i-1][1][1]) < 10 and abs(map_frames[i][3][0] - map_frames[i-1][2][0]) < 10 and abs(map_frames[i][3][1] - map_frames[i-1][2][1]) < 10:
    #             map_frames[i-1][1] = map_frames[i][0].copy()
    #             map_frames[i-1][2] = map_frames[i][3].copy()

    return map_frames

def uniform_size(map_frames):
    # 統一網格大小
    # print(map_frames)
    for i in range(len(map_frames)):
        if i > 0:
            if (map_frames[i][0][0] - map_frames[i-1][1][0]) >20 and (map_frames[i][0][0] - map_frames[i-1][1][0]) < 100 and ((map_frames[i][1][0] - map_frames[i][0][0]) - (map_frames[i-1][1][0] - map_frames[i-1][0][0])) >30:
                map_frames[i][0][0] = map_frames[i-1][1][0]
                map_frames[i][3][0] = map_frames[i-1][1][0]
                map_frames[i][4][0] = map_frames[i-1][1][0]
    return map_frames

def lost_block(map_frames, max_contour):
    lost_block = []
    for i in range(len(map_frames)):
        if i > 0:
            if (map_frames[i][0][0] - map_frames[i-1][1][0]) > ((map_frames[i][1][0] - map_frames[i][0][0])*2-50) and abs(map_frames[i][0][1] - map_frames[i-1][1][1]) < 50:
                # print(map_frames[i], map_frames[i-1])
                if (map_frames[i][0][0] - map_frames[i-1][1][0])/(map_frames[i][1][0] - map_frames[i][0][0]) < 30:
                    block_width = map_frames[i][1][0] - map_frames[i][0][0]
                    block_x = map_frames[i][1][0]
                    block_x_gap = map_frames[i][0][0] - map_frames[i-1][1][0]
                    block_y_gap = map_frames[i][0][1] - map_frames[i-1][1][1]
                    block_y = int((map_frames[i][0][1] + map_frames[i-1][1][1])/2)
                    block_height = int((map_frames[i][2][1] - map_frames[i][1][1])/2 + (map_frames[i-1][2][1] - map_frames[i-1][1][1])/2)
                    block_count = round(block_x_gap/block_width)
                    block_y_gap = int(block_y_gap/block_count)
                    # print(block_width, block_y, block_height, block_x_gap, block_count)
                    for i in range(block_count):
                        test_x = 0
                        test_y = 0
                        if i == block_count:
                            new_block = [[block_x, block_y], [map_frames[i][0][0], map_frames[i][0][1]], [map_frames[i][3][0], map_frames[i][3][1]],
                                         [block_x, block_y + block_height] , [block_x, block_y]]
                            test_x = int((block_x + map_frames[i][0][0] + map_frames[i][3][0] + block_x)/4)
                            test_y = int((block_y + map_frames[i][0][1] + map_frames[i][3][1] + block_y)/4)
                        else: 
                            new_block = [[block_x, block_y], [block_x + block_width, block_y + block_y_gap], [block_x + block_width, block_y + block_y_gap + block_height],
                                         [block_x, block_y + block_height] , [block_x, block_y]]
                            block_x += block_width
                            block_y += block_y_gap
                            test_x = int(block_x + block_width/2)
                            test_y = int(block_y + block_height/2)
                        # 檢測補點是否在最大範圍框內
                        # 用框中心點來檢測
                        lost_test = cv2.pointPolygonTest(max_contour, (test_x, test_y), False)
                        new_block_test = 0
                        if len(lost_block) > 0:
                            for lb in lost_block:
                                lb_block = np.array([lb[0], lb[1], lb[2], lb[3]])
                                lb_block_test = cv2.pointPolygonTest(lb_block, (test_x, test_y), False)
                                if lb_block_test > 0:
                                    new_block_test = 1
                        if lost_test > 0 and new_block_test < 1:
                            lost_block.append(new_block)
    remove_block = []
    for lb in lost_block:
        test_x = int((lb[0][0] + lb[1][0])/2)
        test_y = int((lb[0][1] + lb[3][1])/2)
        for m in map_frames:
            map_block = np.array([m[0], m[1], m[2], m[3]])
            each_block_test = cv2.pointPolygonTest(map_block, (test_x, test_y), False)
            if each_block_test > 0 and (lb not in remove_block):
                remove_block.append(lb)
    for i in remove_block:
        lost_block.remove(i)
    # print(lost_block)
    for i in lost_block:
        map_frames.append(i)
    return map_frames


# def getAngle(a, b, c):
#     # 取夾角
#     ang = math.degrees(math.atan2(
#         c[1]-b[1], c[0]-b[0]) - math.atan2(a[1]-b[1], a[0]-b[0]))
#     return ang + 360 if ang < 0 else ang

def outer_detection(map_frames, out_contours, max_contour):
    # 範圍外網格辨識
    # 辨識出的最大外框可能會移除少部分網格，或是在排除網格時會排除一些不規則網格
    # 因此透過辨識框外網格來做補足
    # 重新計算所有網格面積，取最小值最為篩選依據
    block_area = []
    for i in map_frames:
        area = (i[2][0] - i[0][0])*(i[2][1] - i[0][1])
        block_area.append(area)
    # 檢測用數值，取最小網格大小
    area_value = min(block_area)
    # 第二重篩選條件，外框的外接擬合矩形
    max_contour_block = None
    max_x, max_y, max_w, max_h = cv2.boundingRect(max_contour)
    max_contour_block_pt = make_square(max_x, max_y, max_w, max_h)
    max_contour_block = np.array([max_contour_block_pt[0], max_contour_block_pt[1],
                                  max_contour_block_pt[2], max_contour_block_pt[3]])
    irregular = []  # 位於最大外框的外接矩形內的不規則網格
    for oc in out_contours:
        area = cv2.contourArea(oc)  # 計算每個圖型面積
        x, y, w, h = cv2.boundingRect(oc)  # 取得外框矩形
        # 取得網格中心點
        mid = cv2.moments(oc)
        oc_midpt = (0, 0)
        if mid["m00"] != 0:
            oc_midpt = (int(mid["m10"] / mid["m00"]),
                        int(mid["m01"] / mid["m00"]))  # 網格中心點
        # 檢測中心點是否位於最大外接矩形內
        check_midpt_block = cv2.pointPolygonTest(
            max_contour_block, oc_midpt, False)
        if area > area_value and area < area_value*2 and w*h > area_value and w*h < area_value*2 and check_midpt_block > 0:
            # 判斷不規則外框是不是符合篩選條件，並篩選位於外框外接矩形內的網格
            irregular.append(oc)
    # 處理符合條件的外框
    add_outblock = []  # 符合的外框
    remove_outblock = []  # 要移除的外框
    for i in range(len(irregular)):
        area = cv2.contourArea(irregular[i])  # 計算每個外框面積
        x, y, w, h = cv2.boundingRect(irregular[i])  # 取得外框矩形
        extent = area/float(w*h)  # 計算extent區分要處理的圖形類型
        if extent > 0.9:
            # 找出矩形的四點，並組合為矩形
            remove_outblock.append(i)
            block = make_square(x, y, w, h)
            # 統一格式為np.array
            block = np.array([[block[0]], [block[1]], [block[2]], [block[3]]])
            add_outblock.append(block)
        else:
            # 不規則網格
            # 移除不規則網格框向內突出的不規則點位
            remove_point = []
            pt1 = [9999, 9999]
            pt2 = [0, 9999]
            pt3 = [0, 0]
            pt4 = [9999, 0]
            # 建立小方框來排除不要的點位
            for a in range(len(irregular[i])):
                if irregular[i][a][0][0] < pt1[0]:
                    pt1[0] = irregular[i][a][0][0]
                    pt4[0] = irregular[i][a][0][0]
                if irregular[i][a][0][0] > pt3[0]:
                    pt3[0] = irregular[i][a][0][0]
                    pt2[0] = irregular[i][a][0][0]
            for a in range(len(irregular[i])):
                if abs(irregular[i][a][0][0] - pt1[0]) < 5:
                    if irregular[i][a][0][1] < pt1[1]:
                        pt1[1] = irregular[i][a][0][1]
                    if irregular[i][a][0][1] > pt4[1]:
                        pt4[1] = irregular[i][a][0][1]
                if abs(irregular[i][a][0][0] - pt3[0]) < 5:
                    if irregular[i][a][0][1] > pt3[1]:
                        pt3[1] = irregular[i][a][0][1]
                    if irregular[i][a][0][1] < pt2[1]:
                        pt2[1] = irregular[i][a][0][1]
            rec_pt1 = pt1.copy()
            rec_pt2 = pt3.copy()
            if pt2[1] > rec_pt1[1]:
                rec_pt1[1] = pt2[1]
            if pt4[1] < rec_pt2[1]:
                rec_pt2[1] = pt4[1]
            # 後續要檢測點是否在框內，因此需轉換成np.array
            rectangle = np.array([[rec_pt1], [pt2], [rec_pt2], [pt4]])
            for a in range(len(irregular[i])):
                x = int(irregular[i][a][0][0])
                y = int(irregular[i][a][0][1])
                test_poit = cv2.pointPolygonTest(rectangle, (x, y), False)
                if test_poit > 0 and ([x, y] not in rectangle):
                    remove_point.append(a)
            count = 0
            for rp in remove_point:
                irregular[i] = np.delete(irregular[i], rp-count, axis=0)
                count += 1
    # 移除舊的規則矩形，加入新的規則矩形
    re_ob_count = 0
    for i in remove_outblock:
        del irregular[i-re_ob_count]
        re_ob_count += 1
    for i in add_outblock:
        irregular.append(i)
    # 移除辨識重複的網格
    remove_irregular = []
    for i in range(len(irregular)):
        for y in irregular:
            test_point = cv2.pointPolygonTest(
                irregular[i], (int(y[0][0][0]), int(y[0][0][1])), False)
            if test_point > 0 and int(irregular[i][0][0][0]) != int(y[0][0][0]) and int(irregular[i][0][0][1]) != int(y[0][0][1]):
                remove_irregular.append(i)
                # cv2.drawContours(img9, [irregular[i]], -1, (0, 0, 255), 3)
    ir_count = 0

    for i in remove_irregular:
        del irregular[i-ir_count]
        ir_count += 1
    # 再檢查與原本整理的map_frames是否有重複網格
    remove_point = []
    for i in map_frames:
        mid_point = ((i[0][0]+i[1][0]+i[2][0]+i[3][0])/4,
                     (i[0][1]+i[1][1]+i[2][1]+i[3][1])/4)
        for ir in irregular:
            test_point = cv2.pointPolygonTest(ir, mid_point, False)
            if test_point > 0:
                remove_point.append(i)
    # 移除重複網格
    for i in remove_point:
        map_frames.remove(i)
    # 最後換為點資料集，以利後續結合經緯度座標
    irregular_lst = []
    for i in irregular:
        # 把np array結構轉成list
        point_lst = []
        for p in i:
            # print(p)
            ir_point = p[0].tolist()
            point_lst.append(ir_point)
        last_point = point_lst[0].copy()
        point_lst.append(last_point)
        irregular_lst.append(point_lst)

    # 找出不規則矩形端點
    # for i in irregular_lst:
    #     new_irregular = []
    #     ang_lst = []
    #     # print(len(i))
    #     if len(i) != 5:
    #         # irregular_lst.remove(i)
    #         for p in range(len(i)):
    #             if p == 0 or p == len(i)-1:
    #                 new_irregular.append(i[p])
    #             else:
    #                 # 用夾角角度辨識
    #                 ang = getAngle(i[p-1], i[p], i[p+1])
    #                 # print(ang)
    #                 ang_lst.append(ang)
    #                 if (ang < 95 and ang > 85):
    #                     new_irregular.append(i[p])
        # print(ang_lst)
        # print(new_irregular)
        # irregular_lst.append(new_irregular)

    return irregular_lst


def inside_frame_detection(map_frames, each_midpt):
    # 檢查網格內是否有文字(用contours來檢查)
    new_map_frames = []
    for mf in map_frames:
        frame = np.array([mf])
        for em in each_midpt:
            check_each_mid = cv2.pointPolygonTest(
                frame, em, False)
            # 判斷地圖網格內有偵測到其他邊緣線的網格保留
            # 沒有的移除
            if check_each_mid > 0:
                if mf not in new_map_frames:
                    new_map_frames.append(mf)
    return new_map_frames

def point_in_circle(points, cx, cy, radius):
    # 將點座標和圓心座標轉換為Numpy數組
    points = np.array(points)
    center = np.array([cx, cy])

    # 計算每個點與圓心之間的距離
    distances = np.linalg.norm(points - center, axis=1)

    # 檢查每個距離是否小於或等於半徑
    results = distances <= radius

    return results


def dissolve_all_point(map_frames):
    # 由於現在是每個小矩形都會有四個點且不相交
    # 因此要找共點，以此更接近圖上的交點
    # 備份點資料
    map_frames_point = map_frames.copy()
    map_all_point = []
    for i in map_frames:
        if len(i) == 5:
            for a in i:
                map_all_point.append(a)
    new_map_frames = []
    for frame in map_frames:
        if len(frame) == 5:
            each_frame = []
            for p in frame:
                results = point_in_circle(map_all_point, p[0], p[1], 10)
                avg_x = 0
                avg_y = 0
                count = 0
                for i in range(len(results)):
                    if results[i]:
                        avg_x += map_all_point[i][0]
                        avg_y += map_all_point[i][1]
                        count += 1
                avg_x /= count
                avg_y /= count
                if [avg_x, avg_y] not in each_frame:
                    each_frame.append([avg_x, avg_y])
            new_map_frames.append(each_frame)
        else:
            new_map_frames.append(frame)
    for i in new_map_frames:
        i.append(i[0])
    # print(new_map_frames)
    return new_map_frames


def output_contours(dst_mean):
    # 根據二值化影像進行邊緣辨識
    contours = cv2.findContours(
        dst_mean, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0][:-1]
    # 找出最大面積的圖框作為外框，用來區分辨識出的邊緣線是否在外框內
    max_contour = get_max_contour(contours)
    # 分別記錄外框內網格且為網格的圖形，框外網格或非網格的圖形
    x_y_w_h, out_contours = map_contours(contours, max_contour)
    # 根據xy座標進行網格順序排序
    x_y_w_h_sorted = xy_sorted(x_y_w_h)
    # 處理網格共點
    x_y_w_h_sorted = dissolve_point(x_y_w_h_sorted)
    # 執行補點
    x_y_w_h_sorted = add_lost_point(x_y_w_h_sorted)
    # 再檢測一次是否所有網格都在外框內
    x_y_w_h_sorted, all_area = block_detection(x_y_w_h_sorted, max_contour)
    # 移除與眾數面積差距過大的網格
    x_y_w_h_sorted = remove_smaller_bigger(x_y_w_h_sorted, all_area)
    # 網格排序
    # x_y_w_h_sorted = xy_count(x_y_w_h_sorted)
    # x_y_w_h_sorted = xy_sorted(x_y_w_h_sorted)
    # 資料轉換為網格端點
    map_frames = []
    for i in x_y_w_h_sorted:
        map_frame = make_square(i[0], i[1], i[2], i[3])
        map_frames.append(map_frame)
    # 移除重疊的網格
    map_frames = overlap_remove(map_frames)
    # 統一網格大小
    # map_frames = uniform_size(map_frames)
    # 再確認一次缺漏網格並進行補點
    map_frames = lost_block(map_frames, max_contour)
    # 例外處理
    outer_frames = outer_detection(
        map_frames, out_contours, max_contour)
    # 最後把兩個資料整理
    for i in outer_frames:
        map_frames.append(i.copy())
    # 計算各contours中心點，用於後續檢測
    each_contours_midpt = []
    for c in contours:
        c_mid = cv2.moments(c)
        c_midpt = (0, 0)
        if c_mid["m00"] != 0:
            c_midpt = (int(c_mid["m10"] / c_mid["m00"]),
                       int(c_mid["m01"] / c_mid["m00"]))  # 各contours中心點
            each_contours_midpt.append(c_midpt)
    # 檢查個網格內是否有其他內容（主要是文字），有則保留該網格，去除無內容網格
    map_frames = inside_frame_detection(map_frames, each_contours_midpt)
    # map_frames_4_trans = map_frames
    # 處理共點
    map_frames_4_trans = dissolve_all_point(map_frames)
    return map_frames, map_frames_4_trans



def inwrite(folder, map_frames, img):
    for i in map_frames:
        frame = np.array([i])
        cv2.drawContours(img, frame, -1, (0, 0, 255), 2)
    cv2.imwrite('static/output/' + folder, img)


def get_frames(picname, folder):
    # 整理輸出成圖
    img, img2 = readpic(picname)
    dst_mean = image_pre(img)
    map_frames, map_frames_4_trans = output_contours(dst_mean)
    # print(map_frames)
    inwrite(folder, map_frames, img2)
    # print(map_frames_4_trans)
    return map_frames, map_frames_4_trans


if __name__ == "__main__":
    get_frames('B-3681-0062-17_i001.jpg', 'B-3681-0062-17_i001.jpg')
