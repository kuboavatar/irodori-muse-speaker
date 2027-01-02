#!/usr/bin/env python3
"""返事の生成プロセス。Lock中はその話者だけ、WebSpeech Lockは生成なし。"""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHAT = os.environ.get("MINI_PANEL_CHAT", "").strip() or "default"
STATE_P = ROOT / f"state-{CHAT}.json"
LAST_HISTORY_P = ROOT / f"last-history-{CHAT}.txt"

# 話者IDの大小で振り分けず、既知の話者だけを明示する（make_ultra.py と揃える）。
SPEAKER_SCRIPTS = {
    0: "precache_irodori.py",
    10: "precache_irodori.py",
    350000: "precache_chibi.py",
    350001: "precache_chibi.py",
    900001: "precache_muse.py",
}

def speakers_of(state):
    fixed = state.get("fixedSpeaker")
    if isinstance(fixed, int):
        return [fixed]
    if isinstance(fixed, str):  # ws:名前
        return []
    selected = state.get('speakerId')
    return [selected] if isinstance(selected, int) else []

def script_for(sp):
    if sp in SPEAKER_SCRIPTS:
        return SPEAKER_SCRIPTS[sp]
    # VOICEVOX互換・各受け口の棚（engines.json）: 500000〜659999
    if isinstance(sp, int) and 500000 <= sp < 660000:
        return "precache_vv.py"
    return None

def python_for(script):
    # chibi用Pythonは make_ultra.py と同じく
    # CHIBI_PYTHON → 直下の .venv/bin/python → 起動時のPython の順で選ぶ。
    # 素の python3 だと chibi_tts が入っていない環境で import に失敗する。
    if script == "precache_chibi.py":
        venv_py = ROOT / ".venv/bin/python"
        return (os.environ.get("CHIBI_PYTHON")
                or (str(venv_py) if venv_py.exists() else sys.executable))
    return "python3"

def run(script, text_file, env):
    r = subprocess.run([python_for(script), script, "--text-file", text_file],
                       cwd=ROOT, env=env, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit((r.stderr or r.stdout).strip() or f"{script} failed")

def main():
    reply, summary, out, hid = sys.argv[1:5]
    state = json.loads(STATE_P.read_text())
    # 直前カードの状態を生成前に必ず写す。widget.stateで読んだJSONを
    # MINI_PANEL_WIDGET_STATE で渡す。初回だけ '{}' で通す。
    _ws = os.environ.get("MINI_PANEL_WIDGET_STATE")
    if not _ws:
        raise SystemExit("直前カードの状態が未取得です。last-widget-<chat>.txt のカードを widget.state で読み、MINI_PANEL_WIDGET_STATE にJSONを渡してください（初回は '{}'）")
    _incoming = json.loads(_ws)
    # 保険: 直前カードの履歴IDと合わない状態（手書き・古い状態）は
    # 上書きを捨て、止めずに最後の同期状態で生成を続ける。
    # 本筋は毎回直前カードの状態を読むことであり、これは代わりにならない。
    _last = LAST_HISTORY_P.read_text().strip() if LAST_HISTORY_P.exists() else ""
    if _last and str(_incoming.get("historyId") or "") != _last:
        print(f"[state-guard] historyId mismatch: "
              f"got={_incoming.get('historyId')!r} want={_last!r}; "
              "状態の上書きを捨て、最後の同期状態で生成します",
              file=sys.stderr)
        _incoming = {}
    for _k in ("auto", "mode", "speakerId", "speed", "gapMs", "fixedSpeaker", "skin", "subtitleOn", "faceName", "emoticonOn"):
        if _k in _incoming:
            state[_k] = _incoming[_k]
    STATE_P.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    selected = state.get("speakerId", 0)
    speakers = speakers_of(state)
    # スタックチャンプラグ: 明示指定（MINI_PANEL_STACKCHAN=1）のときだけ。
    # 🎨巡回・状態には乗せない。失敗時はプラグ側が通常カードに落とす。
    if os.environ.get("MINI_PANEL_STACKCHAN") == "1":
        fixed = state.get("fixedSpeaker")
        if isinstance(fixed, str) and fixed.startswith("ws:"):
            sp = fixed
        else:
            sp = speakers[0] if speakers else selected
        subprocess.run(["python3", "plug/stackchan/entry.py", "--text-file", reply,
                        "--speaker", str(sp), "--out", out, "--history-id", hid],
                       cwd=ROOT, check=True)
        LAST_HISTORY_P.write_text(hid + "\n")
        print("generated speakers:", [sp], "stackchan plug")
        return
    env = dict(os.environ, MINI_PANEL_CHAT=CHAT)
    for sp in speakers:
        state["speakerId"] = sp
        STATE_P.write_text(json.dumps(state, ensure_ascii=False, indent=1))
        script = script_for(sp)
        if not script:
            raise SystemExit(f"未対応の話者IDです: {sp}")
        for f in (reply, summary):
            run(script, f, env)
    state["speakerId"] = state.get("fixedSpeaker") if state.get("fixedSpeaker") is not None else selected
    STATE_P.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    subprocess.run(["python3", "make_mini_widget.py", "--text-file", reply,
                    "--summary-file", summary, "--out", out, "--history-id", hid],
                   cwd=ROOT, env=env, check=True)
    LAST_HISTORY_P.write_text(hid + "\n")
    print("generated speakers:", speakers)

if __name__ == "__main__":
    main()
