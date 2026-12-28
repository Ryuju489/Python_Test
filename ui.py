"""全機能で共通の画面部品。

session_state のキー:
- in_*      入力欄。app.py がページ移動後も値を保持する
- result_*  機能ごとの最新の生成結果
- history   生成結果の履歴(新しい順)
"""

import re
from datetime import datetime

import streamlit as st

import prompts
from gemini_client import GeminiError, stream_text


def _preview(text: str) -> str:
    """AI の文章を、安全に Markdown 表示できる形にする。"""
    # 外部画像は表示するだけで通信が起き、URL に入力内容を埋め込まれると漏れるため、文字のまま出す。
    # コードブロックの判定をすり抜けられないよう、コード内も含めて全体に適用する
    text = text.replace("![", r"!\[")
    # コードブロックの外にある $ が数式と解釈されるのを防ぐ
    parts = re.split(r"(```.*?(?:```|\Z))", text, flags=re.DOTALL)
    return "".join(p if p.startswith("```") else p.replace("$", r"\$") for p in parts)


def _render(target, text: str, plain: bool) -> None:
    if plain:
        target.code(text, language=None, wrap_lines=True)
    else:
        target.markdown(_preview(text))


def stream_to_screen(system: str, prompt: str, plain: bool = False) -> str | None:
    """生成の様子を表示し、完成した文章を返す。失敗したら None。"""
    box = st.empty()
    text = ""
    try:
        with st.spinner("生成しています…", show_time=True):
            for chunk in stream_text(st.session_state.in_model, system, prompt):
                text += chunk
                _render(box, text, plain)
    except GeminiError as e:
        # 途中までの文章は box に残し、手動でコピーできるようにする
        st.error(str(e))
        return None
    box.empty()
    return text.strip()


def _save(key: str, name: str, system: str, request: str, text: str, plain: bool) -> None:
    st.session_state[f"result_{key}"] = {
        "name": name, "system": system, "request": request, "text": text, "plain": plain,
    }
    st.session_state.setdefault("history", []).insert(
        0, {"name": name, "time": datetime.now(), "text": text, "plain": plain}
    )


def generate(key: str, name: str, request: tuple[str, str], plain: bool = False) -> None:
    system, prompt = request
    text = stream_to_screen(system, prompt, plain)
    if text:
        _save(key, name, system, prompt, text, plain)


def show_text(text: str, plain: bool, name: str, key: str) -> None:
    """本文、コピー用テキスト、保存ボタンを表示する。"""
    if plain:
        _render(st, text, plain=True)
    else:
        preview, raw = st.tabs(["プレビュー", "コピー用テキスト"])
        _render(preview, text, plain=False)
        _render(raw, text, plain=True)

    left, right = st.columns([3, 1], vertical_alignment="center")
    left.caption(f"{len(re.sub(r'\s', '', text)):,} 文字(空白・改行を除く)")
    ext = "txt" if plain else "md"
    right.download_button(
        "ファイルに保存", text, file_name=f"{name}_{datetime.now():%Y%m%d_%H%M%S}.{ext}",
        mime="text/plain", key=f"download_{key}", on_click="ignore", width="stretch",
    )


def show_result(key: str) -> None:
    """最新の結果と、追加指示の欄を表示する。"""
    result = st.session_state.get(f"result_{key}")
    if not result:
        return
    st.divider()
    st.subheader("生成結果")
    show_text(result["text"], result["plain"], result["name"], key)

    with st.form(f"refine_{key}", clear_on_submit=True):
        instruction = st.text_input("追加の指示", placeholder="例: もう少し短く、結論を先に")
        submitted = st.form_submit_button("この指示で直す")
    if submitted and instruction.strip():
        prompt = prompts.refine(result["request"], result["text"], instruction)
        text = stream_to_screen(result["system"], prompt, result["plain"])
        if text:
            # request は元の依頼のまま残し、指示を重ねても依頼文が膨らまないようにする
            _save(key, result["name"], result["system"], result["request"], text, result["plain"])
            st.rerun()


def load_blog_button(target: str) -> None:
    """作成済みのブログ記事を入力欄 target に読み込むボタン。"""
    article = st.session_state.get("result_blog")

    def load() -> None:
        st.session_state[target] = article["text"]

    if article:
        st.button("作成したブログ記事を読み込む", on_click=load, key=f"load_{target}")
