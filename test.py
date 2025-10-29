import os
import threading
import time
import requests
from flask import Flask, send_from_directory, render_template_string
from pyngrok import ngrok
from dotenv import load_dotenv
from urllib.parse import urlparse

# .envファイルから環境変数を読み込む
load_dotenv()

# --- 設定 ---
IMG_FILE = "images.jpg"  # ホストする画像ファイル
PORT = 5000              # Flaskが使用するポート
SAVE_DIR = "html_results" # HTMLの保存先ディレクトリ

# --- HTMLテンプレート ---
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>商品画像</title>
    <style>
        body { font-family: sans-serif; text-align: center; margin-top: 50px; background-color: #f0f0f0; }
        h1 { color: #333; }
        p { color: #555; }
        img { max-width: 80%; height: auto; border: 2px solid #ccc; padding: 10px; background-color: white; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
    </style>
</head>
<body>
    <h1>商品画像</h1>
    <p>このページは分析用の画像をホストしています。</p>
    <img src="{{ url_for('serve_image') }}" alt="商品画像">
</body>
</html>
'''

# --- Flaskアプリケーションのセットアップ ---
app = Flask(__name__)

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/image')
def serve_image():
    return send_from_directory('.', IMG_FILE)

def run_flask_app():
    # Flaskサーバーからのログ出力を無効にする
    log = __import__('logging').getLogger('werkzeug')
    log.setLevel(__import__('logging').ERROR)
    app.run(host='0.0.0.0', port=PORT)

# --- HTML取得と保存の機能 ---
def fetch_and_save_html(urls):
    """ URLのリストを受け取り、各ページのHTMLを保存する """
    print("\n--- HTMLの取得を開始します ---")
    os.makedirs(SAVE_DIR, exist_ok=True)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    for i, url in enumerate(urls):
        try:
            print(f"[{i+1}/{len(urls)}] 取得中: {url}")
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()  # HTTPエラーがあれば例外を発生させる

            # URLからファイル名を生成
            parsed_url = urlparse(url)
            domain = parsed_url.netloc.replace('www.', '')
            filename = f"{i:02d}_{domain}.html"
            filepath = os.path.join(SAVE_DIR, filename)

            # UTF-8でHTMLコンテンツを保存
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(response.text)
            print(f"  -> 保存しました: {filepath}")

        except requests.exceptions.RequestException as e:
            print(f"  -> エラー: {e}")
        time.sleep(1) # サーバーに負荷をかけないための待機

    print("\n--- HTMLの取得が完了しました ---")

# --- メイン処理 ---
if __name__ == "__main__":
    public_url = None
    try:
        # パート1: 画像をホストして公開URLを取得
        ngrok_authtoken = os.getenv("NGROK_AUTHTOKEN")
        if not ngrok_authtoken or "あなたの" in ngrok_authtoken:
            print("エラー: NGROK_AUTHTOKENが.envファイルに設定されていません。")
            exit()
        
        ngrok.set_auth_token(ngrok_authtoken)
        public_url = ngrok.connect(PORT)
        
        flask_thread = threading.Thread(target=run_flask_app)
        flask_thread.daemon = True
        flask_thread.start()

        print("=" * 60)
        print(f"画像ホスティングサーバーが起動しました。")
        print(f"公開URL: {public_url}")
        print("=" * 60)
        print("1. 上記のURLをブラウザで開いて画像が表示されることを確認してください。")
        print("2. そのURLを使ってGoogle画像検索などを行い、商品の情報源となるページのURLをコピーしてください。")
        print("\nコピーしたURLを以下に貼り付け、Enterキーを押してください。")
        print("（複数のURLは改行で区切って貼り付けられます）")
        print("-" * 60)

        # パート2: ユーザーからのURL入力を待機
        user_urls = []
        while True:
            line = input()
            if not line:
                break
            user_urls.append(line.strip())

        if not user_urls:
            print("URLが入力されなかったため、処理を終了します。")
        else:
            # パート3: HTMLを取得して保存
            fetch_and_save_html(user_urls)

    except KeyboardInterrupt:
        print("\n処理を中断しました。")
    except Exception as e:
        print(f"予期せぬエラーが発生しました: {e}")
    finally:
        # クリーンアップ処理
        if public_url:
            ngrok.disconnect(public_url)
            print(" * ngrokトンネルを切断しました。")
        print(" * サーバーをシャットダウンしました。")