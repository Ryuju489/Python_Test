import streamlit as st

import prompts
import ui

with st.form("email"):
    received = st.text_area("受信メール *", key="in_email_received", height=220)
    points = st.text_area(
        "返信の要点 *", key="in_email_points", placeholder="例: 参加する。15 日の午後なら可能。資料は前日までに送る"
    )
    left, right = st.columns(2)
    relation = left.selectbox(
        "相手との関係", ["取引先・顧客", "上司・目上の人", "同僚", "友人・知人", "初めて連絡する相手"], key="in_email_relation"
    )
    politeness = right.selectbox("丁寧さ", ["標準的な丁寧さ", "とても丁寧", "ややくだけた感じ"], key="in_email_politeness")
    signature = st.text_input("署名", key="in_email_signature", placeholder="空欄なら【署名】と入ります")
    submitted = st.form_submit_button("返信文を作る", type="primary")

if submitted:
    if received.strip() and points.strip():
        ui.generate(
            "email", "メール返信", prompts.email_reply(received, points, relation, politeness, signature), plain=True
        )
    else:
        st.warning("受信メールと返信の要点を入力してください。")

ui.show_result("email")
