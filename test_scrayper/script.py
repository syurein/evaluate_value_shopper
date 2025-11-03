import whisper
import time

# 音声ファイル名
audio_file = "test.mp3"

try:
    print("AIモデルをロード中... (初回はダウンロードが発生します)")
    # モデルをロードする ('base'モデルはそこそこ高速で精度も良い)
    # 他にも 'tiny', 'small', 'medium', 'large' があります
    # 日本語の精度を上げるなら 'small' や 'medium' がおすすめ
    model = whisper.load_model("large") 

    print("モデルロード完了。")
    print(f"'{audio_file}' の文字起こしを開始します... (PCのスペックにより時間がかかります)")
    
    start_time = time.time()

    # 文字起こしを実行
    # language="ja" を指定すると、日本語として処理され精度が上がります
    result = model.transcribe(audio_file, language="ja")

    end_time = time.time()
    
    print("\n--- 文字起こし結果 ---")
    print(result["text"])
    with open('transscript.txt','w',encoding='utf-8') as f:
        f.write(result["text"])
    print("----------------------")
    print(f"\n処理時間: {end_time - start_time:.2f} 秒")

except FileNotFoundError:
    print(f"エラー: 音声ファイル '{audio_file}' が見つかりません。")
except Exception as e:
    # ffmpegが無い場合などのエラー
    print(f"エラーが発生しました: {e}")
    print("（もしffmpegに関するエラーなら、ffmpegがインストールされているか確認してください）")