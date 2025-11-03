Gradio チートシート (早見表)Gradioは、機械学習モデルやデータサイエンスのデモUIを簡単に作成するためのPythonライブラリです。1. インストールpip install gradio
2. 基本的なインターフェース (gr.Interface)最も簡単な使い方は gr.Interface です。fn（関数）、inputs（入力コンポーネント）、outputs（出力コンポーネント）を指定します。import gradio as gr

def greet(name):
    return "Hello, " + name + "!"

iface = gr.Interface(
    fn=greet,
    inputs=gr.Text(label="あなたの名前"),
    outputs=gr.Text(label="挨拶")
)

iface.launch()
3. よく使う入力コンポーネントinputs リストに配置します。コンポーネント説明使用例gr.Text()テキストボックスgr.Text(label="テキスト", placeholder="ここに入力...")gr.Number()数値入力gr.Number(label="数値", value=5)gr.Slider()スライダーgr.Slider(minimum=0, maximum=100, step=1, label="範囲")gr.Checkbox()チェックボックスgr.Checkbox(label="有効にする", value=True)gr.Radio()ラジオボタンgr.Radio(choices=["A", "B", "C"], label="選択肢")gr.Dropdown()ドロップダウンgr.Dropdown(choices=["A", "B", "C"], label="選択肢")gr.Image()画像アップロードgr.Image(type="filepath", label="画像")  (type は "filepath", "pil", "numpy" を指定)gr.File()ファイルアップロードgr.File(label="ファイル")4. よく使う出力コンポーネントoutputs リストに配置します。コンポーネント説明使用例gr.Text()テキスト表示gr.Text(label="結果テキスト")gr.Label()分類ラベルとスコアgr.Label(label="分類結果")  (入力は {"cat": 0.8, "dog": 0.2} のような辞書)gr.Image()画像表示gr.Image(label="出力画像")gr.Dataframe()表 (DataFrame)gr.Dataframe(headers=["列1", "列2"], label="データ")gr.Plot()プロット (Matplotlib)gr.Plot(label="グラフ")gr.HTML()HTMLコンテンツgr.HTML(label="カスタムHTML")5. 複数の入出力関数が複数の引数を受け取り、複数の値を返す場合、inputs と outputs にコンポーネントのリストを渡します。import gradio as gr

def process(text, number):
    # (何らかの処理)
    output_text = f"テキスト: {text}, 数値: {number}"
    output_number = number * 2
    return output_text, output_number

iface = gr.Interface(
    fn=process,
    inputs=[
        gr.Text(label="テキスト"),
        gr.Number(label="数値")
    ],
    outputs=[
        gr.Text(label="処理結果テキスト"),
        gr.Number(label="処理結果数値")
    ]
)

iface.launch()
6. より複雑なレイアウト (gr.Blocks)gr.Interface よりも自由にレイアウトを組みたい場合は gr.Blocks を使います。import gradio as gr

def greet(name):
    return "Hello, " + name + "!"

with gr.Blocks() as demo:
    gr.Markdown("# 挨拶デモ") # マークダウンで説明を追加
    
    with gr.Row(): # 横に並べる
        inp = gr.Text(label="あなたの名前")
        out = gr.Text(label="挨拶")
    
    btn = gr.Button("実行") # ボタンを配置
    
    # ボタンがクリックされた時の動作を定義
    btn.click(fn=greet, inputs=inp, outputs=out)

demo.launch()
gr.Blocks 内の主なレイアウトwith gr.Row():このブロック内の要素は横に並びます。with gr.Column():このブロック内の要素は縦に並びます（デフォルト）。with gr.Tab("タブ名"):タブを作成します。with gr.Accordion("詳細"):クリックで開閉できるアコーディオンを作成します。7. アプリの起動# 基本的な起動
iface.launch()

# 共有リンクを作成 (Colabなどで便利)
iface.launch(share=True)

# サーバー名とポートを指定
iface.launch(server_name="0.0.0.0", server_port=7860)
