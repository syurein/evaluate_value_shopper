# main.py

# 作成したモジュールをインポート
import gemini_client
import time

# --- 1. テキストのみの質問 ---
print("--- テキストのみのテスト (ask_text) ---")
question_1 = "自己紹介してください。"
answer_1 = gemini_client.ask_text(question_1)
print(f"質問: {question_1}")
print(f"回答:\n{answer_1}")
print("-" * 30 + "\n")


# --- 2. 画像とテキストの質問 ---
print("--- 画像とテキストのテスト (ask_vision) ---")
# ※ 'my_image.jpg' の部分は、ご自身で用意した画像ファイル名に置き換えてください
image_file_path = "my_image.jpg" 
question_2 = "この画像に写っているものについて、面白いキャッチコピーを考えてください。"

try:
    # 画像が存在するか簡易チェック
    with open(image_file_path, "rb") as f:
        pass
    
    answer_2 = gemini_client.ask_vision(image_file_path, question_2)
    print(f"画像: {image_file_path}")
    print(f"質問: {question_2}")
    print(f"回答:\n{answer_2}")

except FileNotFoundError:
    print(f"エラー: テスト画像 '{image_file_path}' が見つかりません。")
    print("テストを実行するには、画像を同じディレクトリに配置してください。")

print("-" * 30 + "\n")


# --- 3. (おまけ) ストリーミングのテスト ---
print("--- ストリーミングのテスト (ask_text_stream) ---")
question_3 = "Hachinohe National College of Technologyについて3行で教えて。"
gemini_client.ask_text_stream(question_3)
print("-" * 30 + "\n")