"""AI ライティングツール。起動: streamlit run app.py"""

import streamlit as st

from gemini_client import MODELS, get_setting

st.set_page_config(page_title="AI ライティングツール", page_icon="✍️")

# 先頭以外を初期値にする入力欄。ウィジェット側の index などと併用すると警告が出るため、ここで設定する
DEFAULTS = {
    "in_blog_length": "2,000 文字",
    "in_summary_length": "標準",
    "in_proof_checks": ["誤字脱字", "文法・助詞", "表記ゆれ", "敬語"],
    "in_sns_count": 3,
    "in_sns_hashtags": 2,
    "in_titles_count": 8,
}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)

# 表示されていない入力欄の値は Streamlit が破棄するため、代入し直して保持する
for key in list(st.session_state):
    if key.startswith("in_"):
        st.session_state[key] = st.session_state[key]

page = st.navigation(
    {
        "書く": [
            st.Page("views/blog.py", title="ブログ記事", icon=":material/article:", default=True),
            st.Page("views/email_reply.py", title="メール返信", icon=":material/mail:"),
            st.Page("views/sns.py", title="SNS 投稿文", icon=":material/share:"),
            st.Page("views/titles.py", title="タイトル・見出し", icon=":material/title:"),
        ],
        "整える": [
            st.Page("views/summary.py", title="要約", icon=":material/compress:"),
            st.Page("views/proofread.py", title="校正", icon=":material/spellcheck:"),
            st.Page("views/rewrite.py", title="リライト", icon=":material/edit_note:"),
        ],
        "記録": [st.Page("views/history.py", title="履歴", icon=":material/history:")],
    }
)

with st.sidebar:
    custom = get_setting("GEMINI_MODEL")
    options = list(dict.fromkeys(([custom] if custom else []) + list(MODELS)))
    st.selectbox("モデル", options, format_func=lambda m: MODELS.get(m, m), key="in_model")
    if not get_setting("GEMINI_API_KEY"):
        st.warning("API キーが未設定です。.env.example を .env にコピーして記入してください。")

st.title(page.title)
page.run()
