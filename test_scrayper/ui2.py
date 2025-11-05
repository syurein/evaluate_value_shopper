import gradio as gr
from playwright.sync_api import sync_playwright
import time
import csv
import os
import pandas as pd
import shutil # フォルダ/ファイル操作用
import uuid   # 固有ID生成用
import requests # 画像ダウンロード用

# --- グローバル設定 ---
CSV_FILE = "mercari_results.csv"
QUERY_IMAGE_DIR = "./query_log" # クエリ画像を保存するフォルダ
RESULT_THUMB_DIR = "./result_thumbnails" # 結果サムネイルを保存するフォルダ

# エラー表示用のプレースホルダー画像
ERROR_PLACEHOLDER = "https://via.placeholder.com/150/000000/FFFFFF?text=Error"
# (変更) CSVのヘッダーに task_id を追加
CSV_HEADERS = ["task_id", "query_image_path", "result_title", "result_price_display", "result_price_raw", "result_url", "result_thumb_path"]

# --- 起動時にフォルダ作成 ---
os.makedirs(QUERY_IMAGE_DIR, exist_ok=True)
os.makedirs(RESULT_THUMB_DIR, exist_ok=True)

# --- CSV関連の関数 ---

# (変更) task_id を引数に追加
def save_to_csv(item_details, persistent_query_path, task_id):
    """
    検索結果のリストをCSVファイルに追記保存する関数。
    """
    file_exists = os.path.isfile(CSV_FILE)
    try:
        with open(CSV_FILE, 'a', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            if not file_exists or os.path.getsize(CSV_FILE) == 0:
                writer.writerow(CSV_HEADERS)
            
            for item in item_details:
                # (変更) task_id を先頭に追加
                writer.writerow([
                    task_id,
                    persistent_query_path,
                    item['title'],
                    item['price'],
                    item['raw_price'],
                    item['url'],
                    item['thumb_path'] # ローカルパスを保存
                ])
        print(f"Task {task_id}: {len(item_details)} 件の結果を {CSV_FILE} に保存しました。")
        
    except Exception as e:
        print(f"CSV保存エラー: {e}")

# --- UI制御用のヘルパー関数 ---

def update_task_status(history_list, task_id, new_status):
    """
    タスク履歴リスト (gr.State) のステータスを更新するヘルパー
    """
    updated_history = []
    for task in history_list:
        if task[0] == task_id:
            updated_history.append([task[0], new_status, task[2]]) 
        else:
            updated_history.append(task)
    return updated_history

def download_image(url, save_dir):
    """
    URLから画像をダウンロードし、指定されたディレクトリに保存する。
    (パスを '/' に正規化)
    """
    if not url:
        return ""
    try:
        try:
            basename = os.path.basename(url.split('?')[0])
            if basename.endswith(('.webp@webp', '.jpg@webp', '.png@webp')):
                file_ext = ".jpg" 
            else:
                file_ext = os.path.splitext(basename)[-1]
                
            if not file_ext or len(file_ext) > 5: 
                file_ext = ".jpg"
        except:
            file_ext = ".jpg"
            
        filename = f"thumb_{uuid.uuid4()}{file_ext}"
        save_path = os.path.join(save_dir, filename)
        
        response = requests.get(url, stream=True, timeout=10)
        response.raise_for_status() 
        
        with open(save_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        # (重要) Windowsの '\' を '/' に統一して返す
        save_path = save_path.replace("\\", "/")
        print(f"画像を {save_path} に保存しました。")
        return save_path 
        
    except requests.exceptions.RequestException as e:
        print(f"画像ダウンロードエラー ({url}): {e}")
        return ""

# (新規) Task ID で検索する関数
def get_results_by_task_id(task_id_to_find):
    """
    Task ID をもとにCSVを検索し、結果のテーブル（DataFrame）とステータスメッセージを返す
    """
    output_df = pd.DataFrame(columns=["商品名", "価格"])
    
    if task_id_to_find is None or task_id_to_find == 0:
        return output_df, "IDを入力してください"
    
    try:
        task_id_to_find = int(task_id_to_find)
        if not os.path.isfile(CSV_FILE):
            return output_df, "履歴ファイル (csv) が見つかりません。"
        
        df = pd.read_csv(CSV_FILE)
        
        if 'task_id' not in df.columns:
             return output_df, "CSVに 'task_id' 列がありません。リセットしてください。"

        results = df[df['task_id'] == task_id_to_find]
        
        if results.empty:
            return output_df, f"ID {task_id_to_find} の結果は見つかりませんでした。"
        
        # ユーザーの要望「価格だけ表として」
        output_df = results[["result_title", "result_price_display"]]
        output_df.columns = ["商品名", "価格"] # ヘッダーを日本語に
        
        return output_df, f"ID {task_id_to_find} の検索結果 ({len(output_df)}件)"
    
    except pd.errors.EmptyDataError:
         return output_df, "履歴ファイル (csv) は空です。"
    except Exception as e:
        print(f"ID検索エラー: {e}")
        return output_df, f"エラー: {e}"


# --- Gradio Blocks ---

with gr.Blocks(title="メルカリ画像検索") as iface:
    gr.Markdown(
        """
        # メルカリ画像検索 (ID検索バージョン)
        画像をアップロードすると、キュー（処理待ち）に追加され、順番に処理されます。
        """
    )
    
    # --- 状態管理 (UI全体で共有) ---
    task_history_state = gr.State(value=[])
    next_task_id_state = gr.State(value=1)

    # --- 1. 入力セクション ---
    with gr.Row():
        with gr.Column(scale=1):
            image_input = gr.Image(type="filepath", label="検索する画像をアップロード")
            num_input = gr.Number(label="検索数", value=5, precision=0)
            headless_input = gr.Checkbox(
                label="ヘッドレスモードで実行", 
                value=True
            )
        with gr.Column(scale=2):
             search_btn = gr.Button("検索開始", variant="primary", size="lg")
             # リセットボタン
             reset_btn = gr.Button("履歴を全リセット", variant="stop", size="lg")
             dummy_task_id = gr.Number(visible=False) 

    # --- 2. 出力セクション (タブ) ---
    with gr.Tabs():
        with gr.TabItem("処理ステータス"):
            task_status_df = gr.Dataframe(
                headers=["タスクID", "ステータス", "ファイル名"], 
                label="タスクキュー",
                value=pd.DataFrame(columns=["タスクID", "ステータス", "ファイル名"]),
                interactive=False
            )
            
        with gr.TabItem("今回の検索結果 (画像一覧)"):
            gallery_output = gr.Gallery(
                label="検索結果", 
                show_label=False, 
                object_fit="contain",
                height="auto"
            )
            
        # (変更) Pokedexタブの代わりにID検索タブを設置
        with gr.TabItem("過去の検索結果 (ID検索)"):
            gr.Markdown("「処理ステータス」タブでタスクIDを確認し、番号を入力して検索してください。")
            with gr.Row():
                past_task_id_input = gr.Number(label="タスクID", value=1, precision=0, min_width=50)
                past_search_btn = gr.Button("結果を表示")
            past_status_text = gr.Textbox(label="ステータス", interactive=False)
            past_results_df = gr.Dataframe(
                headers=["商品名", "価格"],
                label="検索結果テーブル",
                wrap=True
            )

    # --- 3. イベント関数 ---

    def add_task_to_queue(image_path, history, next_id):
        if image_path is None:
            print("画像が選択されていません。")
            df_data = pd.DataFrame(history, columns=["タスクID", "ステータス", "ファイル名"])
            return history, next_id, df_data, None 
        
        image_name = os.path.basename(image_path)
        new_task = [next_id, "⏳ 待機中", image_name]
        updated_history = [new_task] + history
        next_id += 1
        df_data = pd.DataFrame(updated_history, columns=["タスクID", "ステータス", "ファイル名"])
        return updated_history, next_id, df_data, new_task[0]


    def search_by_image_main(task_id, history, image_path, num, headless_mode):
        
        if task_id is None:
            print("タスクIDがNoneのため、スキップします。")
            yield gallery_output.value, history, pd.DataFrame(history, columns=["タスクID", "ステータス", "ファイル名"])
            return 

        print(f"Task {task_id}: 処理中...")
        history = update_task_status(history, task_id, "🏃 処理中")
        df_data = pd.DataFrame(history, columns=["タスクID", "ステータス", "ファイル名"])
        
        yield gallery_output.value, history, df_data
        
        try:
            query_filename = f"query_{uuid.uuid4()}_{os.path.basename(image_path)}"
            persistent_query_path = os.path.join(QUERY_IMAGE_DIR, query_filename)
            # (重要) Windowsの '\' を '/' に統一
            persistent_query_path = persistent_query_path.replace("\\", "/")
            shutil.copy(image_path, persistent_query_path)
            print(f"Task {task_id}: クエリ画像を {persistent_query_path} に保存しました。")
        except Exception as e:
            print(f"Task {task_id}: クエリ画像の保存に失敗: {e}")
            status_on_finish = "❌ エラー(画像保存失敗)"
            history = update_task_status(history, task_id, status_on_finish)
            df_data = pd.DataFrame(history, columns=["タスクID", "ステータス", "ファイル名"])
            yield [(ERROR_PLACEHOLDER, f"クエリ画像の保存失敗: {e}")], history, df_data
            return

        gallery_data = []
        status_on_finish = "✅ 完了"

        try:
            print(f"Task {task_id}: Playwright起動...")
            item_details = [] 
            
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=headless_mode)
                page = browser.new_page()
                page.goto('https://jp.mercari.com/?', timeout=20000)
                
                try:
                    page.locator('button[aria-label="画像からさがす"]').click(timeout=10000)
                    page.set_input_files('input[type="file"]', image_path, timeout=10000)
                    result_selector = 'a[data-location="image_search:similar_looks_modal:item_thumbnail"]'
                    page.wait_for_selector(result_selector, timeout=20000)
                except Exception as e:
                    print(f"Task {task_id}: メルカリサイト操作エラー: {e}")
                    raise Exception(f"サイト操作エラー (ボタンクリックや待機タイムアウト)")
                
                base_url = 'https://jp.mercari.com'
                links = page.locator(result_selector).all()[0:int(num)]
                
                item_links_info = []
                for link_locator in links:
                    href = link_locator.get_attribute('href')
                    img_src = link_locator.locator('img').get_attribute('src')
                    if href:
                        item_links_info.append({"url": base_url + href, "thumb_url": img_src if img_src else ""})

                if not item_links_info:
                    print(f"Task {task_id}: 検索結果0件")
                    gallery_data = [(ERROR_PLACEHOLDER, "検索結果なし")]
                else:
                    for item in item_links_info:
                        # download_image が '/' 区切りのパスを返す
                        thumb_local_path = download_image(item['thumb_url'], RESULT_THUMB_DIR)
                        
                        try:
                            with browser.new_page() as new_page:
                                new_page.goto(item['url'], timeout=15000)
                                title = new_page.locator('h1').text_content(timeout=5000)
                                price = new_page.locator('span.currency~span').text_content(timeout=5000)
                                raw_price = price.replace(',', '') if price else "0"
                                formatted_price = f"￥{price}" if price else "価格不明"
                                
                                item_details.append({
                                    "title": title if title else "タイトル不明",
                                    "price": formatted_price,
                                    "raw_price": raw_price,
                                    "url": item['url'],
                                    "thumb_path": thumb_local_path 
                                })
                        except Exception as e:
                            print(f"Task {task_id}: 商品ページ処理エラー: {e}")
                            item_details.append({
                                "title": "取得エラー", "price": "-", "raw_price": "0", 
                                "url": item['url'], 
                                "thumb_path": thumb_local_path
                            })
                
                browser.close()
            
            if item_details:
                # (変更) save_to_csv に task_id を渡す
                save_to_csv(item_details, persistent_query_path, task_id)
            
            if not item_details:
                 gallery_data = [(ERROR_PLACEHOLDER, "検索結果が見つかりませんでした")]
            else:
                # Galleryには生のパス ( /file= 無し) を渡す
                gallery_data = []
                for item in item_details:
                    img_path = item['thumb_path'] if item['thumb_path'] and os.path.exists(item['thumb_path']) else ERROR_PLACEHOLDER
                    caption = f"{item['title']}\n{item['price']}"
                    gallery_data.append((img_path, caption))

            print(f"Task {task_id}: 正常に完了")

        except Exception as e:
            print(f"Task {task_id}: 全体の処理でエラーが発生: {e}")
            if 'browser' in locals() and 'browser' in locals() and locals()['browser'].is_connected():
                locals()['browser'].close()
            
            gallery_data = [(ERROR_PLACEHOLDER, f"重大なエラーが発生しました: {str(e)}")]
            status_on_finish = "❌ エラー" 

        
        history = update_task_status(history, task_id, status_on_finish)
        df_data = pd.DataFrame(history, columns=["タスクID", "ステータス", "ファイル名"])
        
        yield gallery_data, history, df_data

    # (変更) リセットボタンの処理
    def reset_all_data():
        print("リセット処理を開始します...")
        try:
            if os.path.isfile(CSV_FILE):
                os.remove(CSV_FILE)
            
            if os.path.isdir(QUERY_IMAGE_DIR):
                shutil.rmtree(QUERY_IMAGE_DIR)
            
            if os.path.isdir(RESULT_THUMB_DIR):
                shutil.rmtree(RESULT_THUMB_DIR)
            
            # フォルダを再作成
            os.makedirs(QUERY_IMAGE_DIR, exist_ok=True)
            os.makedirs(RESULT_THUMB_DIR, exist_ok=True)
            
            print("履歴は正常にリセットされました。")
        except Exception as e:
            print(f"リセット処理中にエラーが発生: {e}")
        
        # UIコンポーネントを空にする
        empty_status_df = pd.DataFrame(columns=["タスクID", "ステータス", "ファイル名"])
        empty_results_df = pd.DataFrame(columns=["商品名", "価格"])
        
        # (変更) 5つのコンポーネントの値をリセット
        return (
            [],                          # 1. gallery_output
            [],                          # 2. task_history_state
            empty_status_df,             # 3. task_status_df
            empty_results_df,            # 4. past_results_df (ID検索タブのテーブル)
            "履歴がリセットされました。"   # 5. past_status_text (ID検索タブのステータス)
        )

    # --- 4. イベントリスナー (検索) ---
    click_event = search_btn.click(
        fn=add_task_to_queue,
        inputs=[image_input, task_history_state, next_task_id_state],
        outputs=[task_history_state, next_task_id_state, task_status_df, dummy_task_id]
    )
    
    click_event.then(
        fn=search_by_image_main,
        inputs=[dummy_task_id, task_history_state, image_input, num_input, headless_input],
        # (変更) outputs から pokedex_gallery を削除
        outputs=[
            gallery_output,
            task_history_state,
            task_status_df
        ]
    )

    # --- 5. イベントリスナー (ID検索) ---
    past_search_btn.click(
        fn=get_results_by_task_id,
        inputs=[past_task_id_input],
        outputs=[past_results_df, past_status_text]
    )

    # --- 6. イベントリスナー (リセット) ---
    reset_btn.click(
        fn=reset_all_data,
        inputs=[],
        # (変更) outputs を新しいUI構成に合わせる
        outputs=[
            gallery_output,
            task_history_state,
            task_status_df,
            past_results_df,
            past_status_text
        ]
    )


# --- アプリの起動 ---
if __name__ == "__main__":
    print("Gradioアプリを起動します...")
    print(f"クエリ画像は {QUERY_IMAGE_DIR} に保存されます。")
    print(f"結果サムネイルは {RESULT_THUMB_DIR} に保存されます。")
    print(f"結果は {CSV_FILE} に保存されます。")
    print("ローカルURL (http://127.0.0.1:7860 など) をブラウザで開いてください。")
    
    # (重要) allowed_paths は 起動に必要です
    iface.queue().launch(share=True, allowed_paths=[QUERY_IMAGE_DIR, RESULT_THUMB_DIR])