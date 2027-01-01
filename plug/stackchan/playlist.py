#!/usr/bin/env python3
"""文とタイムコードの対応表（プレイリスト）を作る。

音声は文ごとに生成し、1本化せず文ごとに分けたままカードへ入れる。
文ごとに、対応する文・長さ・頭のタイムコード・字幕上の文字位置を
1件として並べた対応表を作り、カードへ埋め込む。再生側はこの表と
文ごとの音声を1対1で再生し、字幕・吹き出しはその文の音声そのものに
合わせる。シークでジャンプしたときは、一番近い編集点（文の頭）から
再生する。

対応表の1件:
  i         文の番号（0始まり。音声チャンクの番号と一致）
  text      その文（読み上げ・吹き出し・字幕の文字）
  start     頭のタイムコード（秒、先頭の文の頭から積み上げた位置）
  end       末尾のタイムコード（秒、次の文の頭と一致）
  dur       その文の長さ（秒、生成元wavの実長）
  charStart 字幕の文字並び（文を空白1つで繋いだもの）での開始位置
  charEnd   同じく終了位置（区切りの空白は含まない）
"""


def build_playlist(sentences, durs):
    """文の並びと各文の長さから対応表を作る。数が合わなければ止める。"""
    if len(sentences) != len(durs):
        raise ValueError(
            f"文と長さの数が合いません（文{len(sentences)} / 長さ{len(durs)}）")
    playlist = []
    start = 0.0
    char = 0
    for i, (text, dur) in enumerate(zip(sentences, durs)):
        dur = round(float(dur), 3)
        entry = {
            "i": i,
            "text": text,
            "start": round(start, 3),
            "end": round(start + dur, 3),
            "dur": dur,
            "charStart": char,
            "charEnd": char + len(text),
        }
        playlist.append(entry)
        start += dur
        char += len(text) + 1  # 文と文の間の区切り（空白1つ）
    return playlist


def total_sec(playlist):
    """対応表の総尺（秒）。最後の文の末尾のタイムコード。"""
    return playlist[-1]["end"] if playlist else 0.0


def tag_time(playlist, char_pos):
    """文字位置（タグの付いた場所）をタイムコードへ直す。

    タグの文字位置が入る文を探し、その文の頭のタイムコードに、
    文の中での文字の進み具合ぶんを足す。文の境目ではその文の頭に一致する。
    """
    for entry in playlist:
        if char_pos <= entry["charEnd"]:
            span = max(1, entry["charEnd"] - entry["charStart"])
            frac = max(0.0, min(1.0, (char_pos - entry["charStart"]) / span))
            return round(entry["start"] + entry["dur"] * frac, 3)
    return total_sec(playlist)
