import os
from flask import Flask, request, Response, send_from_directory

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
    # 設定上傳檔案位置，UPLOAD_FOLDER 值為 '/static/uploads'
    # UPLOAD_FOLDER = os.path.join(SRC_PATH, 'static', 'uploads')
    UPLOAD_FOLDER = join(dirname(realpath(__file__)), 'static/uploads/')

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
                # file.save(app.config['UPLOAD_FOLDER'] + file.filename)  # 圖片儲存路徑
                file.save(os.path.join(UPLOAD_FOLDER, file.filename))  # 圖片儲存路徑
                map_frames = map_scanner.get_frames(file.filename, file.filename)
                return {'states': "success", 'msg': "上傳成功", "img_name": file_names, "map_frames": map_frames}
            else:
                return {'states': "error", 'msg': "不支援上傳此副檔名", 'img_name':file_names}
    except BaseException as e:
        isAllowedExtensions = allowed_file(request.files['image'].filename)
        print(isAllowedExtensions)
        return {'states': 'error', 'msg': "{}".format(e)}


app.run(host="0.0.0.0", port=20010)
