from flask import Flask, render_template, request, jsonify
import processing
import io

app = Flask(__name__)

@app.route('/')
def index():
    """メインのUIページをレンダリングする"""
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    """画像と設定を受け取り、分析を実行して結果をJSONで返すAPIエンドポイント"""
    if 'image' not in request.files:
        return jsonify({"error": "画像ファイルが見つかりません"}), 400

    file = request.files['image']
    mode = request.form.get('mode', '通常モード')
    web_page_num = int(request.form.get('webPageNum', 5))
    
    # 画像データをバイトとして読み込む
    img_bytes = file.read()

    try:
        # processingモジュールの分析関数を呼び出す
        result = processing.run_analysis(
            image_bytes=io.BytesIO(img_bytes),
            mode=mode,
            web_page_num=web_page_num
        )
        return jsonify(result)
    except Exception as e:
        # 包括的なエラーハンドリング
        return jsonify({"error": f"サーバー内部でエラーが発生しました: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
