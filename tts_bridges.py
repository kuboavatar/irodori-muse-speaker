#!/usr/bin/env python3
"""OpenJTalk / Piper / piper-plus / Kokoro / Style-Bert-VITS2 の受け口（VOICEVOX互換API）。

本体・モデルは同梱しない。使う人が用意し環境変数で場所を指定する。
  python3 tts_bridges.py openjtalk --port 50030   # OPENJTALK_BIN, OPENJTALK_DIC, OPENJTALK_VOICES(JSON: name,htsvoice)
  python3 tts_bridges.py piper --port 50033       # PIPER_BIN, PIPER_VOICES(JSON: name,model[,speaker=モデル内話者番号])
  python3 tts_bridges.py piper_plus --port 50036  # PIPER_PLUS_BIN, PIPER_PLUS_VOICES(JSON: name,model[,speaker])
  python3 tts_bridges.py kokoro --port 50034      # kokoro/misaki[ja] 導入済み環境で。KOKORO_VOICES(JSON: name,voice)
  python3 tts_bridges.py sbv2 --port 50035        # SBV2_URL(既定 http://127.0.0.1:5000)
  python3 tts_bridges.py aivis_cloud --port 50037 # AIVIS_API_KEY必須。AIVIS_CLOUD_VOICES(JSON: model_uuid[,name,speaker_uuid,style_id]。name省略時はモデル名を自動取得)
--stub は配線確認用テスト音。
"""
import argparse, io, json, math, os, struct, subprocess, tempfile, threading, time, urllib.error, urllib.request, wave
_CLOUD_LOCK=threading.Lock()
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs, quote

KIND = "openjtalk"; STUB = False
def voices():
    key = {"openjtalk":"OPENJTALK_VOICES","piper":"PIPER_VOICES","piper_plus":"PIPER_PLUS_VOICES","kokoro":"KOKORO_VOICES","aivis_cloud":"AIVIS_CLOUD_VOICES"}.get(KIND)
    if KIND == "sbv2":
        try:
            with urllib.request.urlopen(os.environ.get("SBV2_URL","http://127.0.0.1:5000")+"/models/info", timeout=3) as r:
                info = json.loads(r.read())
            out=[]
            for mid, m in (info.items() if isinstance(info, dict) else enumerate(info)):
                for sname, sid in (m.get("style2id") or {"ノーマル":0}).items():
                    out.append({"name": m.get("model_name") or str(mid), "model_id": int(mid),
                                "style": sname, "style_id": sid})
            return out or [{"name":"Style-Bert-VITS2","model_id":0,"style":"ノーマル","style_id":0}]
        except Exception:
            return [{"name":"Style-Bert-VITS2","model_id":0,"style":"ノーマル","style_id":0}]
    default = {"openjtalk":'[{"name":"OpenJTalk"}]',"piper":'[{"name":"Piper"}]',"piper_plus":'[{"name":"piper-plus"}]',
               "kokoro":'[{"name":"Kokoro jf_alpha","voice":"jf_alpha"}]',"aivis_cloud":'[{"name":"AivisCloud こはく","model_uuid":"22e8ed77-94fe-4ef2-871f-a86f94e9a579"}]'}[KIND]
    out=json.loads(os.environ.get(key, default))
    if KIND=="aivis_cloud":
        for v in out:
            if not v.get("name") and v.get("model_uuid"):
                v["name"]="AivisCloud "+_aivis_model_name(v["model_uuid"])
    return out

def _aivis_model_name(uuid):
    try:
        req=urllib.request.Request("https://api.aivis-project.com/v1/aivm-models/"+uuid)
        k=os.environ.get("AIVIS_API_KEY","")
        if k: req.add_header("Authorization","Bearer "+k)
        else:
            import sys; sys.path.insert(0,"/opt/muse/skills/custom-connector-setup/bin")
            from dynamic_credentials import add_surrogate_to_request
            add_surrogate_to_request(req,"custom.aivis-cloud",allowed_hosts=["api.aivis-project.com"])
        with urllib.request.urlopen(req,timeout=15) as r:
            return json.loads(r.read()).get("name") or uuid
    except Exception:
        return uuid

def stub_wav():
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000)
        w.writeframes(b"".join(struct.pack("<h",int(3000*math.sin(2*math.pi*440*i/8000))) for i in range(4000)))
    return buf.getvalue()

def synth(text, v):
    if STUB: return stub_wav()
    if KIND == "openjtalk":
        binp=os.environ.get("OPENJTALK_BIN","open_jtalk"); dic=os.environ.get("OPENJTALK_DIC","")
        hts=v.get("htsvoice") or os.environ.get("OPENJTALK_HTSVOICE","")
        if not dic or not hts: raise RuntimeError("OPENJTALK_DIC と声(htsvoice)を指定してください")
        with tempfile.NamedTemporaryFile(suffix=".wav",delete=False) as f: out=f.name
        try:
            subprocess.run([binp,"-x",dic,"-m",hts,"-ow",out],input=text.encode(),check=True)
            with open(out,"rb") as rf: return rf.read()
        finally:
            if os.path.exists(out): os.unlink(out)
    if KIND in ("piper","piper_plus"):
        pre="PIPER_PLUS" if KIND=="piper_plus" else "PIPER"
        binp=os.environ.get(pre+"_BIN","piper-plus" if KIND=="piper_plus" else "piper"); model=v.get("model") or os.environ.get(pre+"_MODEL","")
        if not model: raise RuntimeError(pre+"_MODEL（.onnx）を指定してください")
        with tempfile.NamedTemporaryFile(suffix=".wav",delete=False) as f: out=f.name
        cmd=[binp,"--model",model,"--output_file",out]
        if v.get("speaker") is not None: cmd+=["--speaker",str(v["speaker"])]
        try:
            subprocess.run(cmd,input=text.encode(),check=True)
            with open(out,"rb") as rf: return rf.read()
        finally:
            if os.path.exists(out): os.unlink(out)
    if KIND == "kokoro":
        try:
            from kokoro import KPipeline
            import soundfile as sf
        except ImportError as e:
            raise RuntimeError("kokoro と misaki[ja] が入った環境で起動してください") from e
        global _kokoro_pipe
        if "_kokoro_pipe" not in globals():
            _kokoro_pipe=KPipeline(lang_code="j")
        pipe=_kokoro_pipe
        chunks=[a for _,_,a in pipe(text, voice=v.get("voice","jf_alpha"))]
        if not chunks: raise RuntimeError("Kokoro合成に失敗しました")
        import numpy as np
        buf=io.BytesIO(); sf.write(buf, np.concatenate(chunks), 24000, format="WAV"); return buf.getvalue()
    if KIND == "sbv2":
        base=os.environ.get("SBV2_URL","http://127.0.0.1:5000")
        q=(f"text={quote(text)}&model_id={v.get('model_id',0)}"
           f"&speaker_id=0&style={quote(v.get('style','ノーマル'))}&style_weight=1.0")
        with urllib.request.urlopen(base+"/voice?"+q, timeout=120) as r: return r.read()
    if KIND == "aivis_cloud":
        key=os.environ.get("AIVIS_API_KEY","")
        payload={"model_uuid":v.get("model_uuid") or os.environ.get("AIVIS_MODEL_UUID",""),"text":text,"output_format":"wav"}
        if not payload["model_uuid"]: raise RuntimeError("model_uuid を指定してください")
        for k in ("speaker_uuid","style_id"):
            if v.get(k) is not None: payload[k]=v[k]
        headers={"Content-Type":"application/json"}
        if key: headers["Authorization"]="Bearer "+key
        req=urllib.request.Request("https://api.aivis-project.com/v1/tts/synthesize",
            data=json.dumps(payload).encode(),headers=headers)
        if not key:
            # Muse内では安全な保管庫の鍵を代理で付ける（配布先では環境変数が正）
            try:
                import sys; sys.path.insert(0,"/opt/muse/skills/custom-connector-setup/bin")
                from dynamic_credentials import add_surrogate_to_request
                add_surrogate_to_request(req,"custom.aivis-cloud",allowed_hosts=["api.aivis-project.com"])
            except Exception as e:
                raise RuntimeError("AIVIS_API_KEY を環境変数に入れてください（鍵はファイルへ書かない）") from e
        with _CLOUD_LOCK:
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(req,timeout=120) as r: return r.read()
                except urllib.error.HTTPError as e:
                    if e.code not in (400,429,500,502,503) or attempt==2: raise
                    time.sleep(2*(attempt+1))
    raise RuntimeError(KIND)

class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _json(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code);self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        p=urlparse(self.path).path
        if p=="/version": self._json(f"{KIND}-bridge-1")
        elif p=="/speakers":
            self._json([{"name":v["name"],"speaker_uuid":f"{KIND}-{i}",
                         "styles":[{"name":v.get("style","ノーマル"),"id":i}]}
                        for i,v in enumerate(voices())])
        else: self._json({"detail":"not found"},404)
    def do_POST(self):
        u=urlparse(self.path);q=parse_qs(u.query)
        body=self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if u.path=="/audio_query":
            self._json({"accent_phrases":[],"speedScale":1.0,"pitchScale":0.0,"intonationScale":1.0,
                        "volumeScale":1.0,"prePhonemeLength":0.1,"postPhonemeLength":0.1,
                        "outputSamplingRate":24000,"outputStereo":False,"kana":(q.get("text") or [""])[0]})
        elif u.path=="/synthesis":
            try:
                text=json.loads(body or b"{}").get("kana") or ""
                vs=voices(); sp=int((q.get("speaker") or ["0"])[0])
                wav=synth(text, vs[min(sp,len(vs)-1)])
            except Exception as e:
                self._json({"detail":str(e)},400);return
            self.send_response(200);self.send_header("Content-Type","audio/wav")
            self.send_header("Content-Length",str(len(wav)));self.end_headers();self.wfile.write(wav)
        else: self._json({"detail":"not found"},404)

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("kind",choices=["openjtalk","piper","piper_plus","kokoro","sbv2","aivis_cloud"])
    ap.add_argument("--port",type=int,default=50030);ap.add_argument("--stub",action="store_true")
    a=ap.parse_args();KIND=a.kind;STUB=a.stub
    print(f"{KIND} bridge on 127.0.0.1:{a.port} stub={STUB}")
    HTTPServer(("127.0.0.1",a.port),H).serve_forever()
