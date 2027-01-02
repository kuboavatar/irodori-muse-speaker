#!/usr/bin/env python3
"""型（assets/card-template.html）に文・音声・状態を差し込んでカードを組む。"""
import argparse, base64, json, re as _re, subprocess, time
from pathlib import Path
from precache import cache_path, chat_slug, load_state, split_speech_chunks

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "assets/card-template.html"

def mp3_data_url(wav, speed, bitrate):
    tag = f"s{speed:g}g-1b{bitrate}i0"
    mp3 = wav.with_name(wav.stem + "." + tag + ".mp3")
    if not mp3.exists():
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-ac", "1"]
        if abs(speed - 1) > 0.001:
            cmd += ["-af", f"atempo={speed:g}"]
        cmd += ["-codec:a", "libmp3lame", "-b:a", f"{bitrate}k", "-write_id3v1", "0", "-id3v2_version", "0", str(mp3)]
        subprocess.run(cmd, check=True)
    return "data:audio/mpeg;base64," + base64.b64encode(mp3.read_bytes()).decode()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-file", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--summary-file", type=Path)
    ap.add_argument("--history-id", default="")
    args = ap.parse_args()
    text = args.text_file.read_text(encoding="utf-8").strip()
    summary = args.summary_file.read_text(encoding="utf-8").strip() if args.summary_file else text
    chunks, summary_chunks = split_speech_chunks(text), split_speech_chunks(summary)
    state = load_state()
    speed = float(state.get("speed") or 1)
    bitrate = 64 if len(text) <= 140 else 32
    fixed = state.get("fixedSpeaker")
    selected = state.get('speakerId')
    speakers = (fixed,) if isinstance(fixed, int) else (() if isinstance(fixed, str) or not isinstance(selected, int) else (selected,))
    cache = {}
    for sp in speakers:
        cache[str(sp)] = {}
        for c in dict.fromkeys(chunks + summary_chunks):
            wav = cache_path(sp, 1.0, c)
            if wav.exists():
                cache[str(sp)][c] = mp3_data_url(wav, speed, bitrate)
            elif isinstance(state.get("speakerId"), int) and sp == state["speakerId"]:
                raise SystemExit(f"キャッシュ不足: speaker{sp} chunk「{c[:30]}…」先に生成して")
    voice_name = str(state.get("museVoiceName") or "").strip()
    template = TEMPLATE.read_text(encoding="utf-8").replace("__WEBSPEECH_VOICES_JS__", (ROOT / "assets/webspeech-voices.js").read_text(encoding="utf-8"))
    import vv_shelves
    _vv = vv_shelves.styles()
    if _vv:
        def _add(m):
            styles = json.loads(m.group(1)) + _vv
            return "var STYLES = " + json.dumps(styles, ensure_ascii=False) + ";"
        template = _re.sub(r"var STYLES = (\[.*?\]);", _add, template, count=1, flags=_re.S)
    if voice_name:
        template = template.replace(
            '"id": 900001, "speaker_name": "Museの声"',
            '"id": 900001, "speaker_name": ' + json.dumps(voice_name, ensure_ascii=False))
        template = template.replace(
            "900001:'Museの声'",
            "900001:" + json.dumps(f"{voice_name}・Museの声", ensure_ascii=False))
    html = (template
        .replace("__CACHE__", json.dumps(cache, ensure_ascii=False))
        .replace("__DATA__", json.dumps({"full": {"text": text, "chunks": chunks},
            "summary": {"text": summary, "chunks": summary_chunks}}, ensure_ascii=False))
        .replace("__STATE__", json.dumps(state, ensure_ascii=False))
        .replace("__CREATED__", str(int(time.time() * 1000)))
        .replace("__HISTORY_ID__", json.dumps(args.history_id)))
    args.out.write_text(html, encoding="utf-8")
    hist = ROOT / "data" / (chat_slug() or "shared"); hist.mkdir(parents=True, exist_ok=True)
    (hist / f"{args.history_id}.json").write_text(json.dumps(
        {"historyId": args.history_id, "text": text, "summary": summary,
         "chunks": chunks, "summaryChunks": summary_chunks, "state": state,
         "created": int(time.time() * 1000)}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(args.out, len(html), "chunks", len(chunks), "summaryChunks", len(summary_chunks))

if __name__ == "__main__":
    main()
