"""セキュリティの自動点検。読み取り専用で、外部通信をせず、秘密の値を出力しない。

使い方: python check.py [プロジェクトのフォルダ]
"""

import ast
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
SKIP_DIRS = {".venv", "venv", ".git", "__pycache__", "node_modules"}
SKILL_DIR = Path(__file__).resolve().parents[1]
SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_-]{30,}"),
    re.compile(r"\bAQ\.[0-9A-Za-z_-]{20,}"),
    re.compile(r"""(?i)(?:api_?key|secret|token|password)\w*["']?\s*[:=]\s*["'][^"'\s]{16,}["']"""),
]
RISKY_CALLS = {
    "eval": "文字列をコードとして実行",
    "exec": "文字列をコードとして実行",
    "os.system": "OS のコマンドを実行",
    "os.popen": "OS のコマンドを実行",
    "pickle.load": "信頼できないデータでコードが動く",
    "pickle.loads": "信頼できないデータでコードが動く",
    "yaml.load": "読み込み方によってはコードが動く",
    "st.html": "HTML をそのまま表示",
    "components.html": "HTML やスクリプトをそのまま表示",
    "st.components.v1.html": "HTML やスクリプトをそのまま表示",
}


def report(level: str, message: str) -> None:
    print(f"[{level}] {message}")


def files():
    for path in ROOT.rglob("*"):
        parts = path.relative_to(ROOT).parts
        if not path.is_file() or SKIP_DIRS & set(parts) or SKILL_DIR in path.parents:
            continue
        if path.stat().st_size <= 2_000_000:
            yield path


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def git(*args: str) -> str | None:
    try:
        done = subprocess.run(
            ["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
    except FileNotFoundError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def env_secrets() -> list[str]:
    path = ROOT / ".env"
    if not path.is_file():
        return []
    values = []
    for line in read(path).splitlines():
        name, sep, value = line.partition("=")
        if sep and not name.strip().startswith("#") and re.search(r"KEY|TOKEN|SECRET|PASSWORD", name, re.I):
            value = value.strip().strip("\"'")
            if len(value) >= 12:
                values.append(value)
    return values


def check_secrets() -> None:
    print("\n## API キー")
    secrets = env_secrets()
    report("情報", f".env のキー: {'あり' if secrets else 'なし'}(値は表示しません)")
    found = False
    for path in files():
        if rel(path) in (".env", ".streamlit/secrets.toml"):
            continue
        for number, line in enumerate(read(path).splitlines(), 1):
            if any(s in line for s in secrets):
                report("要対応", f"{rel(path)}:{number} に .env と同じキーが書かれています")
                found = True
            elif any(p.search(line) for p in SECRET_PATTERNS):
                report("要対応", f"{rel(path)}:{number} にキーやパスワードらしい文字列があります")
                found = True
    if not found:
        report("OK", ".env 以外にキーらしい文字列は見つかりませんでした")


def check_git() -> None:
    print("\n## Git")
    ignore = ROOT / ".gitignore"
    lines = {line.strip().strip("/") for line in read(ignore).splitlines()} if ignore.is_file() else set()
    if lines & {".env", ".env*", "*.env"}:
        report("OK", ".gitignore で .env を除外しています")
    else:
        report("要対応", ".gitignore に .env がありません")
    if (ROOT / ".streamlit/secrets.toml").is_file() and not lines & {".streamlit", ".streamlit/secrets.toml"}:
        report("要対応", ".gitignore に .streamlit/secrets.toml がありません")
    if git("rev-parse", "--git-dir") is None:
        report("情報", "Git 管理外です(履歴の点検は不要)")
        return
    for name in (".env", ".streamlit/secrets.toml"):
        if git("ls-files", "--", name):
            report("要対応", f"{name} が Git に登録されています")
        if git("log", "--all", "--format=%h", "--", name):
            report("要対応", f"{name} が Git の過去の履歴にあります")
    for secret in env_secrets():
        # -S に渡すとプロセス一覧にキーが見えるため、履歴を読み出して Python 側で照合する
        if secret in (git("log", "--all", "-p", "--no-color") or ""):
            report("要対応", "現在のキーが Git の過去の履歴に含まれています")


def check_server() -> None:
    print("\n## 公開範囲")
    config = {}
    for path in (Path.home() / ".streamlit/config.toml", ROOT / ".streamlit/config.toml"):
        if path.is_file():
            try:
                config.update(tomllib.loads(read(path)).get("server", {}))
            except tomllib.TOMLDecodeError:
                report("注意", f"{path.name} を読み取れませんでした")
    if config.get("address") in ("localhost", "127.0.0.1", "::1"):
        report("OK", f"設定では、この PC だけに公開します(server.address = {config['address']})")
    else:
        report("注意", "server.address が未設定か外部向けです。同じネットワークの他の機器から開ける可能性があります")
    for name in ("enableXsrfProtection", "enableCORS"):
        if config.get(name) is False:
            report("注意", f"保護機能 server.{name} が無効です")

    port = str(config.get("port", 8501))
    try:
        output = subprocess.run(["netstat", "-an"], capture_output=True, text=True, errors="replace").stdout
    except FileNotFoundError:
        report("未確認", "netstat がないため、稼働中の待ち受け先を確認できません")
        return
    # 待ち受け中の行は、相手側のポートが 0 または * になる(表示言語に依存しない)
    local = {
        m[1] for m in re.finditer(rf"(?im)^\s*tcp\S*\s+(?:\d+\s+\d+\s+)?(\S+)[:.]{port}\s+\S+:(?:0|\*)\s", output)
    }
    if not local:
        report("情報", f"ポート {port} は待ち受けていません(アプリは停止中か、別のポートです)")
    elif local <= {"127.0.0.1", "[::1]", "::1"}:
        report("OK", f"ポート {port} は、この PC からだけ接続できます")
    else:
        report("注意", f"ポート {port} は全ネットワーク向けに待ち受け中です(実際に届くかはファイアウォール次第)")


def dotted(node: ast.AST) -> str:
    if isinstance(node, ast.Attribute):
        return f"{dotted(node.value)}.{node.attr}"
    return node.id if isinstance(node, ast.Name) else ""


def is_const(node: ast.AST | None, value: object) -> bool:
    return isinstance(node, ast.Constant) and node.value is value


def check_code() -> None:
    print("\n## コード")
    found = False
    calls = 0
    for path in files():
        if path.suffix != ".py":
            continue
        try:
            tree = ast.parse(read(path))
        except SyntaxError as e:
            report("未確認", f"{rel(path)}:{e.lineno} を解析できませんでした")
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = dotted(node.func)
            method = node.func.attr if isinstance(node.func, ast.Attribute) else name
            args = {k.arg: k.value for k in node.keywords}
            problems = []
            if name in RISKY_CALLS:
                problems.append(f"{name}: {RISKY_CALLS[name]}")
            if name.startswith("subprocess."):
                problems.append(f"{name}: 外部プログラムを実行")
            if is_const(args.get("unsafe_allow_html"), True):
                problems.append("unsafe_allow_html=True: HTML をそのまま表示")
            if is_const(args.get("verify"), False):
                problems.append("verify=False: 通信相手の確認が無効")
            if name.endswith("interactions.create") or (method == "create" and "system_instruction" in args):
                calls += 1
                if not is_const(args.get("store"), False):
                    problems.append("Gemini 呼び出しに store=False がなく、履歴が Google 側に残る")
            for problem in problems:
                report("注意", f"{rel(path)}:{node.lineno} {problem}")
                found = True
    report("情報", f"Gemini の呼び出し箇所: {calls} 件")
    if not found:
        report("OK", "危険な書き方の既知の形は見つかりませんでした")


def check_dependencies() -> None:
    print("\n## 依存ライブラリ")
    path = ROOT / "requirements.txt"
    if not path.is_file():
        report("注意", "requirements.txt がありません")
        return
    lines = [x.split("#")[0].strip() for x in read(path).splitlines()]
    loose = [x for x in lines if x and not x.startswith("-") and "==" not in x]
    if loose:
        report("情報", f"バージョンを固定していないもの: {', '.join(loose)}")
    report("未確認", "既知の脆弱性(pip-audit による検査が必要)")


if __name__ == "__main__":
    print(f"点検対象: {ROOT}")
    for check in (check_secrets, check_git, check_server, check_code, check_dependencies):
        check()
