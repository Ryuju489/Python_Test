import streamlit as st

import prompts
import ui

with st.form("summary"):
    text = st.text_area("元の文章 *", key="in_summary_text", height=280)
    left, right = st.columns(2)
    style = left.selectbox("形式", ["箇条書き", "文章", "3 行", "結論と理由"], key="in_summary_style")
    length = right.selectbox("長さ", ["短め", "標準", "詳しめ"], key="in_summary_length")
    focus = st.text_input("重視する点", key="in_summary_focus", placeholder="例: 費用と期限")
    submitted = st.form_submit_button("要約する", type="primary")

if submitted:
    if text.strip():
        ui.generate("summary", "要約", prompts.summary(text, style, length, focus))
    else:
        st.warning("元の文章を入力してください。")

ui.show_result("summary")
