from playwright.sync_api import sync_playwright

def fetch_html(url):
    """
    Playwrightを使って指定されたURLのHTMLを取得します。
    """
    with sync_playwright() as p:
        # Chromiumブラウザを起動
        browser = p.chromium.launch(headless=True) # headless=Trueでバックグラウンド実行
        
        # 新しいページを開く
        page = browser.new_page()
        
        try:
            # 指定したURLにアクセス
            page.goto(url) # ページが読み込まれるまで待機
            text=page.locater('.imageContainer__f8ddf3a2').text_content()
            # ページのHTMLコンテンツを取得
            html_content = page.content()
            
            return html_content
            
        except Exception as e:
            print(f"エラーが発生しました: {e}")
            return None
        finally:
            # ブラウザを閉じる
            browser.close()

# --- 実行例 ---
if __name__ == "__main__":
    # 取得したいWebサイトのURL
    target_url = input('URL: ')
    
    print(f"{target_url} からHTMLを取得します...")
    
    html = fetch_html(target_url)
    
    #取得したHTML保存
    with open('output.html','w',encoding='utf-8') as f:
        f.write(html if html else '')
    
    if html:
        print("\n--- 取得したHTML (冒頭部分) ---")
        print(html[:500] + "...") # 長すぎるので冒頭500文字だけ表示
        # print(html) # すべて表示したい場合