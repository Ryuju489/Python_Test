import streamlit as st

import prompts
import ui

with st.form("blog"):
    topic = st.text_area("テーマ *", key="in_blog_topic", placeholder="例: 在宅勤務で集中力を保つ方法")
    left, right = st.columns(2)
    reader = left.text_input("想定読者", key="in_blog_reader", placeholder="例: 在宅勤務を始めた会社員")
    keywords = right.text_input("キーワード", key="in_blog_keywords", placeholder="例: 在宅勤務, 集中力")
    style = left.selectbox("文体", ["です・ます調", "だ・である調", "親しみやすい話し言葉"], key="in_blog_style")
    length = right.selectbox(
        "文字数の目安", ["1,000 文字", "2,000 文字", "3,000 文字", "5,000 文字"], key="in_blog_length"
    )
    notes = st.text_area("補足(体験談、入れたい情報など)", key="in_blog_notes")
    submitted = st.form_submit_button("構成案を作る", type="primary")

if submitted:
    if topic.strip():
        brief = prompts.blog_brief(topic, reader, keywords, style, length, notes)
        outline = ui.stream_to_screen(*prompts.blog_outline(brief))
        if outline:
            # 本文も構成案と同じ条件で書くため、この時点の条件を残す
            st.session_state.blog_brief = brief
            st.session_state.in_blog_outline = outline
    else:
        st.warning("テーマを入力してください。")

if "blog_brief" in st.session_state:
    st.subheader("構成案")
    outline = st.text_area("自由に書き換えてから本文を作れます", key="in_blog_outline", height=350)
    if st.button("この構成で本文を書く", type="primary", disabled=not outline.strip()):
        ui.generate("blog", "ブログ記事", prompts.blog_article(st.session_state.blog_brief, outline))

ui.show_result("blog")
