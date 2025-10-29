import requests
import json
import os 
import dotenv
dotenv.load_dotenv()

# 検索したい画像のURL
image_url_to_search = "https://068e2e41bc88.ngrok-free.app/image"#動的に変わるngrokのURLをここに貼り付けてください

# SerpApiのエンドポイント
api_url = "https://serpapi.com/search.json"

# APIに送信するパラメータ
params = {
    "engine": "google_lens",
    "url": image_url_to_search,
    "api_key": os.getenv('API') # あなたのSerpApi APIキー
}

try:
    # GETリクエストを実行
    response = requests.get(api_url, params=params)
    
    # エラーがあれば例外を発生させる
    response.raise_for_status() 
    
    # 結果をJSON (Pythonの辞書) に変換
    results = response.json()

    # 'visual_matches' があれば取得
    if "visual_matches" in results:
        print(f"「{image_url_to_search}」の検索結果:\n")
        print(json.dumps(results["visual_matches"], indent=2, ensure_ascii=False))
    else:
        print("検索結果に 'visual_matches' が見つかりませんでした。")
        if "error" in results:
            print(f"エラー: {results['error']}")

except requests.exceptions.HTTPError as http_err:
    print(f"HTTPエラーが発生しました: {http_err}")
except requests.exceptions.RequestException as req_err:
    print(f"リクエストエラーが発生しました: {req_err}")
except Exception as e:
    print(f"その他のエラーが発生しました: {e}")