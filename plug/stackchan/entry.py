#!/usr/bin/env python3
"""スタックチャンプラグの生成入口（通常版同梱構成）。

入力は文書生成スキルの出力形を想定する:
  --text-file  表情タグ入り返信文
  --speaker    話者番号
  --credit     確定済みクレジット（任意。無ければ話者番号から自動組み立て）
  --out        出力カードHTML
  --history-id 履歴ID

明示的に「スタックちゃんで」と言われたときだけ呼ばれる（🎨巡回には入れない）。
通常版ルートは環境変数 MINI_PLAYER_ROOT、無ければ
plug/stackchan/ から2つ上（同梱時の通常版ルート）。

失敗時の落とし先: プラグ生成が失敗したら通常版同梱Ultra
（<通常版ルート>/make_ultra.py）で作り直し、返事自体は止めない。
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NORMAL = Path(os.environ["MINI_PLAYER_ROOT"]).expanduser() if os.environ.get("MINI_PLAYER_ROOT") else ROOT.parents[1]


def resolve_speaker(explicit):
    """明示指定が最優先。無ければ直前カードの状態から選択話者を読む。
    ロック中（fixedSpeaker）は固定話者。状態の出所は
    MINI_PANEL_WIDGET_STATE（widget.stateで読んだJSON）→
    state-<chat>.json（sync_state.pyの同期先）の順。"""
    if explicit is not None:
        return str(explicit)
    chat = os.environ.get("MINI_PANEL_CHAT", "").strip() or "default"
    state = {}
    sp = NORMAL / f"state-{chat}.json"
    if sp.exists():
        try: state = json.loads(sp.read_text(encoding="utf-8"))
        except Exception: state = {}
    ws = os.environ.get("MINI_PANEL_WIDGET_STATE")
    if ws:
        try: incoming = json.loads(ws)
        except Exception: incoming = {}
        last_p = NORMAL / f"last-history-{chat}.txt"
        last = last_p.read_text().strip() if last_p.exists() else ""
        if not last or str(incoming.get("historyId") or "") == last:
            for k in ("speakerId", "fixedSpeaker"):
                if k in incoming: state[k] = incoming[k]
    fixed = state.get("fixedSpeaker")
    if fixed is not None:
        return str(fixed)
    sel = state.get("speakerId")
    return str(sel) if sel is not None else "0"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-file", type=Path, required=True)
    ap.add_argument("--speaker", default=None, help="話者番号、または ws:<声の名前>。省略時は直前カードの選択話者（ロック中は固定話者）を使う")
    ap.add_argument("--credit", default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--history-id", required=True)
    ap.add_argument("--format", default="mp3", choices=["mp3"],
                    help="音声形式。スタックチャンはOpus禁止（iPhoneでcurrentTimeが0のまま・無音化するため）")
    ap.add_argument("--face", default="simple", choices=["simple", "dog", "deal-with-it"])
    a = ap.parse_args()
    a.speaker = resolve_speaker(a.speaker)

    cmd = [sys.executable, str(ROOT / "make_card.py"),
           "--text-file", str(a.text_file), "--speaker", str(a.speaker),
           "--out", str(a.out), "--history-id", a.history_id, "--format", a.format, "--face", a.face]
    if a.credit:
        cmd += ["--credit", a.credit]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0:
        print(r.stdout.strip())
        return
    print(f"[stackchan-plug] 生成失敗、通常カードに落とします: {(r.stderr or r.stdout).strip()}",
          file=sys.stderr)
    # システムボイスは落とし先（通常版Ultra）で作れない。一時ファイルを
    # 作る前に止める（作ってから止めると .fallback.clean.txt が残る）
    if str(a.speaker).startswith("ws:"):
        raise SystemExit((r.stderr or r.stdout).strip() or "stackchan plug failed")
    # 落とし先には表情タグを抜いた文を渡す（タグを字幕・読み上げに出さない）
    raw = a.text_file.read_text(encoding="utf-8")
    clean = re.sub(r"\[(neutral|happy|angry|sad|sleepy|doubtful)\]", "", raw)
    clean_file = a.out.with_suffix(".fallback.clean.txt")
    clean_file.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, MINI_PANEL_CHAT="ultra")
    try:
        clean_file.write_text(clean, encoding="utf-8")
        r2 = subprocess.run(
            [sys.executable, str(NORMAL / "make_ultra.py"), "--text-file", str(clean_file),
             "--speaker", str(a.speaker), "--out", str(a.out), "--history-id", a.history_id, "--format", a.format],
            capture_output=True, text=True, env=env)
    finally:
        clean_file.unlink(missing_ok=True)
    if r2.returncode:
        raise SystemExit((r2.stderr or r2.stdout).strip())
    print(a.out, "fallback=ultra")


if __name__ == "__main__":
    main()
