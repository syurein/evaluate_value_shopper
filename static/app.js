document.addEventListener('DOMContentLoaded', () => {
    // --- DOM要素を取得 ---
    const startScreen = document.getElementById('start-screen');
    const loadingScreen = document.getElementById('loading-screen');
    const resultScreen = document.getElementById('result-screen');
    const resultContainer = document.getElementById('result-content');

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
            initialControls.style.display = 'block';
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
    startCamera();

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
        analyzeControls.style.display = 'block';
    });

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
                analyzeControls.style.display = 'block';
            };
            reader.readAsDataURL(file);
            capturedBlob = file;
        }
    });

    recaptureBtn.addEventListener('click', startCamera);

    analyzeBtn.addEventListener('click', async () => {
        if (!capturedBlob) {
            alert("画像がありません。");
            return;
        }

        startScreen.classList.add('hidden');
        loadingScreen.classList.remove('hidden');
        resultScreen.classList.add('hidden');

        const formData = new FormData();
        formData.append('image', capturedBlob, 'captured_image.jpg');
        const selectedMode = document.querySelector('input[name="mode"]:checked').value;
        formData.append('mode', selectedMode);
        formData.append('webPageNum', webPageNumSlider.value);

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
            displayError(error.message);
        }
    });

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

    // --- 結果・エラー表示処理 ---
    function displayError(message) {
        resultContainer.innerHTML = `<div class="alert alert-danger">${message}</div>`;
        loadingScreen.classList.add('hidden');
        resultScreen.classList.remove('hidden');
    }

    function displayResults(data) {
        if (data.error) {
            displayError(data.error);
            return;
        }

        const featuresHtml = data.features && data.features.length > 0
            ? `<ul>${data.features.map(item => `<li>${item}</li>`).join('')}</ul>`
            : '<p>N/A</p>';

        const sourcesHtml = data.source_urls && data.source_urls.length > 0
            ? `<ul class="list-unstyled">${data.source_urls.map(url => `<li><a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a></li>`).join('')}</ul>`
            : '<p>N/A</p>';
        
        const imageAnalysisHtml = data.image_analysis_summary
            ? `<h6 class="card-subtitle mb-2 text-muted">AIによる画像分析</h6><p class="card-text">${data.image_analysis_summary}</p>`
            : '';

        const cardHtml = `
            <div class="card mb-3">
                <div class="row g-0">
                    <div class="col-md-5 d-flex align-items-center justify-content-center bg-light-gray p-3">
                        <img src="${data.uploaded_image}" class="img-fluid rounded-start" alt="アップロードされた画像">
                    </div>
                    <div class="col-md-7">
                        <div class="card-body">
                            <h4 class="card-title">${data.product_name || 'N/A'}</h4>
                            <p class="card-text"><small class="text-muted">${data.genre || 'N/A'}</small></p>
                            <div class="price-highlight my-3 p-3 rounded">
                                <span class="text-muted">推定価格</span>
                                <h3 class="fw-bold">${data.estimated_price || 'N/A'}</h3>
                            </div>
                            <h6 class="card-subtitle mb-2 text-muted">主な特徴</h6>
                            ${featuresHtml}
                            ${imageAnalysisHtml}
                            <h6 class="card-subtitle mt-3 mb-2 text-muted">情報源URL</h6>
                            ${sourcesHtml}
                        </div>
                    </div>
                </div>
            </div>
        `;

        resultContainer.innerHTML = cardHtml;

        loadingScreen.classList.add('hidden');
        resultScreen.classList.remove('hidden');
    }
});
