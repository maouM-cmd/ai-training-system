"""
AI成果物・説明力養成システム - メインアプリケーション
Flask + Jinja2 + Ollama

セッションデータ（チャット履歴、分析結果）はサーバーサイドの
インメモリストアに保持し、クッキーにはセッションIDのみ格納する。
"""

import os
import uuid
from flask import (Flask, render_template, request, jsonify, session)

from ollama_client import check_ollama_status, generate_response
from prompts import (
    PERSONAS, DEVELOPMENT_PHASES, ARTIFACT_TYPES,
    build_analysis_prompt, build_review_question_prompt,
    build_evaluation_prompt
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

# Ollamaのデフォルトモデル（環境変数で上書き可能）
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "llama3")

# サーバーサイドのインメモリセッションストア
# Flaskのcookieベースsessionではチャット履歴が4KBを超えるため、
# サーバー側に保持する。
_session_store = {}


def get_session_data() -> dict:
    """セッションデータを取得（なければ初期化）する。"""
    if "sid" not in session:
        session["sid"] = str(uuid.uuid4())

    sid = session["sid"]
    if sid not in _session_store:
        _session_store[sid] = {
            "analysis_result": None,
            "chat_history": [],
            "is_analyzed": False,
            "settings": {
                "persona": "senior_engineer",
                "phase": "implementation",
                "artifact_type": "source_code",
                "tech_stack": "",
                "prerequisites": "",
                "artifact_content": "",
                "model": DEFAULT_MODEL
            }
        }
    return _session_store[sid]


@app.route("/")
def index():
    """メインページ表示"""
    store = get_session_data()

    # Ollamaの接続状態を確認
    ollama_status = check_ollama_status()

    return render_template(
        "index.html",
        personas=PERSONAS,
        phases=DEVELOPMENT_PHASES,
        artifact_types=ARTIFACT_TYPES,
        ollama_status=ollama_status,
        default_model=DEFAULT_MODEL,
        settings=store["settings"],
        analysis_result=store["analysis_result"],
        chat_history=store["chat_history"],
        is_analyzed=store["is_analyzed"]
    )


@app.route("/analyze", methods=["POST"])
def analyze():
    """【機能A】リバースエンジニアリング（構造化分析）を実行する"""
    store = get_session_data()

    data = request.get_json()
    persona = data.get("persona", "senior_engineer")
    phase = data.get("phase", "implementation")
    artifact_type = data.get("artifact_type", "source_code")
    tech_stack = data.get("tech_stack", "")
    prerequisites = data.get("prerequisites", "")
    artifact_content = data.get("artifact_content", "")
    model = data.get("model", DEFAULT_MODEL)
    input_mode = data.get("input_mode", "artifact")  # 'artifact' or 'description'

    # 入力バリデーション
    if not artifact_content.strip():
        return jsonify({"success": False, "error": "成果物の内容を入力してください。"}), 400

    store["settings"] = {
        "persona": persona,
        "phase": phase,
        "artifact_type": artifact_type,
        "tech_stack": tech_stack,
        "prerequisites": prerequisites,
        "artifact_content": artifact_content,
        "model": model,
        "input_mode": input_mode
    }

    # 分析プロンプト生成
    prompt = build_analysis_prompt(
        tech_stack=tech_stack,
        prerequisites=prerequisites,
        artifact_content=artifact_content,
        phase=phase,
        artifact_type=artifact_type,
        input_mode=input_mode
    )

    # Ollamaへリクエスト
    result = generate_response(prompt, model=model)

    if not result["success"]:
        return jsonify({"success": False, "error": result["error"]}), 500

    # 分析結果を保存
    store["analysis_result"] = result["response"]
    store["is_analyzed"] = True
    store["chat_history"] = []  # 新しい分析なのでチャット履歴をリセット

    return jsonify({
        "success": True,
        "analysis": result["response"]
    })


@app.route("/generate_question", methods=["POST"])
def generate_question():
    """【機能B】模擬レビューの質問を生成する"""
    store = get_session_data()

    if not store["is_analyzed"]:
        return jsonify({"success": False, "error": "先に成果物の分析を実行してください。"}), 400

    settings = store["settings"]
    model = settings.get("model", DEFAULT_MODEL)

    # 質問生成プロンプト
    prompt = build_review_question_prompt(
        analysis_result=store["analysis_result"],
        persona_key=settings.get("persona", "senior_engineer"),
        tech_stack=settings.get("tech_stack", ""),
        phase=settings.get("phase", "implementation"),
        artifact_type=settings.get("artifact_type", "source_code"),
        chat_history=store["chat_history"]
    )

    result = generate_response(prompt, model=model)

    if not result["success"]:
        return jsonify({"success": False, "error": result["error"]}), 500

    # チャット履歴に質問を追加
    question = result["response"]
    store["chat_history"].append({"role": "assistant", "content": question})

    return jsonify({
        "success": True,
        "question": question
    })


@app.route("/submit_answer", methods=["POST"])
def submit_answer():
    """【機能C】回答を評価し、フィードバックと次の質問を生成する"""
    store = get_session_data()

    data = request.get_json()
    user_answer = data.get("answer", "")

    if not user_answer.strip():
        return jsonify({"success": False, "error": "回答を入力してください。"}), 400

    if not store["is_analyzed"]:
        return jsonify({"success": False, "error": "先に成果物の分析を実行してください。"}), 400

    settings = store["settings"]
    model = settings.get("model", DEFAULT_MODEL)
    chat_history = store["chat_history"]

    # ユーザーの回答をチャット履歴に追加
    chat_history.append({"role": "user", "content": user_answer})

    # 直前の質問を取得
    last_question = ""
    for msg in reversed(chat_history):
        if msg["role"] == "assistant":
            last_question = msg["content"]
            break

    # 評価プロンプト生成
    eval_prompt = build_evaluation_prompt(
        analysis_result=store["analysis_result"],
        question=last_question,
        user_answer=user_answer,
        persona_key=settings.get("persona", "senior_engineer"),
        chat_history=chat_history
    )

    eval_result = generate_response(eval_prompt, model=model)

    if not eval_result["success"]:
        return jsonify({"success": False, "error": eval_result["error"]}), 500

    feedback = eval_result["response"]

    # フィードバックをチャット履歴に追加
    chat_history.append({"role": "assistant", "content": feedback})

    return jsonify({
        "success": True,
        "feedback": feedback
    })


@app.route("/next_question", methods=["POST"])
def next_question():
    """次の質問を生成する（機能Bの再呼び出し）"""
    return generate_question()


@app.route("/free_chat", methods=["POST"])
def free_chat():
    """フリーチャット: 成果物のコンテキストを持ちながら自由に対話するエンドポイント"""
    store = get_session_data()

    data = request.get_json()
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"success": False, "error": "メッセージを入力してください。"}), 400

    settings = store["settings"]
    model = settings.get("model", DEFAULT_MODEL)
    analysis_result = store.get("analysis_result") or ""
    tech_stack = settings.get("tech_stack", "")
    phase = settings.get("phase", "implementation")
    phase_name = DEVELOPMENT_PHASES.get(phase, phase)

    # フリーチャット履歴を取得（模擬レビューとは別管理）
    free_chat_history = store.get("free_chat_history", [])

    # システムプロンプト: 成果物のコンテキストを持つ親切なAIアシスタント
    context = ""
    if analysis_result:
        context = f"""
現在、ユーザーは以下の成果物について学習中です。
【開発工程】{phase_name}
【技術スタック】{tech_stack if tech_stack else '未指定'}
【成果物の分析結果（概要）】{analysis_result[:400]}

このコンテキストを踏まえて会話してください。
"""

    system_prompt = f"""あなたは親切で知識豊富なエンジニアのメンターです。
日本語で自然に会話してください。
技術的な質問には具体的に答え、難しい概念はわかりやすく説明します。
堅苦しくなく、フレンドリーな口調で話してください。
{context}"""

    # メッセージ履歴を構築
    messages = [{"role": "system", "content": system_prompt}]
    for msg in free_chat_history[-10:]:  # 直近10件
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    # Ollama chat API 呼び出し
    from ollama_client import chat_response
    result = chat_response(messages=messages, model=model)

    if not result["success"]:
        return jsonify({"success": False, "error": result["error"]}), 500

    ai_reply = result["response"]

    # 履歴に追加
    free_chat_history.append({"role": "user", "content": user_message})
    free_chat_history.append({"role": "assistant", "content": ai_reply})
    store["free_chat_history"] = free_chat_history

    return jsonify({"success": True, "reply": ai_reply})


@app.route("/clear_free_chat", methods=["POST"])
def clear_free_chat():
    """フリーチャット履歴をクリアする"""
    store = get_session_data()
    store["free_chat_history"] = []
    return jsonify({"success": True})


@app.route("/reset", methods=["POST"])
def reset_session():
    """セッションをリセットする"""
    sid = session.get("sid")
    if sid and sid in _session_store:
        del _session_store[sid]
    session.clear()
    return jsonify({"success": True})


@app.route("/status")
def status():
    """Ollamaの接続状態を確認する"""
    ollama_status = check_ollama_status()
    return jsonify(ollama_status)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000, use_reloader=False)
