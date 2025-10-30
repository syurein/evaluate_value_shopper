from dotenv import load_dotenv
from bs4 import BeautifulSoup
import gemini_client
from playwright.sync_api import sync_playwright
import time
import requests
import json
from urllib.parse import urlparse
import os

# .envファイルから環境変数を読み込む
load_dotenv()

# --- データ収集 & 分析 本体 ---
def search_similar_images(image_url):
    api_key = os.getenv('API')
    if not api_key:
        raise ValueError("SerpApiのAPIキーが.envファイルに設定されていません。")
    params = {"engine": "google_lens", "url": image_url, "api_key": api_key}
    response = requests.get("https://serpapi.com/search.json", params=params)
    response.raise_for_status()
    results = response.json()
    print(results)
    return [match['link'] for match in results.get("visual_matches", []) if 'link' in match]

def scrape_website_text(url):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    page_content = None
    body_text = None
    found_price = None
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        if 'text/html' in response.headers.get('Content-Type', ''):
            page_content = response.content
    except requests.exceptions.RequestException:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(url, timeout=60000)
                page_content = page.content()
                browser.close()
        except Exception:
            return {'text': None, 'price': None}

    if page_content:
        soup = BeautifulSoup(page_content, 'lxml')
        if "amazon.co.jp" in url:
            price_element = soup.find(class_="a-price-whole")
            if price_element:
                found_price = price_element.get_text(strip=True).replace(',', '').replace('￥', '')
        for el in soup(['script', 'style', 'header', 'footer', 'nav', 'aside']):
            el.decompose()
        body_text = soup.body.get_text(separator='\n', strip=True)
    return {'text': body_text, 'price': found_price}

def summarize_text(text, url):
    prompt = f"以下のウェブサイトのコンテンツを、商品情報とその商品の名前に焦点を当てて日本語で要約してください。アマゾンのページ等だったら商品名をちゃんと抜き出して\nURL: {url}\nコンテンツ：\n---\n{text[:4000]}\n---\n要約："
    summary = gemini_client.ask_text(prompt)
    return None if not summary or "エラー" in summary else summary

def analyze_image(image_path):
    prompt = "この画像に写っている商品の情報を分析してください。特に、商品の推定価格、ジャンル、そして特徴を詳細に説明してください。不明な点があっても、必ず画像から読み取れる情報に基づいて最も可能性の高い値を推測し、記述してください。'不明'や'判断不可'といった回答はしないでください。"
    analysis = gemini_client.ask_vision(image_path, prompt)
    return None if "エラー" in analysis else analysis

def analyze_product_info(summaries, image_analysis, scraped_urls, exact_prices):
    prompt_parts = ["# 指示", "以下の情報源を統合し、商品情報を分析してください。\n全ての項目に対して、提供された情報から最も確からしいと判断できる値を必ず推測して埋めてください。'不明'という回答は許可しません。\n分析後、指定されたJSON形式に従って、情報のみを出力してください。他のテキストは一切含めないでください。"]
    if exact_prices:
        price_info = "\n- ".join([f"{price}円" for price in exact_prices])
        prompt_parts.append(f"\n# 正確な価格情報\n以下の価格は、Webサイトから直接抽出された信頼性の高い価格です。最終的な推定価格を決定する際に、この情報を最優先で考慮してください。\n- {price_info}")
    if image_analysis:
        prompt_parts.append(f"\n# AIによる画像分析\n{image_analysis}")
    if summaries:
        combined_summary = "\n".join([f"--- サイト {i+1} ({url}) の要約 ---\n{s}" for i, (s, url) in enumerate(zip(summaries, scraped_urls))])
        prompt_parts.append(f"\n# 複数のウェブサイト要約\n{combined_summary}")

    json_example = {
        "product_name": "商品名 (最も適切と思われるもの)",
        "estimated_price": "推定価格 (範囲でも可、例: '10,000円～15,000円')",
        "genre": "商品のジャンル (例: 'スニーカー', 'ハンドバッグ')",
        "features": ["商品の主な特徴を箇条書きのリストで3〜5つ"]
    }
    if image_analysis:
        json_example["image_analysis_summary"] = "AIによる画像分析の要約"
    if summaries:
        json_example["source_urls"] = ["https://example.com/source1"]

    prompt_parts.append("\n# 出力形式 (JSONのみ)\n```json\n" + json.dumps(json_example, indent=2, ensure_ascii=False) + "\n```")
    prompt = "\n".join(prompt_parts)
    result_text = gemini_client.ask_text(prompt)
    try:
        first_brace = result_text.find('{')
        last_brace = result_text.rfind('}')
        if first_brace != -1 and last_brace > first_brace:
            json_str = result_text[first_brace:last_brace+1]
            data = json.loads(json_str)
            if scraped_urls:
                data['source_urls'] = scraped_urls
            return data
        raise ValueError("LLMの応答からJSONオブジェクトを抽出できませんでした。")
    except (json.JSONDecodeError, ValueError) as e:
        return {"error": f"JSON解析エラー: {e}", "raw_data": result_text}

def run_analysis(image_path, image_filename, public_url, mode, web_page_num):
    try:
        image_analysis = None
        summaries, scraped_urls, exact_prices = [], [], []

        if mode == "通常モード":
            image_analysis = analyze_image(image_path)
            if not image_analysis: raise Exception("Geminiによる画像分析に失敗")
        elif mode == "高速モード":
            print("高速モード選択: 画像分析をスキップ")
            pass
        
        # app.pyから渡されたURLとファイル名で画像URLを組み立て
        image_url = f"{public_url}/image/{image_filename}"
        print(f"Using image URL: {image_url}")

        similar_image_urls = search_similar_images(image_url)
        if not similar_image_urls: raise Exception("類似画像が見つかりませんでした")

        EXCLUDE_DOMAINS = ["shutterstock.com", "apkpure.com", "facebook.com", "buzzfeed.com", "istockphoto.com"]
        filtered_urls = [u for u in similar_image_urls if not any(ex in urlparse(u).netloc for ex in EXCLUDE_DOMAINS)]
        
        priority_urls = [u for u in filtered_urls if "amazon.co.jp" in u or "jp.mercari.com" in u]
        other_urls = [u for u in filtered_urls if u not in priority_urls]
        prioritized_urls = priority_urls + other_urls

        for url in prioritized_urls[:int(web_page_num)]:
            scraped_data = scrape_website_text(url)
            text = scraped_data['text']
            price = scraped_data['price']
            if price:
                exact_prices.append(price)
            if text:
                summary = summarize_text(text, url)
                if summary:
                    summaries.append(summary)
                    scraped_urls.append(url)
            time.sleep(1)
        
        if not summaries: raise Exception("ウェブサイトから有効な情報を収集できませんでした")

        final_json = analyze_product_info(summaries, image_analysis, scraped_urls, exact_prices)
        if "error" in final_json:
            raise Exception(f"最終分析エラー: {final_json['raw_data']}")
        
        return final_json

    except Exception as e:
        return {"error": str(e)}
