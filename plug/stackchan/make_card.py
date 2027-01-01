#!/usr/bin/env python3
"""スタックチャンプラグのカード生成（通常版同梱構成）。

顔描画は face.js（抽出数値どおり、ベクター描画）。
表情タグ [happy] 等は字幕・読み上げには出さず表情だけに効かせる。
タグ名は本家の感情名（neutral/happy/angry/sad/sleepy/doubtful）。

依存は通常版のものだけ:
- 音声生成: <通常版ルート>/make_ultra.py（同梱Ultraの軽い生成。
  precache一式・文キャッシュ・棚の自動起動は通常版側が担う）
- 文分割とキャッシュ位置: <通常版ルート>/precache.py
- クレジット: credit.py 経由で <通常版ルート>/engines.json と vv-speakers.json
通常版ルートは環境変数 MINI_PLAYER_ROOT、無ければ
plug/stackchan/ から2つ上（同梱時の通常版ルート）。

波形の山（約40msごと）と文の長さは通常版に同等物が無い
（同梱Ultraの peaks は表示用の136区間だけ）ため、部品内に最小限で持つ。
"""
import argparse, base64, html as html_lib, json, os, re, subprocess, sys, wave
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NORMAL = Path(os.environ["MINI_PLAYER_ROOT"]).expanduser() if os.environ.get("MINI_PLAYER_ROOT") else ROOT.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(NORMAL))
from credit import credit_line  # noqa: E402
from precache import cache_path, split_speech_chunks  # noqa: E402

TAG_RE = re.compile(r"\[(neutral|happy|angry|sad|sleepy|doubtful)\]")


def json_for_script(obj):
    # </script> を含む文でもカードが壊れない形にする
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")
BUCKET_MS = 40


def join_chunks(chunks):
    """文ごとの音声チャンクを生成時に1本のdata URIへ連結する。

    文の境目で止まらない形（単一audio要素で通して再生）を保ちつつ、
    カード側の音声の住所をUltraと同じdata URIにする。カード側で
    Blobの住所（URL.createObjectURL）を作る形は、iPhoneで自動再生が
    鳴らないことがあったため使わない。MP3はフレーム連結で1本の
    ストリームになる（保存の連結と同じ）。
    """
    if not chunks:
        return chunks
    mime = None
    parts = []
    for c in chunks:
        m = re.match(r"data:([^,]+);base64,(.*)$", c, re.S)
        if not m:
            raise SystemExit("音声チャンクの形式が想定と違います")
        if mime is None:
            mime = m.group(1)
        elif m.group(1) != mime:
            raise SystemExit("音声チャンクの形式が混ざっています")
        parts.append(base64.b64decode(m.group(2)))
    joined = base64.b64encode(b"".join(parts)).decode()
    return [f"data:{mime};base64,{joined}"]


def fine_peaks_and_durs(wav_paths):
    """全wavを通して約40msごとの山の高さと、各チャンクの長さ（秒）を返す。"""
    peaks, durs = [], []
    for p in wav_paths:
        with wave.open(str(p)) as w:
            rate, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
            durs.append(w.getnframes() / rate)
            if sw != 2:
                continue
            bucket = max(1, int(rate * ch * BUCKET_MS / 1000))
            pos = cur = 0
            while True:
                data = w.readframes(8192)
                if not data:
                    break
                arr = array("h")
                arr.frombytes(data[: len(data) // 2 * 2])
                if sys.byteorder == "big":
                    arr.byteswap()
                for v in arr:
                    if abs(v) > cur:
                        cur = abs(v)
                    pos += 1
                    if pos >= bucket:
                        peaks.append(round(min(1.0, (cur / 32768) * 1.6), 3))
                        cur, pos = 0, 0
            if pos:
                peaks.append(round(min(1.0, (cur / 32768) * 1.6), 3))
    return peaks, [round(d, 3) for d in durs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-file", type=Path, required=True)
    ap.add_argument("--speaker", default="0", help="話者番号（既定はサチコ）、または ws:<声の名前>（端末のWebSpeech）")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--history-id", required=True)
    ap.add_argument("--credit", default=None, help="文書生成スキル確定分のクレジット。無ければ話者番号から自動組み立て")
    ap.add_argument("--format", default="mp3", choices=["mp3", "opus"], help="音声形式。opusは24kbpsで長文向き（iPhone再生は未確認）")
    ap.add_argument("--face", default="simple", choices=["simple", "dog", "deal-with-it"], help="顔の初期表示。カード内でも切り替えられる")
    a = ap.parse_args()

    raw = a.text_file.read_text(encoding="utf-8").strip()
    clean = TAG_RE.sub("", raw)
    # 1MB上限の事前見積もり: 音声はMP3 32kbps／opus 24kbpsのbase64埋め込み。
    # 読み上げ速度を速め（7文字/秒）に見積もっても上限を超える長文は、
    # 生成前に止める（生成後の実測チェックも残す）。
    ws_voice = a.speaker[3:] if str(a.speaker).startswith("ws:") else ""
    speaker_id = None if ws_voice else int(a.speaker)
    bps = 3000 if a.format == "opus" else 4000
    est_bytes = 30000 if ws_voice else len(clean) / 7 * bps * 4 / 3 + 30000
    if est_bytes > 1_000_000:
        raise SystemExit(
            f"文が長すぎます（{len(clean)}文字、カード上限1MBの見積もり超過）。"
            "文を短くしてください。")
    chunks = []
    chunks_json = "[]"
    if not ws_voice:
        clean_file = a.out.with_suffix(".clean.txt")
        clean_file.parent.mkdir(parents=True, exist_ok=True)
        clean_file.write_text(clean, encoding="utf-8")
        tmp = a.out.with_suffix(".ultra-tmp.html")
        try:
            env = dict(os.environ, MINI_PANEL_CHAT="ultra")
            r = subprocess.run(
                [sys.executable, str(NORMAL / "make_ultra.py"), "--text-file", str(clean_file.resolve()),
                 "--speaker", str(speaker_id), "--out", str(tmp), "--history-id", a.history_id,
                 "--format", a.format],
                capture_output=True, text=True, env=env)
            if r.returncode:
                raise SystemExit((r.stderr or r.stdout).strip())
            ultra_html = tmp.read_text(encoding="utf-8")
        finally:
            clean_file.unlink(missing_ok=True)
            tmp.unlink(missing_ok=True)
        m = re.search(r"var CHUNKS=(\[.*?\]), PEAKS=", ultra_html, re.S)
        if not m:
            raise SystemExit("Ultraカードから音声チャンクを取り出せませんでした")
        chunks_json = m.group(1)
        chunks = json.loads(chunks_json)

    tags, text, pos = [], "", 0
    for tm in TAG_RE.finditer(raw):
        text += raw[pos:tm.start()]
        tags.append((len(text), tm.group(1)))
        pos = tm.end()
    text += raw[pos:]
    text = text.strip()
    tag_list = [[round(n / max(1, len(text)), 4), name] for n, name in tags]
    sentences = split_speech_chunks(text)
    if ws_voice:
        # 音声生成なし。長さは文字数から見積もり（実測でカード側が補正）、
        # 口はカード側タイマーで動かす
        durs = [round(max(0.8, len(x) / 5.5), 3) for x in sentences]
        peaks = []
        for d in durs:
            for i in range(max(1, int(d * 1000 / BUCKET_MS))):
                peaks.append(round(0.35 + 0.45 * abs(((i * 37) % 10) / 10 - 0.5) * 2, 3))
    else:
        if len(chunks) != len(sentences):
            raise SystemExit(
                f"文分割と音声チャンクの数が合いません"
                f"（文{len(sentences)} / チャンク{len(chunks)}）。")
        wavs = [cache_path(speaker_id, 1.0, c, conversation="ultra") for c in sentences]
        missing = [str(w) for w in wavs if not w.exists()]
        if missing:
            raise SystemExit(
                "音声キャッシュが見つかりません（conversation=ultra、速度1.0前提）: "
                + ", ".join(missing[:3]))
        peaks, durs = fine_peaks_and_durs(wavs)
        # 文数との照合が済んでから、埋め込む音声を1本へ連結する。
        # opus(Ogg)は文ごとのストリームを単純連結すると時刻が巻き戻り、
        # iPhoneで途中で止まる。wavを繋いで1本のopusへ符号化し直す。
        if a.format == "opus" and len(wavs) > 1:
            inputs = []
            for w in wavs: inputs += ["-i", str(w)]
            filt = "".join(f"[{i}:a]" for i in range(len(wavs))) + f"concat=n={len(wavs)}:v=0:a=1[a]"
            r = subprocess.run(["ffmpeg","-v","error",*inputs,"-filter_complex",filt,"-map","[a]","-codec:a","libopus","-b:a","20k","-f","ogg","-"],capture_output=True)
            if r.returncode: raise SystemExit("opus連結に失敗しました")
            chunks_json = json.dumps(["data:audio/ogg;codecs=opus;base64,"+base64.b64encode(r.stdout).decode()])
        else:
            chunks_json = json.dumps(join_chunks(chunks))

    # 話者一覧は通常版を参照する（スキン型は焼き込まない）。
    # 基本話者は通常版テンプレートのSTYLES、棚話者は vv_shelves.styles()
    # （vv-speakers.json/engines.json由来）から引く。
    speakers = [
        {"id": 0, "speaker_name": "サチコ", "style_name": "ノーマル", "engine_name": "Irodori-TTS v5"},
        {"id": 10, "speaker_name": "ホムペくん", "style_name": "ノーマル", "engine_name": "Irodori-TTS v5"},
        {"id": 350000, "speaker_name": "mio", "style_name": "ノーマル", "engine_name": "chibi-tts"},
        {"id": 350001, "speaker_name": "yamato", "style_name": "ノーマル", "engine_name": "chibi-tts"},
        {"id": 900001, "speaker_name": "Museの声", "style_name": "自分の声", "engine_name": "Muse"},
    ]
    try:
        import vv_shelves
        speakers += vv_shelves.styles()
    except Exception:
        pass
    # ロック状態は話者選択と同じ経路で引き継ぐ:
    # MINI_PANEL_WIDGET_STATE（直前カード状態、履歴ID照合つき）→
    # state-<chat>.json（sync_state.pyの同期先）の順。
    # 直前カードでロックした fixedSpeaker を新しいカードへ渡す。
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
            for k in ("speakerId", "fixedSpeaker", "emoticonOn", "faceName"):
                if k in incoming: state[k] = incoming[k]
    fixed = state.get("fixedSpeaker")
    face_name = state.get("faceName") if state.get("faceName") in ("simple","dog","deal-with-it") else a.face
    emoticon_on = state.get("emoticonOn") is not False
    cur_speaker = a.speaker if ws_voice else speaker_id
    if fixed is not None and str(fixed) != str(cur_speaker):
        fixed = None
    face_js = (ROOT / "face.js").read_text(encoding="utf-8")
    html = ((ROOT / "card_template.html").read_text(encoding="utf-8")
            .replace("__FACE_JS__", face_js)
            .replace("__CHUNKS__", chunks_json)
            .replace("__PEAKS__", json.dumps(peaks))
            .replace("__DURS__", json.dumps(durs))
            .replace("__TEXT__", json_for_script(text))
            .replace("__BUCKET__", str(BUCKET_MS))
            .replace("__TAGS__", json.dumps(tag_list))
            .replace("__SENTENCES__", json_for_script(sentences))
            .replace("__HID__", json_for_script(a.history_id))
            .replace("__FACE__", json_for_script(face_name))
            .replace("__EMOTICON_ON__", json_for_script(emoticon_on))
            .replace("__WS_VOICE__", json_for_script(ws_voice))
            .replace("__SPEAKERS__", json_for_script(speakers))
            .replace("__CUR_SPEAKER__", json_for_script(cur_speaker))
            .replace("__FIXED_SPEAKER__", json_for_script(fixed))
            .replace("__CREDIT__", html_lib.escape(a.credit or ("irodori-muse-speaker (MIT) / 顔: stack-chan/stack-chan (Apache-2.0) / WebSpeech: " + ws_voice if ws_voice else credit_line(speaker_id, a.credit)))))
    size = len(html.encode("utf-8"))
    if size > 1_000_000:
        raise SystemExit("カードが上限1MBを超えています。文を短くしてください。")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(html, encoding="utf-8")
    print(a.out, "bytes", size, "peaks", len(peaks), "sentences", len(sentences),
          "total_sec", round(sum(durs), 1))


if __name__ == "__main__":
    main()
