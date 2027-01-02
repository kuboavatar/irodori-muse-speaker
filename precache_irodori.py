#!/usr/bin/env python3
"""サチコ／ホムペを文ごと先行キャッシュ（サーバーなし、irodori-cpu直接）。

    python3 precache_irodori.py --text-file reply.txt
speakerId 0=サチコ / 10=ホムペくん、14ステップ、cache/ に保存。
"""
import argparse
import glob
import json
import os
import pathlib
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from precache import cache_path, load_state, split_speech_chunks

ROOT = pathlib.Path(__file__).resolve().parent
BIN = str(ROOT / "bin/irodori-cpu")


def find_model():
    # 置き場は models/ が正。speech.cpp のキャッシュに既にある場合はそちらも使う。
    local = ROOT / "models/Irodori-TTS-1.3B-v5-Q8_0.gguf"
    if local.exists():
        return str(local)
    hits = glob.glob(str(pathlib.Path.home() /
        ".cache/speech.cpp/models/sakasegawa--Irodori-TTS-v5-Small-GGUF/*/Irodori-TTS-1.3B-v5-Q8_0.gguf"))
    if hits:
        return hits[0]
    raise SystemExit("モデルがありません。SETUP.md の手順で "
                     "models/Irodori-TTS-1.3B-v5-Q8_0.gguf へ置いてください。")


MODEL = find_model()
VOICES = {0: "sachiko_v5_20261215.voice.gguf", 10: "homupe_v5_20261215.voice.gguf"}
VOICE_DIR = pathlib.Path(__file__).resolve().parent / "voices"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--text-file", type=pathlib.Path, required=True)
    args = ap.parse_args()
    text = args.text_file.read_text(encoding="utf-8").strip()
    chunks = split_speech_chunks(text)
    # 生成するのは選択中の話者だけ。全話者分は作らない。
    # 話者を変えたら、その時点で新しい話者分を生成する。
    state = load_state()
    selected = state.get("speakerId")
    if selected not in VOICES:
        print(f"selected speaker {selected} is not irodori, skip")
        return
    # 同じ文の重複生成と同時書き込み衝突を避けるため、ユニークな文だけ生成する。
    unique = list(dict.fromkeys(chunks))
    (pathlib.Path(__file__).resolve().parent / "cache").mkdir(exist_ok=True)
    def gen_one(chunk):
        path = cache_path(selected, 1.0, chunk)
        if path.exists():
            print(f"cache hit speaker{selected}")
            return
        t0 = time.time()
        # ステップキャッシュ（カスタム版のみ効く。公式版では環境変数は無視される）。
        # 14ステップ中6・8・10・12を飛ばして約2割速い。音は別テイクになる。
        env = {**os.environ, "IRODORI_STEP_CACHE": "more"}
        tmp = path.with_name(f"{path.stem}.{os.getpid()}.{threading.get_ident()}.tmp.wav")
        try:
            subprocess.run([BIN, "say", MODEL, "--text", chunk,
                            "--voice", str(VOICE_DIR / VOICES[selected]),
                            "--steps", "14", "--seed", "7", "--threads", "1",
                            "--instructions", "自然で優しい丁寧な会話トーン。明瞭な発音で穏やかに話す。",
                            "-o", str(tmp)], check=True, capture_output=True, env=env)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
        print(f"generated speaker{selected} {time.time()-t0:.1f}s")
    # CPU生成のため最大2並列。順番生成に戻さない。
    with ThreadPoolExecutor(max_workers=2) as ex:
        list(ex.map(gen_one, unique))


if __name__ == "__main__":
    main()
