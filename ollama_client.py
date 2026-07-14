"""
Ollama API連携ユーティリティ
ローカルのOllamaサーバーに対してリクエストを送信する。
"""

import requests

# OllamaのデフォルトAPIエンドポイント
OLLAMA_BASE_URL = "http://localhost:11434"


def check_ollama_status() -> dict:
    """
    Ollamaサーバーの稼働状態を確認する。
    Returns:
        dict: {"available": bool, "models": list, "error": str or None}
    """
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        if response.status_code == 200:
            data = response.json()
            models = [m["name"] for m in data.get("models", [])]
            return {"available": True, "models": models, "error": None}
        else:
            return {"available": False, "models": [],
                    "error": f"Ollamaが応答しましたがステータスコードが異常です: {response.status_code}"}
    except requests.ConnectionError:
        return {"available": False, "models": [],
                "error": "Ollamaサーバーに接続できません。Ollamaが起動しているか確認してください。"}
    except requests.Timeout:
        return {"available": False, "models": [],
                "error": "Ollamaサーバーへの接続がタイムアウトしました。"}
    except Exception as e:
        return {"available": False, "models": [],
                "error": f"予期しないエラー: {str(e)}"}


def generate_response(prompt: str, model: str = "llama3",
                      system_prompt: str = None) -> dict:
    """
    Ollamaにプロンプトを送信し、レスポンスを取得する（ストリーミングなし）。
    Args:
        prompt: ユーザープロンプト
        model: 使用するモデル名
        system_prompt: システムプロンプト（オプション）
    Returns:
        dict: {"success": bool, "response": str, "error": str or None}
    """
    try:
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 2048
            }
        }

        if system_prompt:
            payload["system"] = system_prompt

        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=300  # ローカルLLMは応答が遅い場合があるため余裕を持たせる
        )

        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "response": data.get("response", ""),
                "error": None
            }
        else:
            return {
                "success": False,
                "response": "",
                "error": f"Ollama APIエラー (status {response.status_code}): {response.text}"
            }

    except requests.ConnectionError:
        return {
            "success": False,
            "response": "",
            "error": "Ollamaサーバーに接続できません。Ollamaが起動しているか確認してください。"
        }
    except requests.Timeout:
        return {
            "success": False,
            "response": "",
            "error": "LLMの応答がタイムアウトしました。モデルのサイズやプロンプトの長さを確認してください。"
        }
    except Exception as e:
        return {
            "success": False,
            "response": "",
            "error": f"予期しないエラー: {str(e)}"
        }


def chat_response(messages: list, model: str = "llama3") -> dict:
    """
    Ollamaのchat APIを使用し、メッセージ履歴を渡してレスポンスを取得する。
    Args:
        messages: [{"role": "system"|"user"|"assistant", "content": "..."}]
        model: 使用するモデル名
    Returns:
        dict: {"success": bool, "response": str, "error": str or None}
    """
    try:
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 2048
            }
        }

        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            timeout=300
        )

        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "response": data.get("message", {}).get("content", ""),
                "error": None
            }
        else:
            return {
                "success": False,
                "response": "",
                "error": f"Ollama Chat APIエラー (status {response.status_code}): {response.text}"
            }

    except requests.ConnectionError:
        return {
            "success": False,
            "response": "",
            "error": "Ollamaサーバーに接続できません。"
        }
    except requests.Timeout:
        return {
            "success": False,
            "response": "",
            "error": "LLMの応答がタイムアウトしました。"
        }
    except Exception as e:
        return {
            "success": False,
            "response": "",
            "error": f"予期しないエラー: {str(e)}"
        }
