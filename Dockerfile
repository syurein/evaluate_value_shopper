# Pythonの公式イメージをベースに使用
FROM python:3.10-slim

# 環境変数を設定
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# 作業ディレクトリを設定
WORKDIR /app

# 必要なシステムライブラリとPlaywright用のブラウザをインストール
# RUN apt-get update && apt-get install -y libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libxkbcommon0 libx11-xcb1 libxcomposite1 libxrandr2 libxi6 libxext6 libxfixes3 libxdamage1 libgbm1 libpango-1.0-0 libcairo2

# requirements.txtをコピーして、ライブラリをインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Playwrightのブラウザバイナリをインストール
RUN playwright install --with-deps

# アプリケーションのソースコードをコピー
COPY . .

# Flaskアプリケーションがリッスンするポートを公開
EXPOSE 5000

# アプリケーションを起動
CMD ["python", "app.py"]
