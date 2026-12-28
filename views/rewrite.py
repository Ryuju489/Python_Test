import streamlit as st

import prompts
import ui

TONES = ["丁寧に", "やさしくわかりやすく", "簡潔に", "ビジネス向けに", "親しみやすく", "説得力のある感じに"]

with st.form("rewrite"):
    text = st.text_area("元の文章 *", key="in_rewrite_text", height=280)
    left, right = st.columns(2)
    tone = left.selectbox("トーン", TONES, key="in_rewrite_tone")
    length = right.selectbox("長さ", ["元と同じくらい", "短くする", "長くする"], key="in_rewrite_length")
    notes = st.text_input("補足", key="in_rewrite_notes", placeholder="例: 専門用語を避ける")
    submitted = st.form_submit_button("書き直す", type="primary")

if submitted:
    if text.strip():
        ui.generate("rewrite", "リライト", prompts.rewrite(text, tone, length, notes))
    else:
        st.warning("元の文章を入力してください。")

ui.show_result("rewrite")
