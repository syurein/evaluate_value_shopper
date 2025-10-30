### 仕様書
* まずtest_appとtest_geminiとtest.pyをそれぞれ用いて、それらすべてを統合する
* 主にtest_appではsearchAPIを動かしている。そのままではsearchAPIはローカルファイルをそのまま扱えないのでtest.pyでセルフホストして (ngrok) いる。
* その結果をjsonライブラリでパースして、URLを取り出す処理も必要（ここは任せます。python書いて）
* そのURL先にrequestsとbs4を用いて、スクレイピングする。必要に応じてplaywrightも用いる
* 最後にその結果をgemini_client.pyのモジュールを用いてLLMに投げる。この際にサイトごとに一回ずつなげ、サイトの内容を要点に沿ってまとめ、その後、元の画像も投げて価格の予想や特徴をまとめさせる。そして最後にまとめて一回LLMに投げる。これによって商品の推定の値段と、ジャンル、特徴をサイト情報とAIの見解の両方を含めてJSONにまとめる。ほかに必要な情報があれば追加して
* dockerファイルを作成してdocker環境で動かして。
* そしてUIもHTMLベースで組みつつ、カメラで写真を撮ったら次の画面に移行して、価格を表示するローディングディスクが表示されるようにして。設定用のアイコンも用意して、そこを押すと高速モードとか参考にするwebページをえ選べるようにして。作成するときはflaskサーバーで組んで。
* その時にUIと、処理側は分けて。処理側は今みたいにJSONを返すように。そしてUI側はリクエストを送ってそれらを取得するよう
  に組んで

  
####　参考JSON  

```code 

  {
    "position": 1,
    "title": "New Skate Garden Coming to Ulster County",
    "link": "https://hudsonvalleycountry.com/new-skate-garden-coming-to-ulster-county/",
    "source": "hudsonvalleycountry.com",
    "source_icon": "https://serpapi.com/searches/6901ed756c328372e18a13c4/images/fff55596790020a0edb0790f55c7e42ebcd02056c49f0763d08a8805e7639d5b.jpeg",
    "thumbnail": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRUj2XwpYCudNV_IoyabnQ_RIRyp3c0ObimONeHzUz9Rpad6UOp",
    "thumbnail_width": 183,
    "thumbnail_height": 275,
    "image": "https://townsquare.media/site/706/files/2021/01/RS24133_GettyImages-465492606.jpg",
    "image_width": 1663,
    "image_height": 2500
  },
  


```