import streamlit as st

import prompts
import ui

ui.load_blog_button("in_titles_text")
with st.form("titles"):
    text = st.text_area("記事の本文や内容の説明 *", key="in_titles_text", height=220)
    left, right = st.columns(2)
    kind = left.selectbox("種類", ["ブログのタイトル", "記事内の見出し", "メールの件名"], key="in_titles_kind")
    taste = right.selectbox(
        "テイスト", ["わかりやすさ重視", "検索されやすさ重視", "興味を引く", "信頼感のある"], key="in_titles_taste"
    )
    keywords = left.text_input("含めたいキーワード", key="in_titles_keywords")
    count = right.slider("案の数", 3, 15, key="in_titles_count")
    submitted = st.form_submit_button("案を出す", type="primary")

if submitted:
    if text.strip():
        ui.generate("titles", "タイトル案", prompts.titles(text, kind, count, taste, keywords))
    else:
        st.warning("内容を入力してください。")

ui.show_result("titles")
