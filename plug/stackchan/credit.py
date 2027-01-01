#!/usr/bin/env python3
"""話者番号からクレジット行を自動組み立てする。

規則は credits.json（調査正本 credit-research-vv.md、2027-01-01）。
判定順:
1. 文書生成スキルの確定分（confirmed）があればそれを優先する。
2. 内蔵話者（サチコ／ホムペくん／mio／yamato／Museの声）は credits.json の speakers。
3. VOICEVOX互換棚は、話者の棚と名前を通常版の既存データで特定する:
   - <通常版ルート>/vv_shelves.py の styles()（engines.json が正本、
     取得分は vv-speakers.json に保存される通常版の形）
   - styles() に無い場合は engines.json の棚 base（10000刻み）で棚だけ特定する
     （話者名は分からない）。
4. 棚規則（credits.json の shelves）で組み立てる:
   - 話者・モデルの上書き（speaker_credit_overrides / model_credit_overrides）が
     あれば、その全文を出す。
   - required=true の棚は format で出す（Nemo は話者名を出さない固定形式）。
   - required=false の棚は好意の表示として format で出す。
   - required=null の棚（話者・モデルごとに違う／未確認。Aivis系・SHAREVOX・
     ITVOICE・Piper・Style-Bert-VITS2・piper-plus）は、確認済み上書きが
     あるときだけ出し、無いときは推測で作らず出さない。
     未確認話者の確認は毎回聞く形にせず、READMEのガイドと参照で対応する。
   - 話者名が要る format で名前が特定できない場合も出さない。
   - 棚自体が特定できない話者は出さない（推測で作らない）。

通常版ルートは環境変数 MINI_PLAYER_ROOT、無ければ
plug/stackchan/ から2つ上（同梱時の通常版ルート）。
"""
import json, os, sys
from pathlib import Path

FACE_CREDIT = "顔: stack-chan/stack-chan (Apache-2.0)"
SPEAKER_CREDIT = "irodori-muse-speaker (MIT)"


def _credits():
    try:
        return json.loads((Path(__file__).resolve().parent / "credits.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def normal_root():
    env = os.environ.get("MINI_PLAYER_ROOT")
    if env:
        return Path(env).expanduser()
    return Path(__file__).resolve().parents[2]


def _style_of(speaker_id):
    """vv_shelves.styles() から話者の棚（engine_name）と名前を引く。"""
    root = str(normal_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    try:
        import vv_shelves
        for st in vv_shelves.styles():
            if st.get("id") == speaker_id and st.get("speaker_name"):
                return st.get("engine_name"), st.get("speaker_name")
    except Exception:
        pass
    return None, None


def _shelf_by_id(speaker_id):
    """engines.json の棚 base（10000刻み）で棚名だけ特定する。"""
    try:
        data = json.loads((normal_root() / "engines.json").read_text(encoding="utf-8"))
        for shelf in data.get("shelves", []) + data.get("mapping_shelves", []):
            base = shelf.get("base")
            if isinstance(base, int) and base <= speaker_id < base + 10000:
                return shelf.get("label")
    except Exception:
        pass
    return None


def credit_for(engine, speaker):
    """棚名と話者名からクレジットを判定する。

    戻り値: (credit, needs_check, reason)
      credit      … 出すクレジット文字列。無ければ None
      needs_check … 確認が要る（未確認のため推測で出さない）なら True
      reason      … 根拠（credits.json の basis）
    """
    rule = _credits().get("shelves", {}).get(engine)
    if rule is None:
        return None, False, "棚の規則が無い。出さない"
    basis = rule.get("basis", "")
    overrides = {}
    overrides.update(rule.get("speaker_credit_overrides") or {})
    overrides.update(rule.get("model_credit_overrides") or {})
    if speaker and speaker in overrides:
        return overrides[speaker], False, basis
    if rule.get("required") is None:
        return None, True, basis
    fmt = rule.get("format")
    if not fmt:
        return None, rule.get("required") is True, basis
    if "{speaker}" in fmt and not speaker:
        return None, True, basis
    return fmt.format(engine=engine, speaker=speaker or ""), False, basis


def credit_status(speaker_id):
    """話者番号のクレジット判定を辞書で返す（文書生成スキルの判断材料用）。"""
    entry = _credits().get("speakers", {}).get(str(speaker_id))
    if entry is not None:
        return {"speaker_id": speaker_id, "engine": None, "speaker": None,
                "credit": entry.get("credit"), "needs_check": False,
                "reason": entry.get("basis", "")}
    engine, speaker = _style_of(speaker_id)
    if engine is None:
        engine = _shelf_by_id(speaker_id)
    if engine is None:
        return {"speaker_id": speaker_id, "engine": None, "speaker": None,
                "credit": None, "needs_check": False,
                "reason": "棚が特定できない。出さない（推測で作らない）"}
    credit, needs_check, reason = credit_for(engine, speaker)
    return {"speaker_id": speaker_id, "engine": engine, "speaker": speaker,
            "credit": credit, "needs_check": needs_check, "reason": reason}


def speaker_credit(speaker_id):
    """話者番号 -> 'VOICEVOX:ずんだもん' 等。分からなければ None。"""
    return credit_status(speaker_id)["credit"]


def credit_line(speaker_id, confirmed=None):
    """クレジット行を組み立てる。confirmed（文書生成スキル確定分）があれば優先。

    未確認で推測できない話者は出さない（確認手順はREADMEのガイド参照）。
    """
    parts = list(_credits().get("base") or [SPEAKER_CREDIT, FACE_CREDIT])
    if confirmed:
        parts.append(confirmed)
        return " / ".join(parts)
    st = credit_status(speaker_id)
    if st["credit"]:
        parts.append(st["credit"])
    return " / ".join(parts)


if __name__ == "__main__":
    for sid in sys.argv[1:]:
        st = credit_status(int(sid))
        print(sid, credit_line(int(sid)),
              "| engine:", st["engine"], "speaker:", st["speaker"],
              "needs_check:", st["needs_check"])
