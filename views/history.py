import streamlit as st

import ui

history = st.session_state.get("history", [])
st.caption("ページを再読み込みするか、アプリを終了すると消えます。残したい文章はファイルに保存してください。")

if not history:
    st.info("まだ履歴はありません。")

for i, item in enumerate(history):
    with st.expander(f"{item['time']:%H:%M:%S} {item['name']}"):
        ui.show_text(item["text"], item["plain"], item["name"], f"history_{i}")
