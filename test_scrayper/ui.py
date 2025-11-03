import gradio as gr
from playwright.sync_api import sync_playwright
import time

def search_by_image(image_path, headless_mode):
    """
    アップロードされた画像を使用してメルカリで検索し、結果を返す関数。
    """
    print(image_path)
    result_titles = []
    result_prices = []
    
    if image_path is None:
        return [["画像をアップロードしてください", "-"]]
    
    try:
        with sync_playwright() as p:
            # UIから渡されたheadless_modeを使用
            browser = p.chromium.launch(headless=headless_mode)
            page = browser.new_page()
            page.goto('https://jp.mercari.com/?')
            
            # 画像検索ボタンをクリック
            try:
                # ページが完全に読み込まれるのを待つ
                #page.wait_for_selector('button[aria-label="画像からさがす"]', timeout=10000)
                image_search_button = page.locator('button[aria-label="画像からさがす"]')
                image_search_button.click()
            except Exception as e:
                print(f"画像検索ボタンのクリックエラー: {e}")
                browser.close()
                return [["エラー", "画像検索ボタンが見つかりませんでした。サイトの仕様が変更された可能性があります。"]]

            # Gradioから渡された画像パス（image_path）を使用
            try:
                # ファイル入力が表示されるのを待つ
                #page.wait_for_selector('input[type="file"]', timeout=5000)
                page.set_input_files('input[type="file"]', image_path)
            except Exception as e:
                print(f"ファイル設定エラー: {e}")
                browser.close()
                return [["エラー", "画像アップロード処理に失敗しました。"]]

            
            # 元のコードの待機時間を参考に、検索結果モーダルが表示されるのを待つ
            # 本来は特定のセレクタ（結果のリンクなど）を待つのが望ましい
            try:
                result_selector = 'a[data-location="image_search:similar_looks_modal:item_thumbnail"]'
                page.wait_for_selector(result_selector, timeout=15000) # 検索時間のため長めに設定
            except Exception as e:
                print(f"検索結果の待機タイムアウト: {e}")
                browser.close()
                return [["検索エラー", "類似商品が見つからなかったか、検索に時間がかかりすぎました。"]]

            base_url = 'https://jp.mercari.com'
            
            # 上位3件のリンクを取得
            # locator.all()はリストを返すため、Stale Element対策として先にhrefを取得
            links = page.locator(result_selector).all()[0:5]
            
            item_urls = []
            for link_locator in links:
                href = link_locator.get_attribute('href')
                if href:
                    item_urls.append(base_url + href)

            if not item_urls:
                browser.close()
                return [["検索結果なし", "類似商品が見つかりませんでした。"]]

            # 新しいタブで各商品ページを開いて情報を取得
            for url in item_urls:
                try:
                    with browser.new_page() as new_page:
                        new_page.goto(url)
                        # ページが読み込まれるのを待つ
                        #new_page.wait_for_load_state('domcontentloaded', timeout=10000)
                        
                        # 元のスクリプトのセレクタを使用
                        title = new_page.locator('h1').text_content(timeout=5000)
                        price = new_page.locator('span.currency~span').text_content(timeout=5000)
                        
                        result_titles.append(title if title else "タイトル不明")
                        result_prices.append(f"￥{price}" if price else "価格不明")
                except Exception as e:
                    print(f"商品ページの処理エラー ({url}): {e}")
                    result_titles.append("取得エラー")
                    result_prices.append("-")

            browser.close()
            
    except Exception as e:
        print(f"全体の処理でエラーが発生: {e}")
        # エラーが発生した場合もブラウザを閉じる（念のため）
        if 'browser' in locals() and browser.is_connected():
            browser.close()
        return [["重大なエラー", str(e)]]

    # GradioのDataframe用にデータを整形
    if not result_titles:
        return [["結果が見つかりませんでした", "-"]]
        
    combined_results = []
    for title, price in zip(result_titles, result_prices):
        combined_results.append([title, price])
        
    return combined_results

# --- Gradioインターフェースの定義 ---
iface = gr.Interface(
    fn=search_by_image,
    inputs=[
        gr.Image(type="filepath", label="検索する画像をアップロード"),
        gr.Checkbox(label="ヘッドレスモードで実行 (高速ですが、サイトによっては失敗する場合があります)", value=False)
    ],
    outputs=gr.Dataframe(
        headers=["商品名", "価格"],
        label="検索結果",
        wrap=True,  # 商品名が長い場合に折り返す
        
    ),
    title="メルカリ画像検索 (Playwright & Gradio)",
    description="画像をアップロードすると、メルカリで類似商品を検索し、上位3件の商品名と価格を表示します。",
    allow_flagging="never", # Flagging（フィードバック機能）を無効化
    examples=[
        # ここにサンプルの画像パスを置くことはできないため、空にしておきます
    ]
)

# --- アプリの起動 ---
if __name__ == "__main__":
    print("Gradioアプリを起動します...")
    print("ローカルURL (http://127.0.0.1:7860 など) をブラウザで開いてください。")
    iface.launch()
