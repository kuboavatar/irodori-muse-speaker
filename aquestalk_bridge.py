#!/usr/bin/env python3
"""AquesTalk受け口（VOICEVOX互換APIラッパー）。

本体ライブラリとライセンスキーは同梱しない。使う人が自分のライセンスで
入手したライブラリを置き、環境変数で場所を指定して起動する。

  AQUESTALK_LIB=/path/to/libAquesTalk.so \
  AQUESTALK_VOICES='[{"name":"ゆっくり"}]' \
  python3 aquestalk_bridge.py --port 50029

声ごとに別ライブラリ（声種ごとに .so が分かれている版など）を使う場合は、
AQUESTALK_VOICES の各声に "lib" でその声のライブラリを指定する。
"lib" が無い声は AQUESTALK_LIB を使う。

  AQUESTALK_VOICES='[{"name":"声A","lib":"/path/to/voice-a/libAquesTalk.so"},'\
'{"name":"声B","lib":"/path/to/voice-b/libAquesTalk.so"}]'

入力は音声記号列（かな）。漢字文の変換は AqKanji2Koe 等が別途必要で、
この受け口では変換しない（漢字が混ざるとエラー）。
--stub は配線確認用に無音に近いテスト音を返す（本体なし）。
"""
import argparse, ctypes, io, json, math, os, struct, wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

VOICES = json.loads(os.environ.get("AQUESTALK_VOICES", '[{"name":"AquesTalk"}]'))
LIB_PATH = os.environ.get("AQUESTALK_LIB", "")
STUB = False
_libs = {}
def load_lib(path=None):
    path = path or LIB_PATH
    if path and path not in _libs:
        _libs[path] = ctypes.CDLL(path)
    return _libs.get(path)

def synth(text, voice):
    if any("\u4e00" <= c <= "\u9fff" for c in text):
        raise ValueError("漢字が混ざっています。かな（音声記号列）で渡してください")
    if STUB:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
            frames = b"".join(struct.pack("<h", int(3000*math.sin(2*math.pi*440*i/8000))) for i in range(4000))
            w.writeframes(frames)
        return buf.getvalue()
    lib = load_lib(voice.get("lib"))
    if lib is None:
        raise RuntimeError("AQUESTALK_LIB が未設定です（本体ライブラリの場所を指定してください）")
    # AquesTalk1/2 系: unsigned char* AquesTalk_Synthe_Utf8(const char* koe, int speed, int* size)
    # 声種指定のある版は phont を環境変数側で切り替える想定。版により署名が違うため要確認。
    fn = lib.AquesTalk_Synthe_Utf8
    fn.restype = ctypes.POINTER(ctypes.c_ubyte)
    size = ctypes.c_int(0)
    ptr = fn(text.encode("utf-8"), 100, ctypes.byref(size))
    if not ptr or size.value <= 0:
        raise RuntimeError("AquesTalk合成に失敗しました")
    data = bytes(bytearray(ptr[:size.value]))
    try:
        lib.AquesTalk_FreeWave(ptr)
    except AttributeError:
        pass
    return data

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/version":
            self._json("aquestalk-bridge-1")
        elif p == "/speakers":
            self._json([{"name": v["name"], "speaker_uuid": f"aquestalk-{i}",
                         "styles": [{"name": "ノーマル", "id": i}]}
                        for i, v in enumerate(VOICES)])
        else:
            self._json({"detail": "not found"}, 404)
    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        if u.path == "/audio_query":
            text = (q.get("text") or [""])[0]
            self._json({"accent_phrases": [], "speedScale": 1.0, "pitchScale": 0.0,
                        "intonationScale": 1.0, "volumeScale": 1.0,
                        "prePhonemeLength": 0.1, "postPhonemeLength": 0.1,
                        "outputSamplingRate": 8000, "outputStereo": False,
                        "kana": text})
        elif u.path == "/synthesis":
            try:
                query = json.loads(body or b"{}")
                text = query.get("kana") or ""
                speaker = int((q.get("speaker") or ["0"])[0])
                wav = synth(text, VOICES[min(speaker, len(VOICES)-1)])
            except Exception as e:
                self._json({"detail": str(e)}, 400); return
            self.send_response(200); self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(wav))); self.end_headers()
            self.wfile.write(wav)
        else:
            self._json({"detail": "not found"}, 404)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=50029)
    ap.add_argument("--stub", action="store_true")
    a = ap.parse_args(); STUB = a.stub
    print(f"aquestalk bridge on 127.0.0.1:{a.port} stub={STUB}")
    HTTPServer(("127.0.0.1", a.port), H).serve_forever()
