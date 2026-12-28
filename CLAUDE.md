# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

個人用の AI ライティングツール(Streamlit + Gemini API)。データベースと認証は意図的に持たない。画面の文言とコメントは日本語。ユーザーへの説明も日本語で行う。

## 作業時の注意

- `.env` には本物の API キーが入っている。中身を読んだり、表示したりしない。設定の有無だけを確認する。
- 動作確認で実際の API を呼ぶと、利用枠を消費し、無料枠では入力内容が Google のサービス改善に使われる。通常は下記の疑似応答で確認し、実際に呼ぶときは事前にユーザーに確認する。
- Python 3.12 以上が必要(`ui.py` が f-string の式の中でバックスラッシュを使うため)。

## コマンド(PowerShell)

```powershell
# 初回の準備
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # GEMINI_API_KEY を記入する(既存の .env がある場合は実行しない)

# 起動(http://localhost:8501)
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### 動作確認

テストとリンターは未導入。次のコードをプロジェクト外の一時ファイルに保存し、プロジェクトのフォルダで `.\.venv\Scripts\python.exe <ファイル>` として実行すると、API を呼ばずに 1 画面を確認できる。

```python
import sys
from types import SimpleNamespace as NS
sys.path.insert(0, ".")
import gemini_client
from streamlit.testing.v1 import AppTest

def create(**kwargs):
    yield NS(event_type="step.delta", delta=NS(type="text", text="ダミー"))
    yield NS(event_type="interaction.completed", interaction=NS(status="completed"))

gemini_client.get_setting = lambda name: "dummy" if name == "GEMINI_API_KEY" else ""
gemini_client._get_client = lambda key: NS(interactions=NS(create=create))

# from_file の相対パスは呼び出し元のファイルが基準なので、絶対パスで指定する
at = AppTest.from_file("C:/dev/Python_Test/app.py", default_timeout=30).run()
at = at.switch_page("views/summary.py").run()
at.text_area(key="in_summary_text").set_value("本文")
at = next(b for b in at.button if b.label == "要約する").click().run()
assert not at.exception and at.session_state["result_summary"]["text"] == "ダミー"
```

## 構成

生成の流れ: `views/*.py`(入力フォーム)→ `prompts.py`(依頼文の組み立て)→ `ui.generate()`(逐次表示と保存)→ `gemini_client.stream_text()`(API 呼び出し)→ `ui.show_result()`(結果と追加指示の欄)

- `prompts.py` の各関数は `(システム指示, 依頼文)` を返し、`ui.generate()` にそのまま渡す。例外は `blog_brief()` と `refine()` で、文字列だけを返す。ユーザーが貼り付けた処理対象の文章は `_data()` で囲み、中の指示に従わせない。
- ブログだけは 2 段階で、構成案は `ui.stream_to_screen()` で作り(履歴に残らない)、編集後に本文を `ui.generate()` で作る。本文には、構成案を作った時点の条件 `blog_brief` を使う。
- 追加指示での修正は会話履歴を使わず、元の依頼、現在の文章、指示を毎回まとめて送る(`prompts.refine`)。
- `plain=True` は Markdown を使わない機能(メール、SNS)用。表示方法と保存時の拡張子が変わる。

### 機能を追加するとき

`prompts.py` に関数、`views/` に画面を追加し、`app.py` の `st.navigation` に登録する。

### 連動していて、片方だけ変えると壊れる箇所

- SNS の出力形式: `views/sns.py` は、`prompts.sns()` が指示する区切り行 `---` で案を分けて文字数を数える。X かどうかは結果の名前に含まれる投稿先名で判定するため、`prompts.SNS_RULES` のキーと `views/sns.py` の `X` を一致させる。
- SNS の投稿先: `SNS_RULES` のキーがそのまま画面の選択肢になる。
- ブログ記事の読み込み: SNS とタイトルの画面は `result_blog` を参照する。

### session_state の決まり

- 入力欄のキーは必ず `in_` で始める。Streamlit は非表示の入力欄の値を破棄するため、`app.py` がこの接頭辞のキーを代入し直して、ページ移動後も値を保持している。
- 上記の理由で、入力欄の初期値はウィジェットの `index=` や `default=` ではなく `app.py` の `DEFAULTS` に書く。併用すると Streamlit の警告が出る。
- ボタンには値を代入できないため、ボタンのキーに `in_` を付けない。
- `result_<key>` は機能ごとの最新結果、`history` は全機能の履歴。どちらもページの再読み込みで消える。

### Gemini API

- 使えるモデルは `gemini_client.MODELS` で管理し、先頭が標準になる。`.env` の `GEMINI_MODEL` を設定すると、それが先頭に入る。モデル名は記憶に頼らず、[公式の一覧](https://aistudio.google.com/docs/models)で確認してから変える。
- `google-genai` の Interactions API(`client.interactions.create`)を使う。`generate_content` は SDK で legacy 扱いなので使わない。
- `store=False` は、入力内容を Interactions API の履歴に残さないための設定。
- Gemini 3.5 以降のモデルでは `temperature`、`top_p`、`top_k` が非推奨で、指定しても無視される。
- Interactions API の例外は `google.genai.errors.APIError` ではなく、SDK の非公開モジュールにある別の型。そのため `_describe()` は型ではなく `status_code` 属性で判定している。
- 画面に出すエラーは `GeminiError` に変換する。`ui.stream_to_screen()` が捕捉するのはこの型だけ。
- 設定値は `get_setting()` で読む。環境変数より `.env` が優先され、アプリを再起動しなくても変更が反映される。
