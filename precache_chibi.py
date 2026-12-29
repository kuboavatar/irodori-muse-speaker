#!/usr/bin/env python3
"""chibiも文ごと先行キャッシュ（WASMなし、Python直接合成）。

chibi-tts-serverのvenvで実行する:
    .venv/bin/python precache_chibi.py --text-file reply.txt
speakerId 350000=mio / 350001=yamato（SAPI for Irodoriのchibiオフセット）で
cache/ に保存する。サーバーは起動しない。
"""
import argparse
import hashlib
import io
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
import pathlib
import sys
import time
import wave

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from precache import CACHE, cache_path, load_state, split_speech_chunks  # noqa: E402

CHIBI_DIR = pathlib.Path(__file__).resolve().parent
VOICES = {350000: "mio", 350001: "yamato"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--text-file", type=pathlib.Path, required=True)
    args = ap.parse_args()

    import numpy as np
    import chibi_tts
    from chibi_tts.text import reader as chibi_reader

    CACHE.mkdir(exist_ok=True)
    text = args.text_file.read_text(encoding="utf-8").strip()
    chunks = split_speech_chunks(text)
    # 生成するのは選択中の話者だけ。全話者分は作らない。
    state = load_state()
    selected = state.get("speakerId")
    if selected not in VOICES:
        print(f"selected speaker {selected} is not chibi, skip")
        return
    todo = [(selected, i, c) for i, c in enumerate(dict.fromkeys(chunks))
            if not cache_path(selected, 1.0, c).exists()]
    if not todo:
        print("all cached")
        return
    t0 = time.time()
    model = chibi_tts.load(str(CHIBI_DIR / "models/chibi-tts"))
    yomi = chibi_reader(str(CHIBI_DIR / "models/chibi-yomi"),
                        str(CHIBI_DIR / "models/chibi-yomi/words.tsv"))
    print(f"model load {time.time()-t0:.1f}s")
    def gen_one(item):
        sp, i, c = item
        t0 = time.time()
        wav_tensor, _ = chibi_tts.speak(model, yomi, c, VOICES[sp])
        arr = np.asarray(wav_tensor.numpy() if hasattr(wav_tensor, "numpy") else wav_tensor,
                         dtype=np.float32).reshape(-1)
        pcm = (np.clip(arr, -1, 1) * 32767.0).astype("<i2").tobytes()
        out = io.BytesIO()
        with wave.open(out, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(24000)
            wf.writeframes(pcm)
        path = cache_path(sp, 1.0, c)
        tmp = path.with_name(f"{path.stem}.{os.getpid()}.{threading.get_ident()}.tmp.wav")
        try:
            tmp.write_bytes(out.getvalue())
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
        print(f"generated chunk{i} {VOICES[sp]} {time.time()-t0:.2f}s")
    # モデルを共有して最大4並列。順番生成に戻さない。
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(gen_one, todo))


if __name__ == "__main__":
    main()
