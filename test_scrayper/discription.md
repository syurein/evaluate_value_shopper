Playwrightの使い方と、特に重要な「Locator（ロケータ）」の使い方をまとめたチートシートです。

Playwrightは、ブラウザを自動操作するためのツールです。Seleniumと似ていますが、よりモダンで高速に動作することが多く、特に非同期処理に強いのが特徴です。

## Playwrightの基本的な使い方 (Sync API)

Playwrightの操作は、基本的に以下の3ステップで行います。

1.  **起動 (Launch)**: ブラウザ（Chromium, Firefox, WebKit）を起動します。
2.  **操作 (Operate)**: ページを開き、Locatorを使って要素を見つけ、クリックしたり文字を入力したりします。
3.  **終了 (Close)**: ブラウザを閉じます。

一番シンプルな使い方の例（同期版）は、こんな感じです。

```python
from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        # ブラウザを起動 (headless=False でブラウザのUIが見える)
        browser = p.chromium.launch(headless=False) 
        
        # 新しいページ（タブ）を開く
        page = browser.new_page()
        
        # ページに移動
        page.goto("https://example.com")
        
        # ページのタイトルを表示
        print(f"ページのタイトル: {page.title()}")
        
        # --- ここでLocatorを使って操作 ---
        # "More information..." というテキストを持つリンクをLocatorで取得
        link_locator = page.get_by_role("link", name="More information...")
        
        # リンクをクリック
        link_locator.click()
        
        # 移動先のURLで待機
        page.wait_for_url("https://www.iana.org/domains/example")
        
        print(f"移動後のページタイトル: {page.title()}")
        
        # ブラウザを閉じる
        browser.close()

if __name__ == "__main__":
    main()
```

-----

## 🚀 Playwright チートシート

### 1\. 起動と終了

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    # ブラウザ起動 (p.chromium, p.firefox, p.webkit が選べる)
    browser = p.chromium.launch(headless=False, slow_mo=50) # slow_moで動作をゆっくりに
    
    # ブラウザコンテキストを作成 (クッキーなどを分離できる)
    context = browser.new_context()
    
    # ページを開く
    page = context.new_page()
    
    # --- ここで操作 ---
    
    # 閉じる
    page.close()
    context.close()
    browser.close()
```

-----

### 2\. ページ操作・ナビゲーション

| コマンド | 説明 |
| --- | --- |
| `page.goto("URL")` | 指定したURLに移動します。 |
| `page.go_back()` | ブラウザの「戻る」を実行します。 |
| `page.go_forward()` | ブラウザの「進む」を実行します。 |
| `page.reload()` | ページをリロードします。 |
| `page.title()` | 現在開いているページのタイトルを取得します。 |
| `page.content()` | 現在のページのHTMLコンテンツを取得します。 |
| `page.url` | 現在のページのURLを取得します。 |

-----

### 3\. 🎯 Locator (ロケータ) の使い方

ここが一番重要です。Locatorは「**要素を見つけるための指示書**」のようなものです。`page.locator(...)` や `page.get_by...()` を使うと、Playwrightが自動で要素が表示されるまで待機してくれる（**Auto-Waiting**）ので非常に便利です。

#### ユーザーフレンドリーな `get_by...` メソッド (推奨)

これらは、人間がWebページを見るのと同じような方法で要素を探すため、**最も推奨**されています。

| メソッド | 説明 (例) |
| --- | --- |
| `page.get_by_role(...)` | WAI-ARIAロールで探します。**一番信頼できる方法**です。<br>`page.get_by_role("button", name="ログイン")` |
| `page.get_by_text(...)` | 表示されているテキストで探します。<br>`page.get_by_text("ようこそ、Hikaruさん")` |
| `page.get_by_label(...)` | `<label>` タグに関連付けられたフォーム要素を探します。<br>`page.get_by_label("ユーザー名")` |
| `page.get_by_placeholder(...)` | `placeholder` 属性の値で探します。<br>`page.get_by_placeholder("メールアドレスを入力")` |
| `page.get_by_test_id(...)` | `data-testid` 属性で探します (テスト用に便利)。<br>`page.get_by_test_id("submit-button")` |

#### 従来のセレクタ `page.locator()`

CSSセレクタやXPathも使えます。

  * **CSSセレクタ:**
    ```python
    # IDで指定
    page.locator("#username")

    # クラス名で指定
    page.locator(".btn-primary")

    # 属性で指定
    page.locator("input[name='email']")
    ```
  * **XPath:**
    ```python
    page.locator("//div[@class='content']/button")
    ```
  * **テキスト (非推奨):**
    `get_by_text()` の方が高機能です。
    ```python
    page.locator("text=送信")
    ```

#### Locatorの絞り込み (Chaining)

Locatorを繋げて、特定の範囲内にある要素を探すことができます。

```python
# <div id="user-profile"> の中にある "編集" ボタンを探す
profile_card = page.locator("#user-profile")
edit_button = profile_card.get_by_role("button", name="編集")

# 1行で書くことも可能
page.locator("#user-profile").get_by_role("button", name="編集").click()
```

-----

### 4\. 🖱️ アクション (Locatorに対する操作)

Locatorで要素を見つけたら、それに対して操作を行います。

| アクション | 説明 |
| --- | --- |
| `locator.click()` | 要素をクリックします。 |
| `locator.dblclick()` | 要素をダブルクリックします。 |
| `locator.fill("テキスト")` | `input` や `textarea` にテキストを入力します（既存の内容は消去されます）。 |
| `locator.type("テキスト")` | `input` や `textarea` にキーボードでタイピングするように入力します（追記されます）。 |
| `locator.press("Enter")` | キーボードのキーを押します (`"ArrowLeft"`, `"Control+A"` なども可)。 |
| `locator.check()` | チェックボックスをオンにします。 |
| `locator.uncheck()` | チェックボックスをオフにします。 |
| `locator.select_option("値")` | `<select>` タグのドロップダウンからオプションを選びます。 |
| `locator.hover()` | 要素にマウスカーソルをホバーさせます。 |
| `locator.screenshot(path="...")` | 特定の要素だけスクリーンショットを撮ります。 |

-----

### 5\. 📄 待機と確認 (Assertion)

Playwrightは「Auto-Waiting」機能があるため、`time.sleep()` のような固定の待機はほとんど不要です。

| コマンド | 説明 |
| --- | --- |
| `locator.wait_for()` | Locatorで指定した要素が表示されるまで待機します。 |
| `page.wait_for_url("...URL...")` | ページのURLが指定したものに変わるまで待機します。 |
| `page.wait_for_load_state("networkidle")` | ネットワーク通信が落ち着くまで待機します。 |
| `locator.is_visible()` | 要素が表示されているか (True/False)。 |
| `locator.is_checked()` | チェックボックスがオンか (True/False)。 |
| `locator.text_content()` | 要素のテキストコンテンツを取得します。 |
| `locator.input_value()` | `input` 要素の現在の `value` を取得します。 |
| `locator.count()` | Locatorに一致する要素の数を取得します。 |



これは「**Strict Mode（厳格モード）違反**」というエラーです。

### 🐞 エラーの原因

簡単に言うと、「**操作しようとした要素が、1個ではなく22個も見つかってしまった**」のが原因です。

Playwrightの `.text_content()` や `.click()` などの操作は、デフォルトで「厳格モード（strict mode）」で動作します。これは、操作対象の要素が**正確に1つ**だけ見つかることを期待するモードです。

今回のエラーログを見ると、`locator("div.imageContainer__f8ddf3a2")` というセレクタ（要素を探す指示）を使ったところ、ページ上から**22個**の要素が一致してしまいました。

Playwrightは「22個のうち、どの要素のテキストを取得すればいいか分からない」ため、エラー（Strict Mode 違反）を発生させて処理を停止しました。

エラーログには、見つかった要素の一部が表示されています。

```
1) <div role="img" class="imageContainer__f8ddf3a2" aria-label="【試着程度の美品】　メンズスタジャンのサムネイル">…</div>
2) <div role="img" class="imageContainer__f8ddf3a2" aria-label="Passion マルタ・アルゲリッチのサムネイル">…</div>
3) <div role="img" class="imageContainer__f8ddf3a2" aria-label="SPRINT コレクション ステアリングホイールのサムネイル">…</div>
...
```

これらは、メルカリの検索結果や商品一覧ページにある、各商品の「画像コンテナ」のようです。

### 解決策

あなたのやりたいことに応じて、以下のいずれかの方法で修正してください。

#### 1\. 一致した「すべての要素」を取得したい場合

もし22個すべての要素の情報をリストとして取得したい場合は、`for` ループで処理するか、専用のメソッドを使います。

**A. (推奨) `for` ループで処理する**
`.all()` を使ってLocatorのリストを取得し、ループ処理します。

```python
# "div.imageContainer__f8ddf3a2" に一致するすべての要素を取得
locators = page.locator("div.imageContainer__f8ddf3a2").all()

print(f"{len(locators)} 個の要素が見つかりました。")

# 1つずつ処理する
for loc in locators:
    # 注意: .text_content() は要素内の「テキスト」を取得します。
    # 画像コンテナの場合、テキストは空かもしれません。
    print(loc.text_content()) 
    
    # もし、aria-label (商品説明) が欲しいなら .get_attribute() を使います
    # print(loc.get_attribute("aria-label"))
```

**B. テキストコンテンツだけをリストで取得する**
`.all_text_contents()` を使います。

```python
# 一致するすべての要素のテキストコンテンツを「リスト」として取得
all_texts = page.locator("div.imageContainer__f8ddf3a2").all_text_contents()
print(all_texts)
```

#### 2\. 一致した「最初の1個」だけでよい場合

もし22個見つかったうちの「最初の1個」だけでよければ、`.first` を使います。

```python
# 修正前
# text = page.locator("div.imageContainer__f8ddf3a2")
# print(text.text_content()) # <- ここでエラーになる

# 修正後
# 複数見つかったうちの「最初」の要素を指定
first_text = page.locator("div.imageContainer__f8ddf3a2").first.text_content()
print(first_text)
```

#### 3\. 特定のN番目の要素が欲しい場合

`.nth(インデックス番号)` を使います（0から数えます）。

```python
# 3番目の要素 (インデックスは2)
nth_text = page.locator("div.imageContainer__f8ddf3a2").nth(2).text_content()
print(nth_text)
```

-----

### ⚠️ 追加のアドバイス

あなたが使っている `div.imageContainer__f8ddf3a2` というセレクタは、`__f8ddf3a2` の部分が「**動的クラス名**」である可能性が非常に高いです。

これは、Webサイトがビルドされるたびにランダムに変わる可能性があるクラス名です。つまり、**今は動いても、明日にはサイト側の都合で動かなくなる（セレクタが見つからなくなる）危険な指定方法**です。

メルカリの要素を特定する場合、`data-testid` 属性や、もっと安定的（変わりにくい）クラス名、`get_by_role` などを使うことを強く推奨します。


Playwrightでファイルを選択させる場合、**OSのファイル選択ダイアログ（画面）を直接操作する必要はありません。**

代わりに、そのダイアログを開くための元になっている\*\*`<input type="file">`要素\*\*を直接見つけ出し、それにファイルパスを渡します。

これが最も簡単で信頼性の高い方法です。

-----

## 1\. 基本的な方法: `.set_input_files()` を使う

これが最も一般的な方法です。

### ステップ

1.  ブラウザの\*\*開発者ツール（F12）\*\*を使って、「画像を選択」ボタンの周辺のHTMLを調べます。
2.  `type="file"` が指定された `<input>` 要素を探します。（`display: none;`などで隠されていることが多いです）
3.  その `input` 要素をLocatorで特定します。
4.  特定したLocatorに対して `.set_input_files()` メソッドで、ローカルPC上のファイルパスを指定します。

### コード例

HTMLがこのようになっていると仮定します。

```html
<label for="file-upload" class="fancy-button">画像を選択</label>

<input type="file" id="file-upload" style="display:none;">
```

Playwrightのコードは以下のようになります。

```python
from pathlib import Path

# --- (Playwrightの起動コードは省略) ---

# ファイルがある絶対パスを指定
# (スクリプトと同じフォルダにある "my_image.png" を指定する場合)
image_path = Path("my_image.png").resolve()

# 1. 「画像を選択」ボタン本体ではなく、
#    裏にある <input type="file"> 要素を特定する
#    (id, name, class, label などで探す)
file_input_locator = page.locator("#file-upload")

# 2. .set_input_files() でファイルパスを渡す
#    これだけで「ファイルが選択された」状態になる
try:
    file_input_locator.set_input_files(str(image_path))
except Exception as e:
    print(f"ファイルセット中にエラー: {e}")
    # 補足: 要素が非表示(display:none)だと失敗することがある
    # その場合は .set_input_files(..., force=True) を試すか、
    # 2番目の「高度な方法」を使う必要がある

# 3. (もしあれば)「アップロード」や「送信」ボタンをクリック
# page.get_by_role("button", name="送信").click()
```

**ポイント:**

  * `.click()` でファイル選択ダイアログを開く操作は**不要**です。
  * `.set_input_files()` には、スクリプトを実行しているPC上の**ファイルへの絶対パス**（または相対パス）を文字列で渡します。

-----

## 2\. (高度な方法) ボタンクリックが必須な場合

Webサイトによっては、ボタンをクリックしないと `<input type="file">` 要素が動的に生成されない場合があります。

その場合は、「ファイル選択ダイアログが開く」という**イベントを監視**し、そのイベントに対してファイルパスをセットします。

### コード例

```python
# ファイルの絶対パス
image_path = "C:/Users/hikar/Pictures/my_image.jpg" 

# 1. 「ファイル選択」イベント(filechooser)が発生するのを待つ準備
with page.expect_file_chooser() as fc_info:
    # 2. 実際に「画像を選択」ボタンをクリックする
    page.get_by_role("button", name="画像を選択").click()

# 3. 発生したイベント(file_chooser)の情報を取得
file_chooser = fc_info.value

# 4. イベントオブジェクトに対してファイルパスをセット
file_chooser.set_files(image_path)
```

**使い分け:**

  * まずは簡単な「1. 基本的な方法」を試してください。
  * それでうまくいかない場合（特に `input` 要素が見つからない、`force=True`でもエラーになる場合）に「2. 高度な方法」を試してください。

-----

## トラブルシューティング

  * **複数のファイルを渡したい場合:**
    パスをリストで渡します。
    `locator.set_input_files(["file1.jpg", "file2.png"])`
  * **ファイル選択を解除（空に）したい場合:**
    空のリストを渡します。
    `locator.set_input_files([])`
  * **パスの指定方法:**
    `"C:\\Users\\hikar\\..."` のように `\` を `\\` とエスケープするか、`"C:/Users/hikar/..."` のようにスラッシュを使うか、`pathlib` を使うのが安全です。
    ```python
    from pathlib import Path
    image_path = Path("C:/Users/hikar/Pictures/my_image.jpg")
    locator.set_input_files(str(image_path))
    ```
    はい、あります。
特定の**子孫要素を持つ要素だけ**を絞り込んで取得する方法は、いくつか用意されています。

一番直感的で推奨されるのは、CSSの `:has()` 擬似クラスを使う方法です。

-----

## 1\. (推奨) CSSの `:has()` を使う方法

`locator("親:has(子)")` のように書くことで、「子要素を持っている親要素」を直接指定できます。

### 例1: リンク(`<a>`)を持っているリストアイテム(`<li>`)だけを取得

```python
# <li> のうち、内部に <a> タグを1つ以上持っているものだけ
items_with_link = page.locator("li:has(a)")
```

### 例2: 特定のクラス(`"sale-badge"`)を持つ商品カード(`".product-card"`)だけを取得

```python
# ".product-card" のうち、内部に ".sale-badge" を持っているものだけ
sale_products = page.locator(".product-card:has(.sale-badge)")

# それらのテキストをすべて表示
print(sale_products.all_text_contents())
```

### 例3: 特定のテキストを持つ要素だけを取得

```python
# <li> のうち、「特価」というテキストを子孫に持つものだけ
special_items = page.locator("li:has-text('特価')")
```

-----

## 2\. Playwrightの `.filter(has=...)` を使う方法

PlaywrightのLocatorが持つ `.filter()` メソッドを使う方法もあります。

1.  まず、親要素の候補をすべて取得 (`page.locator(".product-card")`)
2.  次に、`.filter()` で絞り込む

<!-- end list -->

```python
# 1. 親要素の候補をすべて取得
all_products = page.locator(".product-card")

# 2. その中から、".sale-badge" を子に持つものだけを絞り込む
sale_products = all_products.filter(has=page.locator(".sale-badge"))
```

これは、`page.locator(".product-card:has(.sale-badge)")` と実質的に同じ動作になります。

`filter` は、特定のテキストを持つかどうかでも絞り込めます。

```python
# <li> のうち、「特価」というテキストを持つものだけ
special_items = page.locator("li").filter(has_text="特価")
```

-----

## 3\. (参考) 子要素から親要素をたどる `..` (XPath)

「子要素は見つけられるが、その親が欲しい」という逆のアプローチも可能です。
Locatorに対して `locator("..")` をつなげると、その親要素を選択できます。（`..` はXPathの構文です）

```python
# ".sale-badge" をまず見つける
sale_badge = page.locator(".sale-badge")

# その親要素である ".product-card" を取得する
# (XPathで '..' は親要素を指す)
sale_product = sale_badge.locator("..") 
```

ただし、HTMLの構造が複雑だと意図しない親要素を選択してしまう可能性があるため、`:has()` や `.filter()` の方が安全な場合が多いです。


はい、できます。

ある要素と\*\*同じ階層（兄弟）\*\*にある別の要素を指定するには、CSSセレクタの「**兄弟結合子**」を使います。

主な方法は2つあります。

-----

## 1\. 一般兄弟結合子 (`~`)

`A ~ B` と書くと、「**Aの"後ろ"にある、Aと同じ階層のB要素すべて**」を選択します。

### HTMLの例

```html
<div>
  <h2>タイトル</h2>
  <p>これが基準の要素です。</p>
  <span>テキスト1 (これが欲しい)</span>
  <div><span class="inner">これは階層が違うので対象外</span></div>
  <span>テキスト2 (これも欲しい)</span>
</div>
```

### Playwrightコード

この場合、「`<p>` タグの**後ろ**にある兄弟の `<span>`」を指定します。

```python
# <p> タグを基準にする
base_element = page.locator("p") 

# <p> の後ろにある兄弟の <span> をすべて取得
sibling_spans = page.locator("p ~ span")

# テキストをすべて表示
print(sibling_spans.all_text_contents()) 
# 出力: ['テキスト1', 'テキスト2']
```

-----

## 2\. 隣接兄弟結合子 (`+`)

`A + B` と書くと、「**Aの"すぐ"後ろ（直後）にある、Aと同じ階層のB要素**」を1つだけ選択します。

### HTMLの例

```html
<div>
  <h2>タイトル</h2>
  <p>これが基準の要素です。</p>
  <span>テキスト1 (これだけが対象)</span>
  <span>テキスト2 (これは直後ではないので対象外)</span>
</div>
```

### Playwrightコード

```python
# <p> タグの「直後」にある <span> を取得
adjacent_span = page.locator("p + span")

print(adjacent_span.text_content())
# 出力: 'テキスト1'
```

-----

## ⚠️ 注意点 (CSSセレクタの限界)

CSSの `~` と `+` 結合子は、基準となる要素の\*\*「後ろ」にある兄弟しか\*\*探せません。

**「前」にある兄弟**（例: `<h2>`）を探したい場合は、CSSセレクタでは直接指定できないため、**XPath** を使う必要があります。

### (参考) XPathで「前」の兄弟を指定する方法

`preceding-sibling::`（前の兄弟）を使います。

```python
# <p> タグの「前」にある兄弟の <h2> をXPathで指定
header = page.locator("//p/preceding-sibling::h2")

print(header.text_content())
# 出力: 'タイトル'
```