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
    

