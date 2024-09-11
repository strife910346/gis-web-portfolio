def affine_fit(from_pts, to_pts, trans_pts):
    q = from_pts
    p = to_pts
    if len(q) != len(p) or len(q) < 3 or len(p) < 3:
        print("輸入陣列點數不相同")
        return "輸入陣列點數不相同"

    dim = len(q[0])
    if len(q) < dim:
        print('點數小於維度')
        return '點數小於維度'
    return dim
    
if __name__ == "__main__":
    loc_point = [[108,22], [112,22],[110,18]]
    pic_point = [[1776,1506], [4690,1500], [3250, 4217]]
    test_point = [[0,0]]
    test = affine_fit(loc_point,pic_point,test_point)
    