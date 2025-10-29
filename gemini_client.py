# gemini_client.py

import google.generativeai as genai
import os
from PIL import Image
import dotenv

# .envファイルから環境変数を読み込む
dotenv.load_dotenv()
# --- 初期設定 ---
try:
    # 環境変数からAPIキーを読み込む
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    genai.configure(api_key=GOOGLE_API_KEY)
except KeyError:
    print("="*50)
    print("エラー: 環境変数 'GOOGLE_API_KEY' が設定されていません。")
    print("APIキーを設定してから実行してください。")
    print("="*50)
    # APIキーがない場合は、モジュールの初期化は行うが、
    # 関数呼び出し時にエラーが発生する
    pass
except Exception as e:
    print(f"APIキーの設定中に予期せぬエラーが発生しました: {e}")
    pass


# --- 使用するモデルの定義 ---
# (必要に応じて 'gemini-1.5-pro' などに変更してください)
TEXT_MODEL_NAME = "gemini-2.5-flash"
VISION_MODEL_NAME = "gemini-2.5-pro-preview-03-25"

# 利用可能なモデルをリストアップして確認
print("--- 利用可能なGeminiモデル ---")
for m in genai.list_models():
    if "generateContent" in m.supported_generation_methods:
        print(f"- {m.name}")
print("--------------------------")


def ask_text(prompt: str) -> str:
    """
    Geminiにテキストの質問を送信し、回答（テキスト）を返します。

    Args:
        prompt (str): 質問文。

    Returns:
        str: Geminiからの回答テキスト。
    """
    try:
        model = genai.GenerativeModel(TEXT_MODEL_NAME)
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"エラー (ask_text): {e}"

def ask_vision(image_path: str, prompt: str) -> str:
    """
    Geminiに画像とテキストの質問を同時に送信し、回答（テキスト）を返します。

    Args:
        image_path (str): 画像ファイルのパス。
        prompt (str): 質問文。

    Returns:
        str: Geminiからの回答テキスト。
    """
    try:
        img = Image.open(image_path)
        
        # Vision対応モデル（gemini-1.5-flash や gemini-1.5-pro）を選択
        model = genai.GenerativeModel(VISION_MODEL_NAME)
        
        # 画像とテキストをリストで渡す
        response = model.generate_content([prompt, img])
        return response.text
    except FileNotFoundError:
        return f"エラー (ask_vision): 画像ファイルが見つかりません ({image_path})"
    except Exception as e:
        return f"エラー (ask_vision): {e}"

# --- (おまけ) ストリーミングで回答を受け取る関数 ---
def ask_text_stream(prompt: str):
    """
    Geminiにテキストの質問を送信し、回答をストリーミングで
    リアルタイムに標準出力（コンソール）に表示します。

    Args:
        prompt (str): 質問文。
    """
    try:
        model = genai.GenerativeModel(TEXT_MODEL_NAME)
        response_stream = model.generate_content(prompt, stream=True)
        
        print(f"--- 質問: {prompt} ---")
        for chunk in response_stream:
            # .text が存在するか確認 (エラーや空の場合があるため)
            if hasattr(chunk, 'text'):
                print(chunk.text, end="", flush=True)
        print("\n--- ストリーミング終了 ---")
        
    except Exception as e:
        print(f"エラー (ask_text_stream): {e}")