document.addEventListener('DOMContentLoaded', () => {
    // --- DOM要素を取得 ---
    const startScreen = document.getElementById('start-screen');
    const loadingScreen = document.getElementById('loading-screen');
    const resultScreen = document.getElementById('result-screen');

    const video = document.getElementById('camera-preview');
    const canvas = document.getElementById('camera-canvas');
    const capturedImagePreview = document.getElementById('captured-image-preview');

    const captureBtn = document.getElementById('capture-btn');
    const uploadBtnInput = document.getElementById('upload-btn-input');
    const recaptureBtn = document.getElementById('recapture-btn');
    const analyzeBtn = document.getElementById('analyze-btn');
    const restartBtn = document.getElementById('restart-btn');

    const analyzeControls = document.getElementById('analyze-controls');
    const initialControls = document.querySelector('.controls');

    const settingsIcon = document.getElementById('settings-icon');
    const settingsModal = document.getElementById('settings-modal');
    const closeModal = document.getElementById('close-modal');
    const modeSelect = document.getElementById('mode-select');
    const webPageNumSlider = document.getElementById('web-page-num-slider');
    const webPageNumValue = document.getElementById('web-page-num-value');

    let stream = null;
    let capturedBlob = null;

    // --- カメラ処理 ---
    async function startCamera() {
        try {
            if (stream) {
                stream.getTracks().forEach(track => track.stop());
            }
            stream = await navigator.mediaDevices.getUserMedia({ 
                video: { facingMode: 'environment' },
                audio: false 
            });
            video.srcObject = stream;
            video.style.display = 'block';
            capturedImagePreview.style.display = 'none';
            initialControls.style.display = 'flex';
            analyzeControls.style.display = 'none';
        } catch (err) {
            console.error("カメラの起動に失敗しました: ", err);
            alert("カメラを起動できませんでした。ブラウザの権限を確認してください。");
        }
    }

    function stopCamera() {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            stream = null;
        }
    }

    // --- イベントリスナー ---

    // ページ読み込み時にカメラを起動
    startCamera();

    // 撮影ボタン
    captureBtn.addEventListener('click', () => {
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const context = canvas.getContext('2d');
        context.drawImage(video, 0, 0, canvas.width, canvas.height);
        
        video.style.display = 'none';
        capturedImagePreview.style.display = 'block';
        capturedImagePreview.src = canvas.toDataURL('image/jpeg');

        canvas.toBlob(blob => {
            capturedBlob = blob;
        }, 'image/jpeg', 0.95);

        stopCamera();
        initialControls.style.display = 'none';
        analyzeControls.style.display = 'flex';
    });

    // 画像選択ボタン
    uploadBtnInput.addEventListener('change', (event) => {
        const file = event.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = (e) => {
                capturedImagePreview.src = e.target.result;
                capturedImagePreview.style.display = 'block';
                video.style.display = 'none';
                stopCamera();
                initialControls.style.display = 'none';
                analyzeControls.style.display = 'flex';
            };
            reader.readAsDataURL(file);

            capturedBlob = file;
        }
    });

    // 再撮影ボタン
    recaptureBtn.addEventListener('click', startCamera);

    // 分析開始ボタン
    analyzeBtn.addEventListener('click', async () => {
        if (!capturedBlob) {
            alert("画像がありません。");
            return;
        }

        // UIをローディング画面に切り替え
        startScreen.classList.add('hidden');
        loadingScreen.classList.remove('hidden');

        // フォームデータを作成
        const formData = new FormData();
        formData.append('image', capturedBlob, 'captured_image.jpg');
        formData.append('mode', modeSelect.value);
        formData.append('webPageNum', webPageNumSlider.value);

        // APIリクエスト
        try {
            const response = await fetch('/analyze', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (response.ok) {
                displayResults(result);
            } else {
                throw new Error(result.error || '不明なエラーが発生しました。');
            }

        } catch (error) {
            console.error('分析エラー:', error);
            alert(`分析中にエラーが発生しました: ${error.message}`);
            // エラーが発生したらスタート画面に戻る
            loadingScreen.classList.add('hidden');
            startScreen.classList.remove('hidden');
            startCamera(); // カメラを再起動
        }
    });

    // もう一度試すボタン
    restartBtn.addEventListener('click', () => {
        resultScreen.classList.add('hidden');
        startScreen.classList.remove('hidden');
        startCamera();
    });

    // --- 設定モーダル関連 ---
    settingsIcon.addEventListener('click', () => settingsModal.classList.remove('hidden'));
    closeModal.addEventListener('click', () => settingsModal.classList.add('hidden'));
    window.addEventListener('click', (event) => {
        if (event.target === settingsModal) {
            settingsModal.classList.add('hidden');
        }
    });
    webPageNumSlider.addEventListener('input', (event) => {
        webPageNumValue.textContent = event.target.value;
    });

    // --- 結果表示処理 ---
    function displayResults(data) {
        if (data.error) {
            alert(`エラー: ${data.error}`);
            loadingScreen.classList.add('hidden');
            startScreen.classList.remove('hidden');
            startCamera();
            return;
        }

        document.getElementById('product-name').textContent = data.product_name || 'N/A';
        document.getElementById('estimated-price').textContent = data.estimated_price || 'N/A';
        document.getElementById('genre').textContent = data.genre || 'N/A';
        
        const featuresList = document.getElementById('features');
        featuresList.innerHTML = '';
        if (data.features && data.features.length > 0) {
            const ul = document.createElement('ul');
            data.features.forEach(item => {
                const li = document.createElement('li');
                li.textContent = item;
                ul.appendChild(li);
            });
            featuresList.appendChild(ul);
        } else {
            featuresList.textContent = 'N/A';
        }

        document.getElementById('image-analysis-summary').textContent = data.image_analysis_summary || '(高速モードでは実行されません)';

        const urlsContainer = document.getElementById('source-urls');
        urlsContainer.innerHTML = '';
        if (data.source_urls && data.source_urls.length > 0) {
            const ul = document.createElement('ul');
            data.source_urls.forEach(url => {
                const li = document.createElement('li');
                const a = document.createElement('a');
                a.href = url;
                a.textContent = url;
                a.target = '_blank';
                li.appendChild(a);
                ul.appendChild(li);
            });
            urlsContainer.appendChild(ul);
        } else {
            urlsContainer.textContent = 'N/A';
        }

        // UIを結果画面に切り替え
        loadingScreen.classList.add('hidden');
        resultScreen.classList.remove('hidden');
    }
});
