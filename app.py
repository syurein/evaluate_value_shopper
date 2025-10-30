from flask import Flask, render_template, request, jsonify, send_from_directory
from pyngrok import ngrok
from dotenv import load_dotenv
import processing
import os
import uuid

# .envから環境変数を読み込み
load_dotenv()

app = Flask(__name__)

# --- グローバル変数 ---
public_url = None
TEMP_DIR = "static/temp"

# --- エンドポイント ---
@app.route('/')
def index():
    """メインのUIページをレンダリングする"""
    return render_template('index.html')

@app.route('/image/<filename>')
def serve_image(filename):
    """一時保存された画像を配信する"""
    return send_from_directory(os.path.abspath(TEMP_DIR), filename)

import base64

@app.route('/analyze', methods=['POST'])
def analyze():
    """画像と設定を受け取り、分析を実行して結果をJSONで返す"""
    global public_url
    if 'image' not in request.files:
        return jsonify({"error": "画像ファイルが見つかりません"}), 400

    file = request.files['image']
    mode = request.form.get('mode', '通常モード')
    web_page_num = int(request.form.get('webPageNum', 5))

    # 画像を読み込んでBase64エンコード
    image_data = file.stream.read()
    base64_image = base64.b64encode(image_data).decode('utf-8')
    
    # ストリームのポインタをリセットしてファイルを保存できるようにする
    file.stream.seek(0)
    
    # 一意なファイル名を生成して画像を一時保存
    filename = f"{uuid.uuid4()}.jpg"
    image_path = os.path.join(TEMP_DIR, filename)
    
    # ディレクトリが存在しない場合は作成
    if not os.path.exists(TEMP_DIR):
        os.makedirs(TEMP_DIR)
        
    file.save(image_path)

    result = {}
    try:
        # processingモジュールの分析関数を呼び出す
        result = processing.run_analysis(
            image_path=image_path,
            image_filename=filename,
            public_url=public_url,
            mode=mode,
            web_page_num=web_page_num
        )
    except Exception as e:
        result = {"error": f"分析中にエラーが発生しました: {str(e)}"}
    finally:
        # 一時ファイルを削除
        if os.path.exists(image_path):
            os.remove(image_path)
    
    # 結果にBase64画像を追加
    if 'error' not in result:
        result['uploaded_image'] = f"data:image/jpeg;base64,{base64_image}"
            
    return jsonify(result)

# --- アプリケーション起動 ---
if __name__ == '__main__':
    # 一時ディレクトリを作成
    if not os.path.exists(TEMP_DIR):
        os.makedirs(TEMP_DIR)

    # ngrokの認証トークンを設定
    ngrok_authtoken = os.getenv("NGROK_AUTHTOKEN")
    if not ngrok_authtoken or "あなたの" in ngrok_authtoken:
        raise ValueError("NGROK_AUTHTOKENが.envファイルに設定されていません。")
    ngrok.set_auth_token(ngrok_authtoken)

    # Flaskアプリを起動するポート
    port = 5000

    # ngrokトンネルを確立
    public_url = ngrok.connect(port).public_url
    print(f" * ngrok tunnel \"{public_url}\" -> \"http://127.0.0.1:{port}\"")

    # Flaskアプリを起動
    app.run(host='0.0.0.0', port=port)
