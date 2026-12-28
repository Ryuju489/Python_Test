import re

import streamlit as st

import prompts
import ui

X = "X(旧 Twitter)"
X_LIMIT = 280


def x_length(post: str) -> int:
    """X の数え方による長さ。全角は 2、半角は 1、URL は一律 23。"""
    post, urls = re.subn(r"https?://[!-~]+", "", post)
    narrow = ((0, 4351), (8192, 8205), (8208, 8223), (8242, 8247))
    return urls * 23 + sum(1 if any(a <= ord(c) <= b for a, b in narrow) else 2 for c in post)


ui.load_blog_button("in_sns_source")
with st.form("sns"):
    source = st.text_area("もとになる記事や伝えたい内容 *", key="in_sns_source", height=220)
    left, right = st.columns(2)
    platform = left.selectbox("投稿先", list(prompts.SNS_RULES), key="in_sns_platform")
    tone = right.selectbox("トーン", ["親しみやすい", "専門的", "熱意のある", "落ち着いた"], key="in_sns_tone")
    count = left.slider("案の数", 1, 5, key="in_sns_count")
    hashtags = right.slider("ハッシュタグの数", 0, 10, key="in_sns_hashtags")
    url = st.text_input("載せる URL", key="in_sns_url")
    emoji = st.checkbox("絵文字を使う", key="in_sns_emoji")
    submitted = st.form_submit_button("投稿文を作る", type="primary")

if submitted:
    if source.strip():
        # 投稿先は結果と一緒に覚え、後で選択を変えても文字数の判定がずれないようにする
        name = f"SNS 投稿文({platform})"
        ui.generate("sns", name, prompts.sns(source, platform, count, tone, hashtags, emoji, url), plain=True)
    else:
        st.warning("もとになる内容を入力してください。")

ui.show_result("sns")

result = st.session_state.get("result_sns")
if result and X in result["name"]:
    st.caption(f"X の文字数(半角換算、上限 {X_LIMIT}。絵文字は多めに数える場合があります)")
    posts = [p.strip() for p in re.split(r"(?m)^\s*---+\s*$", result["text"]) if p.strip()]
    for i, post in enumerate(posts, 1):
        size = x_length(post)
        if size > X_LIMIT:
            st.warning(f"案 {i}: {size} / {X_LIMIT}(上限を超えています)")
        else:
            st.write(f"案 {i}: {size} / {X_LIMIT}")
