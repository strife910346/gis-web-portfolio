import os
from flask import Flask, request, Response, send_from_directory
import numpy as np

# 上傳檔案套件
import os
# from flaskapp import app
# from api import callapi, callxcreen, getimage
import urllib.request
from queue import Queue
import time
from werkzeug.utils import secure_filename
import threading
import json
import pathlib
from os.path import join, dirname, realpath

# 網格框運算
import map_scanner
# 六參數轉換
import six_parameters_trans


app = Flask(__name__,
            static_folder="static",  # 靜態檔案的「資料夾」名稱
            static_url_path="/"  # 靜態檔案的對應網址「路徑」
            )

@app.route("/")
def root():
    root = os.path.join(os.path.dirname(
        os.path.abspath(__file__)), "static")
    return send_from_directory(root, "html/index.html")


# 設定允許傳送的檔案類型
ALLOWED_EXTENSIONS = set(['png', 'jpg', 'jpeg'])

@app.route("/uploadImg", methods=['POST'])
def upload_img():
    # 取得檔案位置
    SRC_PATH = pathlib.Path(__file__).parent.resolve()  # SRC_PATH 值為 '/src'
    # 設定上傳檔案位置，UPLOAD_FOLDER 值為 '/src/static/uploads'
    UPLOAD_FOLDER = os.path.join(SRC_PATH, 'static', 'uploads')
    print('UPLOAD_FOLDER', UPLOAD_FOLDER);

    def allowed_file(filename):
        # 檢測檔案格式是否符合設定
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

    try:
        file = request.files['image']
        file_names = []
        file_names.append(file.filename)
        if file.filename != '':
            # 如果讀得到圖片的檔名
            isAllowedExtensions = allowed_file(file.filename)
            if isAllowedExtensions:
                # file.save(file.filename)  # 圖片儲存路徑
                # file.save(os.path.join('/uploads/', file.filename))  # 圖片儲存路徑
                file.save(os.path.join(UPLOAD_FOLDER, file.filename))  # 圖片儲存路徑
                map_frames, map_frames_4_trans = map_scanner.get_frames(file.filename, file.filename)
                return {'states': "success", 'msg': "上傳成功", "img_name": file_names, "map_frames": map_frames_4_trans}
            else:
                return {'states': "error", 'msg': "不支援上傳此副檔名", 'img_name':file_names}
    except BaseException as e:
        return {'states': 'error', 'msg': "{}".format(e)}


@app.route("/transPoint", methods=['POST'])
def point_trans():
    mapframes = request.get_data()
    # print(mapframes)
    mapframes = json.loads(mapframes)
    # print(mapframes)
    mapframes_geojson = six_parameters_trans.affine(mapframes['groundPts'], mapframes['picPts'], mapframes['mapframes'])
    return {'mapframes_geojson':mapframes_geojson}
    # try:
    #     print(request.data)
    #     return {'states': "success", 'msg': "轉換成功", "transGeoJSON": 'test'}
    # except BaseException as e:
    #     return {'states': 'error', 'msg': "{}".format(e)}




app.run(host="0.0.0.0", port=20010)
