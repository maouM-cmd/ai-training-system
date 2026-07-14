/**
 * AI成果物・説明力養成システム - クライアントサイドJS
 * フォーム送信の非同期処理、チャットUI制御を担当する。
 */

document.addEventListener('DOMContentLoaded', () => {
    // --- DOM要素の取得 ---
    const analyzeBtn = document.getElementById('analyzeBtn');
    const analyzeLoader = document.getElementById('analyzeLoader');
    const analysisResult = document.getElementById('analysisResult');
    const analysisContent = document.getElementById('analysisContent');
    const chatPlaceholder = document.getElementById('chatPlaceholder');
    const chatMessages = document.getElementById('chatMessages');
    const chatInputArea = document.getElementById('chatInputArea');
    const chatInput = document.getElementById('chatInput');
    const submitAnswerBtn = document.getElementById('submitAnswerBtn');
    const nextQuestionBtn = document.getElementById('nextQuestionBtn');
    const resetBtn = document.getElementById('resetBtn');
    const loadingOverlay = document.getElementById('loadingOverlay');
    const loadingText = document.getElementById('loadingText');
    const chatPersonaBadge = document.getElementById('chatPersonaBadge');
    const personaSelect = document.getElementById('persona');
    const chatContainer = document.getElementById('chatContainer');
    // モード切替
    const modeArtifactBtn = document.getElementById('modeArtifact');
    const modeDescriptionBtn = document.getElementById('modeDescription');
    const inputModeField = document.getElementById('inputMode');
    const modeHint = document.getElementById('modeHint');
    const artifactContent = document.getElementById('artifactContent');
    const artifactLabel = document.getElementById('artifactLabel');

    // --- ペルソナバッジの更新 ---
    function updatePersonaBadge() {
        const selectedOption = personaSelect.options[personaSelect.selectedIndex];
        chatPersonaBadge.textContent = selectedOption.text;
    }
    updatePersonaBadge();
    personaSelect.addEventListener('change', updatePersonaBadge);

    // --- モード切替ロジック ---
    const ARTIFACT_PLACEHOLDER = 'コード、設計書、テスト仕様書などをここにペースト...';
    const DESCRIPTION_PLACEHOLDER = '[口頭説明モード]以下の内容を自分の言葉で自由に書いてください。\n\n例)\n【目的】ユーザー登録APIをFlaskで作成した。\n【全体の構造】リクエストを受け、入力バリデーション、DB保存、JWTトークン返却の流れ。\n【実装の判断】Flask-JWT-Extendedを選んだのは開発チームの既存ライブラリとの互換性のため。';

    if (modeArtifactBtn) {
        modeArtifactBtn.addEventListener('click', () => {
            modeArtifactBtn.classList.add('active');
            modeDescriptionBtn.classList.remove('active');
            inputModeField.value = 'artifact';
            modeHint.style.display = 'none';
            artifactContent.placeholder = ARTIFACT_PLACEHOLDER;
            artifactContent.style.fontFamily = 'var(--font-mono)';
            if (artifactLabel) artifactLabel.childNodes[artifactLabel.childNodes.length - 1].textContent = ' 対象成果物';
        });
        modeDescriptionBtn.addEventListener('click', () => {
            modeDescriptionBtn.classList.add('active');
            modeArtifactBtn.classList.remove('active');
            inputModeField.value = 'description';
            modeHint.style.display = 'flex';
            artifactContent.placeholder = DESCRIPTION_PLACEHOLDER;
            artifactContent.style.fontFamily = 'var(--font-sans)';
            if (artifactLabel) artifactLabel.childNodes[artifactLabel.childNodes.length - 1].textContent = ' 成果物の説明（コードなし）';
        });
    }

    // --- ユーティリティ関数 ---

    /** ローディングオーバーレイの表示/非表示 */
    function showLoading(text = 'AIが処理中です...') {
        loadingText.textContent = text;
        loadingOverlay.style.display = 'flex';
    }

    function hideLoading() {
        loadingOverlay.style.display = 'none';
    }

    /** チャット欄にメッセージを追加 */
    function addMessage(role, content) {
        chatPlaceholder.style.display = 'none';

        const messageDiv = document.createElement('div');
        messageDiv.className = `message message-${role}`;

        const avatarSvg = role === 'assistant'
            ? '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="4" width="16" height="16" rx="2"/><path d="M9 9h6v6H9z"/></svg>'
            : '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>';

        const roleLabel = role === 'assistant' ? 'レビュアー' : 'あなた';

        messageDiv.innerHTML = `
            <div class="message-avatar">${avatarSvg}</div>
            <div class="message-content">
                <div class="message-role">${roleLabel}</div>
                <div class="message-text">${escapeHtml(content)}</div>
            </div>
        `;

        chatMessages.appendChild(messageDiv);
        scrollChatToBottom();
    }

    /** タイピングインジケータを追加 */
    function addTypingIndicator() {
        const indicator = document.createElement('div');
        indicator.className = 'message message-assistant';
        indicator.id = 'typingIndicator';
        indicator.innerHTML = `
            <div class="message-avatar">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="4" width="16" height="16" rx="2"/><path d="M9 9h6v6H9z"/></svg>
            </div>
            <div class="message-content">
                <div class="message-role">レビュアー</div>
                <div class="typing-indicator">
                    <span></span><span></span><span></span>
                </div>
            </div>
        `;
        chatMessages.appendChild(indicator);
        scrollChatToBottom();
    }

    /** タイピングインジケータを除去 */
    function removeTypingIndicator() {
        const indicator = document.getElementById('typingIndicator');
        if (indicator) indicator.remove();
    }

    /** チャット欄を最下部までスクロール */
    function scrollChatToBottom() {
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    /** HTMLエスケープ */
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /** 入力フォームの値を取得 */
    function getFormData() {
        return {
            persona: document.getElementById('persona').value,
            phase: document.getElementById('phase').value,
            artifact_type: document.getElementById('artifactType').value,
            tech_stack: document.getElementById('techStack').value,
            prerequisites: document.getElementById('prerequisites').value,
            artifact_content: document.getElementById('artifactContent').value,
            model: document.getElementById('model').value,
            input_mode: document.getElementById('inputMode')?.value || 'artifact'
        };
    }

    /** APIリクエスト共通処理 */
    async function apiRequest(url, body = {}) {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
            throw new Error(data.error || '不明なエラーが発生しました。');
        }
        return data;
    }

    // --- イベントハンドラ ---

    /** 【機能A】構造化分析を開始 */
    analyzeBtn.addEventListener('click', async () => {
        const formData = getFormData();

        if (!formData.artifact_content.trim()) {
            alert('対象成果物を入力してください。');
            return;
        }

        try {
            // UI更新
            analyzeBtn.disabled = true;
            analyzeLoader.style.display = 'inline-block';
            showLoading('AIが成果物を分析中です...');

            // 機能A: 分析リクエスト
            const analysisData = await apiRequest('/analyze', formData);

            // 分析結果を表示
            analysisContent.textContent = analysisData.analysis;
            analysisResult.style.display = 'block';
            analysisResult.scrollIntoView({ behavior: 'smooth' });

            // チャットエリアの初期化
            chatMessages.innerHTML = '';
            chatInputArea.style.display = 'block';

            // 機能B: 最初の質問を生成
            hideLoading();
            showLoading('レビュアーが質問を準備中です...');
            addTypingIndicator();

            const questionData = await apiRequest('/generate_question');

            removeTypingIndicator();
            addMessage('assistant', questionData.question);

        } catch (error) {
            alert(`エラー: ${error.message}`);
        } finally {
            analyzeBtn.disabled = false;
            analyzeLoader.style.display = 'none';
            hideLoading();
        }
    });

    /** 【機能C】回答を送信 */
    submitAnswerBtn.addEventListener('click', async () => {
        const answer = chatInput.value.trim();
        if (!answer) {
            alert('回答を入力してください。');
            return;
        }

        try {
            // ユーザーメッセージを表示
            addMessage('user', answer);
            chatInput.value = '';

            // UI更新
            submitAnswerBtn.disabled = true;
            nextQuestionBtn.disabled = true;
            addTypingIndicator();
            showLoading('回答を評価中です...');

            // 機能C: 評価リクエスト
            const feedbackData = await apiRequest('/submit_answer', { answer });

            removeTypingIndicator();
            addMessage('assistant', feedbackData.feedback);

        } catch (error) {
            removeTypingIndicator();
            alert(`エラー: ${error.message}`);
        } finally {
            submitAnswerBtn.disabled = false;
            nextQuestionBtn.disabled = false;
            hideLoading();
        }
    });

    /** 【機能B】次の質問を生成 */
    nextQuestionBtn.addEventListener('click', async () => {
        try {
            submitAnswerBtn.disabled = true;
            nextQuestionBtn.disabled = true;
            addTypingIndicator();
            showLoading('次の質問を生成中です...');

            const questionData = await apiRequest('/next_question');

            removeTypingIndicator();
            addMessage('assistant', questionData.question);

        } catch (error) {
            removeTypingIndicator();
            alert(`エラー: ${error.message}`);
        } finally {
            submitAnswerBtn.disabled = false;
            nextQuestionBtn.disabled = false;
            hideLoading();
        }
    });

    /** セッションリセット */
    resetBtn.addEventListener('click', async () => {
        if (!confirm('セッションをリセットしますか？\n分析結果とチャット履歴がすべて消去されます。')) {
            return;
        }
        try {
            await apiRequest('/reset');
            location.reload();
        } catch (error) {
            alert(`エラー: ${error.message}`);
        }
    });

    /** Ctrl+Enter でレビューチャット送信 */
    chatInput.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            submitAnswerBtn.click();
        }
    });

    // =============================================
    // --- タブ切替 ---
    // =============================================
    const tabReviewBtn = document.getElementById('tabReview');
    const tabFreeChatBtn = document.getElementById('tabFreeChat');
    const tabContentReview = document.getElementById('tabContentReview');
    const tabContentFreechat = document.getElementById('tabContentFreechat');

    function switchTab(tab) {
        if (tab === 'review') {
            tabReviewBtn.classList.add('active');
            tabFreeChatBtn.classList.remove('active');
            tabContentReview.classList.add('active');
            tabContentFreechat.classList.remove('active');
        } else {
            tabFreeChatBtn.classList.add('active');
            tabReviewBtn.classList.remove('active');
            tabContentFreechat.classList.add('active');
            tabContentReview.classList.remove('active');
            // フリーチャットタブを開いたら最下部にスクロール
            const fc = document.getElementById('freechatContainer');
            if (fc) fc.scrollTop = fc.scrollHeight;
        }
    }

    tabReviewBtn.addEventListener('click', () => switchTab('review'));
    tabFreeChatBtn.addEventListener('click', () => switchTab('freechat'));

    // =============================================
    // --- フリーチャット ---
    // =============================================
    const freechatInput = document.getElementById('freechatInput');
    const sendFreechatBtn = document.getElementById('sendFreechatBtn');
    const clearFreechatBtn = document.getElementById('clearFreechatBtn');
    const freechatMessages = document.getElementById('freechatMessages');
    const freechatPlaceholder = document.getElementById('freechatPlaceholder');
    const freechatContainer = document.getElementById('freechatContainer');

    /** フリーチャット: メッセージを追加 */
    function addFreechatMessage(role, content) {
        if (freechatPlaceholder) freechatPlaceholder.style.display = 'none';

        const div = document.createElement('div');
        div.className = `message message-${role}`;

        const avatarSvg = role === 'assistant'
            ? '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'
            : '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>';

        const roleLabel = role === 'assistant' ? 'AIメンター' : 'あなた';

        div.innerHTML = `
            <div class="message-avatar">${avatarSvg}</div>
            <div class="message-content">
                <div class="message-role">${roleLabel}</div>
                <div class="message-text">${escapeHtml(content)}</div>
            </div>
        `;
        freechatMessages.appendChild(div);
        freechatContainer.scrollTop = freechatContainer.scrollHeight;
    }

    /** フリーチャット: タイピングインジケータ */
    function addFreechatTyping() {
        const div = document.createElement('div');
        div.className = 'message message-assistant';
        div.id = 'freechatTyping';
        div.innerHTML = `
            <div class="message-avatar">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
            </div>
            <div class="message-content">
                <div class="message-role">AIメンター</div>
                <div class="typing-indicator"><span></span><span></span><span></span></div>
            </div>
        `;
        freechatMessages.appendChild(div);
        freechatContainer.scrollTop = freechatContainer.scrollHeight;
    }

    function removeFreechatTyping() {
        const el = document.getElementById('freechatTyping');
        if (el) el.remove();
    }

    /** フリーチャット送信 */
    async function sendFreechat() {
        const message = freechatInput.value.trim();
        if (!message) return;

        addFreechatMessage('user', message);
        freechatInput.value = '';
        sendFreechatBtn.disabled = true;
        addFreechatTyping();

        try {
            const data = await apiRequest('/free_chat', { message });
            removeFreechatTyping();
            addFreechatMessage('assistant', data.reply);
        } catch (error) {
            removeFreechatTyping();
            addFreechatMessage('assistant', `⚠️ エラー: ${error.message}`);
        } finally {
            sendFreechatBtn.disabled = false;
            freechatInput.focus();
        }
    }

    sendFreechatBtn.addEventListener('click', sendFreechat);

    freechatInput.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            sendFreechat();
        }
    });

    /** フリーチャット: 会話クリア */
    clearFreechatBtn.addEventListener('click', async () => {
        if (!confirm('AIチャットの会話をクリアしますか？')) return;
        try {
            await apiRequest('/clear_free_chat');
            freechatMessages.innerHTML = '';
            if (freechatPlaceholder) freechatPlaceholder.style.display = 'flex';
        } catch (error) {
            alert(`エラー: ${error.message}`);
        }
    });
});
