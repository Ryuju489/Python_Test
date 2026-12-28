"""Gemini API の呼び出し。"""

import os
from collections.abc import Iterator
from pathlib import Path

import streamlit as st
from dotenv import dotenv_values
from google import genai
from google.genai import types

ENV_FILE = Path(__file__).parent / ".env"
TIMEOUT_SECONDS = 120  # 応答が途絶えてから諦めるまでの時間

MODELS = {
    "gemini-3.8-flash": "3.8 Flash(標準)",
    "gemini-3.5-flash-lite": "3.5 Flash-Lite(速度優先)",
}


class GeminiError(Exception):
    """画面にそのまま表示できるエラー。"""


def get_setting(name: str) -> str:
    """.env を優先し、なければ環境変数から設定を読む。"""
    # utf-8-sig: メモ帳などが付ける BOM があっても読めるようにする
    value = dotenv_values(ENV_FILE, encoding="utf-8-sig").get(name)
    return (value or os.environ.get(name) or "").strip()


@st.cache_resource
def _get_client(api_key: str) -> genai.Client:
    # SDK は標準だと混雑時(503)に画面へ何も出さず再試行し、数分固まって見える。
    # 再試行せずにすぐエラーを出し、待つかモデルを変えるかをユーザーが選べるようにする
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=TIMEOUT_SECONDS * 1000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


def stream_text(model: str, system: str, prompt: str) -> Iterator[str]:
    """文章を生成し、届いた分から順に返す。"""
    api_key = get_setting("GEMINI_API_KEY")
    if not api_key:
        raise GeminiError("API キーが未設定です。.env に GEMINI_API_KEY を記入してください。")

    received = False
    status = None
    try:
        stream = _get_client(api_key).interactions.create(
            model=model,
            system_instruction=system,
            input=prompt,
            stream=True,
            store=False,  # やり取りを Interactions API の履歴に保存しない
        )
        for event in stream:
            if event.event_type == "step.delta" and event.delta.type == "text":
                received = True
                yield event.delta.text
            elif event.event_type == "error":
                detail = event.error.message if event.error else "詳細不明"
                raise GeminiError(f"生成中にエラーが発生しました: {detail}")
            elif event.event_type == "interaction.completed":
                status = event.interaction.status
    except GeminiError:
        raise
    except Exception as e:  # API のエラーと通信断をまとめて画面用の文言にする
        raise GeminiError(_describe(e)) from e

    if not received:
        raise GeminiError("文章が返ってきませんでした。入力内容を変えて試してください。")
    if status != "completed":
        raise GeminiError("生成が途中で終わりました。文字数を減らすか、もう一度試してください。")


def _describe(e: Exception) -> str:
    # Interactions API のエラー型は SDK の非公開モジュールにあるため、属性で判定する
    code = getattr(e, "status_code", None)
    message = getattr(e, "message", None) or str(e)
    if "Timeout" in type(e).__name__:
        return f"{TIMEOUT_SECONDS} 秒待っても応答がありませんでした。もう一度試すか、サイドバーで別のモデルを選んでください。"
    if code is None:
        return f"Gemini に接続できませんでした({type(e).__name__}): {message}"
    if code in (401, 403) or "api key" in message.lower():
        return "API キーが無効か、権限がありません。.env の GEMINI_API_KEY を確認してください。"
    if code == 404:
        return "選択したモデルが見つかりません。サイドバーで別のモデルを選んでください。"
    if code == 429:
        return "利用上限に達しました。しばらく待つか、別のモデルを選んでください。"
    if code >= 500:
        return "選択中のモデルが混み合っています。サイドバーで別のモデルを選ぶか、少し待って再実行してください。"
    return f"Gemini API エラー({code}): {message}"
