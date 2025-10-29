import os
import threading
import time
import requests
import json
import re
from flask import Flask, send_from_directory, render_template_string
from pyngrok import ngrok
from dotenv import load_dotenv
from bs4 import BeautifulSoup
import gemini_client
from playwright.sync_api import sync_playwright
import gradio as gr
from PIL import Image
from urllib.parse import urlparse

# .envファイルから環境変数を読み込む
load_dotenv()

# --- グローバル変数 ---
IMG_FILE = "temp_image.jpg"
PORT = 5000
flask_thread = None
public_url = None

# --- Flask & ngrok ---
app = Flask(__name__)

@app.route('/')
def index():
    return render_template_string('<!DOCTYPE html><html><body><img src="/image"></body></html>')

@app.route('/image')
def serve_image():
    return send_from_directory('.', IMG_FILE)

def run_flask_app():
    log = __import__('logging').getLogger('werkzeug')
    log.setLevel(__import__('logging').ERROR)
    app.run(host='0.0.0.0', port=PORT)

def start_server_and_get_url():
    global flask_thread, public_url
    for tunnel in ngrok.get_tunnels():
        ngrok.disconnect(tunnel.public_url)
    
    ngrok_authtoken = os.getenv("NGROK_AUTHTOKEN")
    if not ngrok_authtoken or "あなたの" in ngrok_authtoken:
        raise ValueError("NGROK_AUTHTOKENが.envファイルに設定されていません。")
    ngrok.set_auth_token(ngrok_authtoken)
    
    public_url = ngrok.connect(PORT).public_url
    if flask_thread is None or not flask_thread.is_alive():
        flask_thread = threading.Thread(target=run_flask_app)
        flask_thread.daemon = True
        flask_thread.start()
    return f"{public_url}/image"

# --- データ収集 & 分析 ---
def search_similar_images(image_url):
    api_key = os.getenv('API')
    if not api_key:
        raise ValueError("SerpApiのAPIキーが.envファイルに設定されていません。")
    params = {"engine": "google_lens", "url": image_url, "api_key": api_key}
    response = requests.get("https://serpapi.com/search.json", params=params)
    response.raise_for_status()
    results = response.json()
    return [match['link'] for match in results.get("visual_matches", []) if 'link' in match]

def scrape_website_text(url):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        if 'text/html' in response.headers.get('Content-Type', ''):
            soup = BeautifulSoup(response.content, 'lxml')
            return soup.body.get_text(separator='\n', strip=True)
    except requests.exceptions.RequestException:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(url, timeout=60000)
                content = page.content()
                browser.close()
                soup = BeautifulSoup(content, 'lxml')
                for el in soup(['script', 'style', 'header', 'footer', 'nav', 'aside']): el.decompose()
                return soup.body.get_text(separator='\n', strip=True)
        except Exception: return None
    return None

def summarize_text(text, url):
    prompt = f"以下のウェブサイトのコンテンツを、商品情報に焦点を当てて日本語で要約してください。\nURL: {url}\nコンテンツ：\n---\n{text[:4000]}\n---\n要約："
    summary = gemini_client.ask_text(prompt)
    return None if not summary or "エラー" in summary else summary

def analyze_image(image_path):
    prompt = "この画像に写っている商品の情報を分析してください。特に、商品の推定価格、ジャンル、そして特徴を詳細に説明してください。"
    analysis = gemini_client.ask_vision(image_path, prompt)
    return None if "エラー" in analysis else analysis

def analyze_product_info(summaries, image_analysis, scraped_urls):
    combined_summary = "\n".join(f"--- サイト {i+1} ({url}) の要約 ---\n{s}" for i, (s, url) in enumerate(zip(summaries, scraped_urls)))
    prompt = f"""# 指示
以下の「AIによる画像分析」と「複数のウェブサイト要約」を統合し、商品情報を分析してください。
分析後、指定されたJSON形式に従って、情報のみを出力してください。他のテキストは一切含めないでください。

# AIによる画像分析
{image_analysis}

# 複数のウェブサイト要約
{combined_summary}

# 出力形式 (JSONのみ)
```json
{{
  "product_name": "商品名 (最も適切と思われるもの)",
  "estimated_price": "推定価格 (範囲でも可、例: '10,000円～15,000円')",
  "genre": "商品のジャンル (例: 'スニーカー', 'ハンドバッグ')",
  "features": [
    "商品の主な特徴を箇条書きのリストで3〜5つ"
  ],
  "image_analysis_summary": "AIによる画像分析の要約",
  "source_urls": [
    "https://example.com/source1",
    "https://example.com/source2"
  ]
}}
```"""
    result_text = gemini_client.ask_text(prompt)
    try:
        # Find the first '{' and last '}' to extract the JSON object
        first_brace = result_text.find('{')
        last_brace = result_text.rfind('}')
        
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            json_str = result_text[first_brace:last_brace+1]
            data = json.loads(json_str)
            data['source_urls'] = scraped_urls # Ensure the correct URLs are in the final object
            return data
        
        raise ValueError("LLMの応答からJSONオブジェクトを抽出できませんでした。")
    except (json.JSONDecodeError, ValueError) as e:
        return {"error": f"JSON解析エラー: {e}", "raw_data": result_text}

# --- Gradio Process ---
def process_image(image, progress=gr.Progress(track_tqdm=True)):
    try:
        # 0. 初期化
        yield {
            status_output: gr.update(value="分析を開始します..."),
            product_name_output: gr.update(value=""),
            estimated_price_output: gr.update(value=""),
            genre_output: gr.update(value=""),
            features_output: gr.update(value=""),
            image_analysis_summary_output: gr.update(value=""),
            source_urls_output: gr.update(value="")
        }

        # 1. 画像保存 & サーバー起動
        progress(0.1, desc="画像サーバーを起動中...")
        img = Image.fromarray(image)
        img.save(IMG_FILE)
        image_url = start_server_and_get_url()
        yield {status_output: gr.update(value="ステップ1/5: 画像サーバー起動完了")}

        # 2. 画像自体の分析
        progress(0.2, desc="画像をAIで分析中...")
        image_analysis = analyze_image(IMG_FILE)
        if not image_analysis: raise Exception("Geminiによる画像分析に失敗")
        yield {status_output: gr.update(value="ステップ2/5: 画像の直接分析完了")}

        # 3. 類似画像検索
        progress(0.4, desc="類似画像をウェブ検索中...")
        similar_image_urls = search_similar_images(image_url)
        if not similar_image_urls: raise Exception("類似画像が見つかりませんでした")
        yield {status_output: gr.update(value="ステップ3/5: 類似画像の検索完了")}

        # 4. サイト情報収集
        progress(0.6, desc="関連サイトの情報を収集中...")
        EXCLUDE_DOMAINS = ["shutterstock.com", "apkpure.com", "facebook.com", "buzzfeed.com", "istockphoto.com"]
        summaries, scraped_urls = [], []
        filtered_urls = [u for u in similar_image_urls if not any(ex in urlparse(u).netloc for ex in EXCLUDE_DOMAINS)]

        for i, url in enumerate(filtered_urls[:5]):
            progress(0.6 + (i * 0.04), desc=f"関連サイト収集中 ({i+1}/5): {url}")
            text = scrape_website_text(url)
            if text:
                summary = summarize_text(text, url)
                if summary:
                    summaries.append(summary)
                    scraped_urls.append(url)
            time.sleep(1)
        
        if not summaries: raise Exception("ウェブサイトから有効な情報を収集できませんでした")
        yield {status_output: gr.update(value="ステップ4/5: 関連サイトの情報収集完了")}

        # 5. 最終分析
        progress(0.9, desc="最終的な商品情報をAIで生成中...")
        final_json = analyze_product_info(summaries, image_analysis, scraped_urls)
        if "error" in final_json:
            raise Exception(f"最終分析エラー: {final_json['raw_data']}")
        yield {status_output: gr.update(value="ステップ5/5: 全ての分析が完了しました！")}
        
        # 結果をUIに反映
        yield {
            product_name_output: gr.update(value=final_json.get("product_name", "N/A")),
            estimated_price_output: gr.update(value=final_json.get("estimated_price", "N/A")),
            genre_output: gr.update(value=final_json.get("genre", "N/A")),
            features_output: gr.update(value="- " + "\n- ".join(final_json.get("features", []))),
            image_analysis_summary_output: gr.update(value=final_json.get("image_analysis_summary", "N/A")),
            source_urls_output: gr.update(value="\n".join([f"- [{url}]({url})" for url in final_json.get("source_urls", [])]))
        }

    except Exception as e:
        yield {status_output: gr.update(value=f"エラーが発生しました: {e}")}
    finally:
        global public_url
        if public_url:
            for tunnel in ngrok.get_tunnels(): ngrok.disconnect(tunnel.public_url)
            public_url = None

# --- Gradio UI ---
with gr.Blocks(theme=gr.themes.Soft()) as demo:
    gr.Markdown("<h1>商品画像評価ツール</h1><p>画像をアップロードすると、AIが類似画像を検索・分析し、商品の価格、ジャンル、特徴を推定します。</p>")
    with gr.Row():
        with gr.Column(scale=1):
            image_input = gr.Image(type="numpy", label="商品画像をアップロード")
            submit_button = gr.Button("分析開始", variant="primary")
            status_output = gr.Textbox(label="進捗状況", lines=1, interactive=False)
        with gr.Column(scale=2):
            gr.Markdown("## 分析結果")
            product_name_output = gr.Textbox(label="商品名", interactive=False)
            estimated_price_output = gr.Textbox(label="推定価格", interactive=False)
            genre_output = gr.Textbox(label="ジャンル", interactive=False)
            features_output = gr.Markdown(label="主な特徴")
            image_analysis_summary_output = gr.Markdown(label="AIによる画像分析の要約")
            source_urls_output = gr.Markdown(label="情報源URL")

    outputs = [
        status_output, product_name_output, estimated_price_output, genre_output, 
        features_output, image_analysis_summary_output, source_urls_output
    ]
    submit_button.click(fn=process_image, inputs=image_input, outputs=outputs)

if __name__ == "__main__":
    demo.launch()