#!/usr/bin/env python3
"""返事の生成プロセス。Lock中はその話者だけ、WebSpeech Lockは生成なし。"""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHAT = os.environ.get("MINI_PANEL_CHAT", "").strip() or "default"
STATE_P = ROOT / f"state-{CHAT}.json"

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

def run(script, text_file, env):
    subprocess.run(["python3", script, "--text-file", text_file],
                   cwd=ROOT, env=env, check=True, capture_output=True)

def main():
    reply, summary, out, hid = sys.argv[1:5]
    state = json.loads(STATE_P.read_text())
    selected = state.get("speakerId", 0)
    speakers = speakers_of(state)
    env = dict(os.environ, MINI_PANEL_CHAT=CHAT)
    for sp in speakers:
        state["speakerId"] = sp
        STATE_P.write_text(json.dumps(state, ensure_ascii=False, indent=1))
        script = SPEAKER_SCRIPTS.get(sp)
        if not script:
            raise SystemExit(f"未対応の話者IDです: {sp}")
        for f in (reply, summary):
            run(script, f, env)
    state["speakerId"] = state.get("fixedSpeaker") if state.get("fixedSpeaker") is not None else selected
    STATE_P.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    subprocess.run(["python3", "make_mini_widget.py", "--text-file", reply,
                    "--summary-file", summary, "--out", out, "--history-id", hid],
                   cwd=ROOT, env=env, check=True)
    print("generated speakers:", speakers)

if __name__ == "__main__":
    main()
