import streamlit as st

import prompts
import ui

CHECKS = ["誤字脱字", "文法・助詞", "表記ゆれ", "敬語", "読みやすさ", "冗長な表現"]

with st.form("proofread"):
    text = st.text_area("校正する文章 *", key="in_proof_text", height=280)
    checks = st.multiselect("確認する観点 *", CHECKS, key="in_proof_checks")
    submitted = st.form_submit_button("校正する", type="primary")

if submitted:
    if text.strip() and checks:
        ui.generate("proof", "校正", prompts.proofread(text, checks))
    else:
        st.warning("文章を入力し、観点を 1 つ以上選んでください。")

ui.show_result("proof")
