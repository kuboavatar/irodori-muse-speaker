#!/usr/bin/env python3
"""VOICEVOX互換APIの話者を文ごと先行キャッシュする。

話者の棚は engines.json が正本。棚番号からエンジンと元の話者IDが決まる。
  500000台 VOICEVOX / 520000台 Nemo / 530000台 SHAREVOX /
  540000台 COEIROINK v1 / 560000台 ITVOICE
例: ずんだもん ノーマル ID 3 → 500003。
住所は engines.json の url。環境変数 VOICEVOX_API_URL があるときは
VOICEVOX棚の住所だけ上書きする。
選択中の話者が棚の範囲のときだけ生成し、控えは同じ話者・同じ文で再利用する。
エンジンが無ければ、その旨を出して止まる（他の話者には影響しない）。
AivisSpeech（570000台）と COEIROINK v2（580000台）は対応表（vv-mapping.json）で写す。
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from precache import CACHE, cache_path, load_state, split_speech_chunks  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
import vv_shelves  # noqa: E402


def resolve(speaker):
    shelf, info = vv_shelves.resolve(speaker)
    if shelf is None:
        return None, None, None
    url = shelf["url"].rstrip("/")
    if shelf["name"] == "voicevox" and os.environ.get("VOICEVOX_API_URL"):
        url = os.environ["VOICEVOX_API_URL"].rstrip("/")
    return shelf, url, info


def synthesize_coeiroink(api, text, info):
    body = json.dumps({"speakerUuid": info["speakerUuid"],
                       "styleId": info["styleId"], "text": text,
                       "speedScale": 1}).encode("utf-8")
    req = urllib.request.Request(f"{api}/v1/predict", data=body,
                                 headers={"Content-Type": "application/json"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def synthesize(api, text, speaker_id):
    q = urllib.parse.urlencode({"text": text, "speaker": speaker_id})
    req = urllib.request.Request(f"{api}/audio_query?{q}", data=b"", method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        query = r.read()
    req = urllib.request.Request(
        f"{api}/synthesis?speaker={speaker_id}", data=query,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()



ENGINE_EXTRA_ARGS = {"aivis": ["--disable_sentry"]}

ENGINE_BINARIES = {
    "voicevox": ["run", "voicevox_engine", "VOICEVOX"],
    "nemo": ["run", "voicevox_nemo_engine"],
    "sharevox": ["run", "sharevox_engine", "SHAREVOX"],
    "coeiroink_v1": ["engine", "coeiroink_engine"],
    "coeiroink_v2": ["engine", "coeiroink_engine"],
    "aivis": ["AivisSpeech-Engine", "run", "aivisspeech_engine"],
    "itvoice": ["run", "itvoice_engine"],
}

def find_engine_start(shelf):
    """よくある置き場所からエンジン本体を探し、見つかれば start を返す。"""
    import os
    names = ENGINE_BINARIES.get(shelf["name"])
    if not names:
        return None
    home = pathlib.Path.home()
    roots = [pathlib.Path(__file__).resolve().parent, home / "workspace",
             home, home / ".local" / "share", pathlib.Path("/opt")]
    keywords = {"voicevox": "voicevox", "nemo": "nemo", "sharevox": "sharevox",
                "coeiroink_v1": "coeiroink", "coeiroink_v2": "coeiroink",
                "aivis": "aivis", "itvoice": "itvoice"}
    kw = keywords.get(shelf["name"], shelf["name"])
    skip = {"node_modules", ".git", "history", "cache", "blobs", "__pycache__"}
    seen = set()
    for root in roots:
        if not root.exists() or root in seen:
            continue
        seen.add(root)
        for dirpath, dirnames, filenames in os.walk(root):
            depth = len(pathlib.Path(dirpath).relative_to(root).parts) if dirpath != str(root) else 0
            dirnames[:] = [d for d in dirnames if d not in skip and not d.startswith(".")]
            if depth >= 5:
                dirnames[:] = []
            for fn in filenames:
                if fn in names:
                    path = pathlib.Path(dirpath) / fn
                    if kw in str(path).lower():
                        return {"cwd": str(path.parent), "cmd": [str(path)]}
    return None

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--text-file", type=pathlib.Path, required=True)
    args = ap.parse_args()

    state = load_state()
    selected = state.get("fixedSpeaker")
    if not isinstance(selected, int):
        selected = state.get("speakerId")
    shelf, api, engine_speaker = (resolve(selected)
                                  if isinstance(selected, int)
                                  else (None, None, None))
    if shelf is None:
        print(f"selected speaker {selected} is not vv-compatible shelf, skip")
        return
    if engine_speaker is None:
        raise SystemExit(
            f"{shelf['label']}棚の話者 {selected} は対応表にありません。"
            "エンジンを起動して一覧を取り直してください。")

    CACHE.mkdir(exist_ok=True)
    text = args.text_file.read_text(encoding="utf-8").strip()
    chunks = split_speech_chunks(text)
    todo = [(i, c) for i, c in enumerate(chunks)
            if not cache_path(selected, 1.0, c).exists()]
    if not todo:
        print(f"{shelf['name']} speaker {engine_speaker}: "
              f"all {len(chunks)} chunks cached")
        return
    def version_of():
        if shelf["name"] == "coeiroink_v2":
            with urllib.request.urlopen(f"{api}/v1/speakers", timeout=5) as r:
                r.read()
            return "coeiroink-v2"
        with urllib.request.urlopen(f"{api}/version", timeout=5) as r:
            return r.read().decode().strip()
    try:
        version = version_of()
    except Exception as e:
        start = shelf.get("start") or find_engine_start(shelf)
        if not start:
            raise SystemExit(
                f"{shelf['label']}エンジンに繋がりません（{api}）: {e}\n"
                "よくある置き場所を探しましたが本体が見つかりません。"
                "Museへ: エンジンの置き場所を探すか入れて、engines.json の"
                "この棚に start（cwd と cmd）を書いてから再実行してください。")
        import subprocess
        cwd = pathlib.Path(start["cwd"]).expanduser()
        if not cwd.is_absolute(): cwd = pathlib.Path(__file__).resolve().parent / cwd
        print(f"{shelf['label']}エンジンを起動します（{cwd}）")
        cmd = list(start["cmd"])
        for extra in ENGINE_EXTRA_ARGS.get(shelf["name"], []):
            if extra not in cmd:
                cmd.append(extra)
        subprocess.Popen(cmd, cwd=cwd,
                         env=dict(os.environ, ORT_DISABLE_TELEMETRY="1"),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        version = None
        for _ in range(60):
            time.sleep(1)
            try:
                version = version_of()
                break
            except Exception:
                continue
        if version is None:
            raise SystemExit(f"{shelf['label']}エンジンが起動しませんでした（{api}）")
    print(f"{shelf['name']} api {api} version {version} speaker {engine_speaker}")

    def gen(item):
        i, c = item
        t0 = time.time()
        if shelf["name"] == "coeiroink_v2":
            wav = synthesize_coeiroink(api, c, engine_speaker)
        else:
            wav = synthesize(api, c, engine_speaker["engine_id"])
        cache_path(selected, 1.0, c).write_bytes(wav)
        return i, time.time() - t0

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for i, dt in ex.map(gen, todo):
            print(f"generated chunk{i} {shelf['name']} {dt:.2f}s")


if __name__ == "__main__":
    main()
