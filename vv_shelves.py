"""VOICEVOX互換エンジンの棚。話者一覧・対応表・番号の振り分け。

- 通常棚（500000〜569999）: エンジンの話者IDに棚の基数を足す。
- 対応表棚（570000台 AivisSpeech / 580000台 COEIROINK v2）:
  エンジン側の番号が巨大・UUID形式のため、うちの番号へ順に割り当てて
  vv-mapping.json に保存する。一度割り当てた番号は変えない。
- 一覧はエンジンから取り、取れたら vv-speakers.json に保存。
  エンジンが止まっていれば保存分を出す。
"""
import json, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _load(name, default):
    try:
        return json.loads((ROOT / name).read_text(encoding="utf-8"))
    except Exception:
        return default


def engines():
    return _load("engines.json", {"shelves": [], "mapping_shelves": []})


def _get_json(url, timeout=2):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def styles():
    """カードの話者一覧へ足す分。"""
    cfg = engines()
    saved = _load("vv-speakers.json", {})
    mapping = _load("vv-mapping.json", {})
    out = []
    for shelf in cfg.get("shelves", []):
        if shelf.get("hidden"):  # 話者は出さずラベルだけ残す（生成は可）
            out.append({"id": -shelf["base"], "speaker_name": "（非表示）",
                        "style_name": "", "engine_name": shelf["label"],
                        "disabled": True})
            continue
        try:
            data = _get_json(shelf["url"] + "/speakers")
            saved[shelf["name"]] = data
            (ROOT / "vv-speakers.json").write_text(
                json.dumps(saved, ensure_ascii=False), encoding="utf-8")
        except Exception:
            data = saved.get(shelf["name"])
            if not data:
                continue
        for sp in data:
            for st in sp.get("styles", []):
                out.append({"id": shelf["base"] + st["id"] - shelf["id_offset"],
                            "speaker_name": sp["name"], "style_name": st["name"],
                            "engine_name": shelf["label"]})
    for shelf in cfg.get("mapping_shelves", []):
        if shelf.get("hidden"):
            out.append({"id": -shelf["base"], "speaker_name": "（非表示）",
                        "style_name": "", "engine_name": shelf["label"],
                        "disabled": True})
            continue
        entries = _mapping_entries(shelf, mapping)
        for our_id, info in entries.items():
            out.append({"id": int(our_id), "speaker_name": info["speaker_name"],
                        "style_name": info["style_name"],
                        "engine_name": shelf["label"]})
    if cfg.get("_hide_webspeech"):
        out.append({"id": -1, "speaker_name": "（非表示）", "style_name": "",
                    "engine_name": "Web Speech", "disabled": True})
    (ROOT / "vv-mapping.json").write_text(
        json.dumps(mapping, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def _fetch_mapping_speakers(shelf):
    """[(engine_key, speaker_name, style_name, extra)] を返す。"""
    if shelf["name"] == "coeiroink_v2":
        data = _get_json(shelf["url"] + "/v1/speakers")
        rows = []
        for sp in data:
            for st in sp.get("styles", []):
                key = f"{sp['speakerUuid']}:{st['styleId']}"
                rows.append((key, sp["speakerName"], st["styleName"],
                             {"speakerUuid": sp["speakerUuid"],
                              "styleId": st["styleId"]}))
        return rows
    data = _get_json(shelf["url"] + "/speakers")  # AivisSpeech: VV互換
    rows = []
    for sp in data:
        for st in sp.get("styles", []):
            rows.append((str(st["id"]), sp["name"], st["name"],
                         {"engine_id": st["id"]}))
    return rows


def _mapping_entries(shelf, mapping):
    """棚の対応表 {うちの番号(str): 情報}。繋がれば新規分を割り当てる。"""
    book = mapping.setdefault(shelf["name"], {"next": shelf["base"], "entries": {}})
    try:
        rows = _fetch_mapping_speakers(shelf)
    except Exception:
        return book["entries"]
    known = {info["key"]: our_id for our_id, info in book["entries"].items()}
    for key, speaker_name, style_name, extra in rows:
        if key in known:
            info = book["entries"][known[key]]
            info["speaker_name"], info["style_name"] = speaker_name, style_name
            info.update(extra)
        else:
            our_id = str(book["next"])
            book["next"] += 1
            book["entries"][our_id] = {"key": key, "speaker_name": speaker_name,
                                       "style_name": style_name, **extra}
    return book["entries"]


def resolve(speaker):
    """うちの話者番号 -> (棚, エンジン側の指定) 。無ければ (None, None)。"""
    cfg = engines()
    for shelf in cfg.get("shelves", []):
        if shelf["base"] <= speaker < shelf["base"] + 10000:
            return shelf, {"engine_id": speaker - shelf["base"] + shelf["id_offset"]}
    for shelf in cfg.get("mapping_shelves", []):
        if shelf["base"] <= speaker < shelf["base"] + 10000:
            mapping = _load("vv-mapping.json", {})
            entries = _mapping_entries(shelf, mapping)
            (ROOT / "vv-mapping.json").write_text(
                json.dumps(mapping, ensure_ascii=False, indent=1), encoding="utf-8")
            info = entries.get(str(speaker))
            if info:
                return shelf, info
            return shelf, None
    return None, None
