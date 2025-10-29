

import os
import threading
import time
import requests
import json
from flask import Flask, send_from_directory, render_template_string
from pyngrok import ngrok
from dotenv import load_dotenv
from bs4 import BeautifulSoup
import gemini_client

# .envファイルから環境変数を読み込む
load_dotenv()

# --- 設定 ---
IMG_FILE = "images.jpg"  # ホストする画像ファイル
PORT = 5000              # Flaskが使用するポート

# --- HTMLテンプレート ---
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>商品画像</title>
</head>
<body>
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
    log = __import__('logging').getLogger('werkzeug')
    log.setLevel(__import__('logging').ERROR)
    app.run(host='0.0.0.0', port=PORT)

def get_image_public_url():
    """Flaskで画像をホストし、ngrokで公開URLを取得する"""
    ngrok_authtoken = os.getenv("NGROK_AUTHTOKEN")
    if not ngrok_authtoken or "あなたの" in ngrok_authtoken:
        print("エラー: NGROK_AUTHTOKENが.envファイルに設定されていません。")
        return None, None

    try:
        ngrok.set_auth_token(ngrok_authtoken)
        public_url = ngrok.connect(PORT)
        
        flask_thread = threading.Thread(target=run_flask_app)
        flask_thread.daemon = True
        flask_thread.start()
        
        print(f"画像ホスティングサーバー起動中...")
        print(f"公開URL: {public_url}")
        return public_url, public_url
    except Exception as e:
        print(f"ngrokの起動中にエラーが発生しました: {e}")
        return None, None

def search_similar_images(image_url):
    """SerpApiを使って類似画像を検索し、URLリストを返す"""
    print(f"類似画像の検索を開始します: {image_url}")
    api_key = os.getenv('API')
    if not api_key:
        print("エラー: SerpApiのAPIキーが.envファイルに設定されていません。")
        return []

    api_url = "https://serpapi.com/search.json"
    params = {
        "engine": "google_lens",
        "url": image_url,
        "api_key": api_key
    }

    try:
        response = requests.get(api_url, params=params)
        response.raise_for_status()
        results = response.json()

        if "visual_matches" in results:
            urls = [match['link'] for match in results['visual_matches'] if 'link' in match]
            print(f"{len(urls)}件の類似画像URLが見つかりました。")
            return urls
        else:
            print("検索結果に 'visual_matches' が見つかりませんでした。")
            return []
    except requests.exceptions.RequestException as e:
        print(f"SerpApiへのリクエスト中にエラーが発生しました: {e}")
        return []

def scrape_website_text(url):
    """URLからウェブサイトのテキストコンテンツを抽出する"""
    print(f"スクレイピング中: {url}")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'lxml')
        
        # 主要なテキストコンテンツを抽出 (bodyタグ全体)
        body_text = soup.body.get_text(separator='\n', strip=True)
        return body_text
    except requests.exceptions.RequestException as e:
        print(f"  -> スクレイピングエラー: {e}")
        return None

def summarize_text(text, url):
    """Geminiを使ってテキストを要約する"""
    print(f"  -> Geminiで要約中...")
    prompt = f"""以下のウェブサイトのコンテンツを、商品情報に焦点を当てて日本語で要約してください。
URL: {url}
コンテンツ：
---
{text[:4000]} 
---
要約：
"""
    summary = gemini_client.ask_text(prompt)
    return summary

def analyze_product_info(summaries):
    """複数の要約から商品情報を抽出し、JSONで返す"""
    print("\n最終分析をGeminiに依頼します...")
    
    combined_summary = "\n".join(f"--- サイト {i+1} の要約 ---\n{s}" for i, s in enumerate(summaries))
    
    prompt = f"""以下の複数のウェブサイトの要約から、商品の情報を分析してください。
分析後、以下の情報をJSON形式で出力してください。

- "product_name": 商品名 (最も適切と思われるもの)
- "estimated_price": 推定価格 (範囲でも可、例: "10,000円～15,000円")
- "genre": 商品のジャンル (例: "スニーカー", "ハンドバッグ")
- "features": 商品の主な特徴を箇条書きのリストで3〜5つ

--- 複数の要約 ---
{combined_summary}
---

--- 出力形式 (JSON) ---
"""
    
    result_text = gemini_client.ask_text(prompt)
    
    # Geminiの出力からJSON部分を抽出
    try:
        # ```json ... ``` のようなマークダウン形式を想定
        json_part = result_text.strip().split('```json')[1].split('```')[0]
        return json.loads(json_part)
    except (IndexError, json.JSONDecodeError) as e:
        print(f"JSONの解析に失敗しました: {e}")
        print(f"Geminiからの生データ: \n{result_text}")
        return {"error": "JSONの解析に失敗しました", "raw_data": result_text}


def main():
    public_url = None
    try:
        # 1. 画像をホストして公開URLを取得
        public_url, ngrok_process = get_image_public_url()
        if not public_url:
            return

        # 2. 類似画像を検索してURLリストを取得
        image_page_url = f"{public_url}" # /imageは不要な場合があるためルートを使用
        similar_image_urls = search_similar_images(image_page_url)
        if not similar_image_urls:
            print("類似画像が見つからなかったため、処理を終了します。")
            return

        # 3. 各URLをスクレイピングして要約
        summaries = []
        for url in similar_image_urls[:5]: # 上位5件に絞る
            text = scrape_website_text(url)
            if text:
                summary = summarize_text(text, url)
                if not summary.startswith("エラー"):
                    summaries.append(summary)
            time.sleep(1) # 礼儀正しいスクレイピング

        if not summaries:
            print("有効な要約が得られなかったため、処理を終了します。")
            return

        # 4. 全体の要約から商品情報を分析
        final_json = analyze_product_info(summaries)

        print("\n--- 最終分析結果 ---")
        print(json.dumps(final_json, indent=2, ensure_ascii=False))

    except Exception as e:
        print(f"メイン処理で予期せぬエラーが発生しました: {e}")
    finally:
        # 5. クリーンアップ
        if public_url:
            print("\nクリーンアップ処理を実行します...")
            ngrok.disconnect(public_url)
            print(" * ngrokトンネルを切断しました。")
        print("処理を終了します。")


if __name__ == "__main__":
    main()
