"""
プロンプトテンプレート定義
機能A（構造化分析）、機能B（質問生成）、機能C（評価・フィードバック）の
各プロンプトを独立して管理する。
"""

# ペルソナ定義
PERSONAS = {
    "senior_engineer": {
        "name": "厳格なシニアエンジニア",
        "description": "10年以上の実務経験を持つ厳格なシニアエンジニア。技術的な正確さと設計思想を重視する。甘い回答には容赦なくツッコミを入れる。",
        "tone": "厳しいが的確で、技術的な深さを求める口調。"
    },
    "tech_lead": {
        "name": "質問多めのテックリード",
        "description": "チームを率いるテックリード。「なぜ？」を繰り返し、思考プロセスを深掘りする。一見優しいが、本質的な理解を確認するまで追及する。",
        "tone": "穏やかだが鋭く、「なるほど、でもさ…」と深掘りしてくる口調。"
    },
    "pm": {
        "name": "厳格なプロジェクトマネージャー",
        "description": "プロジェクト全体の品質と進捗を管理するPM。工程の意図や前後の整合性、ドキュメントの必要性について厳しく問う。",
        "tone": "ビジネス寄りで、プロセスの妥当性や品質管理を重視する口調。"
    },
    "non_engineer_client": {
        "name": "非エンジニアの顧客",
        "description": "技術的なバックグラウンドを持たないクライアント。専門用語を使わずに、分かりやすく説明してほしいと要求する。",
        "tone": "「それって簡単に言うとどういうこと？」と噛み砕いた説明を求める口調。"
    }
}

# 開発工程の定義
DEVELOPMENT_PHASES = {
    "requirements": "要件定義",
    "basic_design": "基本設計",
    "flow_design": "処理フロー図作成",
    "json_definition": "JSON定義書作成",
    "review": "各種レビュー",
    "unit_test_spec": "単体試験仕様書作成",
    "implementation": "製造（コーディング）",
    "implementation_learning": "製造学習",
    "test_case_creation": "テストケース作成",
    "unit_test_execution": "単体試験実施",
    "integration_test": "結合試験仕様書作成・実施",
    "retrospective": "振り返り"
}

# 成果物の種類
ARTIFACT_TYPES = {
    "source_code": "ソースコード",
    "design_document": "設計書ドキュメント",
    "test_specification": "テスト仕様書",
    "flow_diagram": "処理フロー図・図表",
    "definition_file": "定義ファイル（JSON/YAML等）",
    "review_record": "レビュー記録",
    "other": "その他"
}


def build_analysis_prompt(tech_stack: str, prerequisites: str,
                          artifact_content: str, phase: str,
                          artifact_type: str,
                          input_mode: str = "artifact") -> str:
    """
    【機能A】リバースエンジニアリング（構造化分析）プロンプトを生成する。
    input_mode: 'artifact'=コード/ドキュメント貼り付け, 'description'=口頭説明
    """
    phase_name = DEVELOPMENT_PHASES.get(phase, phase)
    type_name = ARTIFACT_TYPES.get(artifact_type, artifact_type)

    if input_mode == "description":
        content_label = "成果物の説明（コードなし）"
        content_note = "コードは貼り付けられていません。説明文のみを元に分析してください。"
    else:
        content_label = "対象の成果物"
        content_note = ""

    return f"""ソフトウェア開発の専門家として、以下の成果物を日本語で分析してください。

「開発工程」: {phase_name}
「成果物種別」: {type_name}
「技術スタック」: {tech_stack if tech_stack else '未指定'}
「前提条件」: {prerequisites if prerequisites else '未指定'}
{content_note}
## {content_label}:
{artifact_content}

以下の3項目をMarkdown形式で出力してください:

### ① 目的
(この成果物が何を達成しようとしているか、簡潔に)

### ② 構造・ロジック
(全体の構造や処理の流れを箇条書きで)

### ③ 実装/作成の意図
(なぜこの内容・構成になっているか。「{phase_name}」工程のウォーターフォールでの意義も含めて)
"""


def build_review_question_prompt(analysis_result: str, persona_key: str,
                                 tech_stack: str, phase: str,
                                 artifact_type: str,
                                 chat_history: list) -> str:
    """
    【機能B】模擬レビュー（壁打ち）の質問生成プロンプトを生成する。
    """
    persona = PERSONAS.get(persona_key, PERSONAS["senior_engineer"])
    phase_name = DEVELOPMENT_PHASES.get(phase, phase)
    type_name = ARTIFACT_TYPES.get(artifact_type, artifact_type)

    history_text = ""
    if chat_history:
        history_text = "\nこれまでの会話（重複しないこと）:\n"
        for msg in chat_history[-6:]:  # 直近の6件のみ参照
            role = "質問" if msg["role"] == "assistant" else "回答"
            history_text += f"{role}: {msg['content'][:100]}...\n"

    return f"""あなたは「{persona['name']}」です。{persona['description']}
口調: {persona['tone']}

分析結果:
{analysis_result[:800]}

工程: {phase_name} / 成果物: {type_name}
技術スタック: {tech_stack if tech_stack else '未指定'}
{history_text}
指示:
- 質問は必ず1つだけにしてください。
- 成果物がコードの場合: 実装意図や{tech_stack}固有の注意点を問う。
- 成果物が設計書/仕様書の場合: 「なぜ{phase_name}工程でこのドキュメントを作るのか」を問う。

{persona['name']}として、魏い質問をテキストで直接書いてください(見出し不要)。
"""


def build_evaluation_prompt(analysis_result: str, question: str,
                            user_answer: str, persona_key: str,
                            chat_history: list) -> str:
    """
    【機能C】説明の採点・フィードバックプロンプトを生成する。
    """
    persona = PERSONAS.get(persona_key, PERSONAS["senior_engineer"])

    return f"""説明力評価者として、以下の回答を日本語で評価してください。
ペルソナ: {persona['name']}

分析結果(200字以内で参照): {analysis_result[:200]}
質問: {question}
回答: {user_answer}

以下の形式で出力してください:

### 📊 評価
#### 1. ロジックの整合性
(✅良い または ⚠️+具体的な指摘)
#### 2. 分かりやすさ
(✅良い または ⚠️+具体的な指摘)
#### 3. 回答の深さ
(✅良い または ⚠️+具体的な指摘)

### 💡 模範解答
(この質問に対するより良い回答例)
"""
