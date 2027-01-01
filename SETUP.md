# セットアップ手順

この一式を Muse のワークスペースに置き、下の順で部品を揃えます。  
外部ダウンロードは、何をどこから落とすか宣言して、許可を得てから行います。  
終わったら「6. 動作確認」で1枚作って確かめてください。

全体の流れは次のとおりです。

1. `ffmpeg` と Python 3 を確認する
2. `irodori-cpu` 本体を `bin/` に置く（サチコ／ホムペくんを使う場合）
3. Irodori-TTS v5 モデル（約 1.6GB）を `models/` に置く（サチコ／ホムペくんを使う場合）
4. `chibi-tts` を入れる（mio／yamato を使う場合）
5. コンフィグ（`state-<chat>.json`）を用意する
6. 写しで動作確認する

※ Museの声（`900001`）や端末の声（WebSpeech）だけを使う場合は、手順 2〜4 を飛ばして構いません。  
※ VOICEVOX 互換エンジン・各種受け口（500000〜650000台）を使う場合の設定は [README.md](README.md) の「VOICEVOX互換エンジン・外部受け口の設定」を参照してください。各エンジン・モデルを利用する際は、必ずそれぞれのライセンス条項・利用規約を確認してください。

## 1. ffmpeg と Python 3

- `ffmpeg` は生成した WAV をカード埋め込み用の MP3 へ変換するのに使います。`ffmpeg -version` が通ることを確かめてください。
- Python 3 で生成スクリプトを動かします。追加のライブラリは `chibi-tts` を使う場合を除いて不要です。

## 2. irodori-cpu 本体（サチコ／ホムペくんを使う場合）

サチコ／ホムペくんの声を作るエンジンです。本体を `bin/irodori-cpu` に置きます。

### 公式版を使う場合

[nyosegawa/irodori-cpu](https://github.com/nyosegawa/irodori-cpu) の v0.2.0 リリースから環境に合うバイナリを取得し、`bin/irodori-cpu` に置きます。  
公式版でもこの一式はそのまま動きます。生成側が付ける環境変数 `IRODORI_STEP_CACHE` は公式版では無視されるだけです。

### カスタム版を使う場合（作者の環境）

作者が使っているのは、公式 v0.2.0（commit `76a4b65`）に [`patches/irodori-cpu-v0.2.0-custom.patch`](patches/irodori-cpu-v0.2.0-custom.patch) を当ててビルドした版です。改変は2件です。

1. **caption/style キャッシュの常時有効化**（`src/synthesizer.cpp`）  
   公式 v0.2.0 では `--low-memory` のときだけ効くキャッシュを通常時も有効にします。値は同じで、音は変わりません。
2. **ステップキャッシュ**（`src/sampler.cpp`）  
   環境変数 `IRODORI_STEP_CACHE` で指定したステップでは DiT を回さず、前のステップの速度（velocity）を使い回します。モードは `half`（8ステップ目から偶数ステップを飛ばす）／`more`（6から）／`all`（2から）と、直近2回の速度から外挿する `halfx`／`morex` です。速くなる代わりに音は別テイクになります。環境変数を付けなければ公式と同じ動きです。

この一式の `precache_irodori.py` は生成時に `IRODORI_STEP_CACHE=more`（14ステップ中 6・8・10・12 を飛ばす形）を付けています。  
実測（2026-12-18、threads 2・int8、通常版14ステップ＋alternating＋`more`、同じ文・seed の中央値）では、サチコ 3.893秒 → 3.144秒、ホムペくん 4.541秒 → 3.528秒でした。

ビルドには `git`、`cmake`、C++ コンパイラが必要です。

```sh
git clone https://github.com/nyosegawa/irodori-cpu.git
cd irodori-cpu
git checkout 76a4b65
git apply /path/to/irodori-muse-speaker/patches/irodori-cpu-v0.2.0-custom.patch
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
mkdir -p /path/to/irodori-muse-speaker/bin
cp build/irodori-cpu /path/to/irodori-muse-speaker/bin/
```

置けたら確認します（カスタム版でもバージョン表示は公式と同じです）。

```sh
bin/irodori-cpu --version
# irodori-cpu 0.2.0
```

## 3. Irodori-TTS v5 モデル（サチコ／ホムペくんを使う場合）

モデル本体（約 1.6GB）は配布物に含みません。取得許可を得てから、`models/Irodori-TTS-1.3B-v5-Q8_0.gguf` へ置きます。

`irodori-cpu` の `pull` で取得できます。

```sh
bin/irodori-cpu pull irodori-tts-v5
```

表示されたモデルファイルを `models/Irodori-TTS-1.3B-v5-Q8_0.gguf` へコピーしてください。`speech.cpp` のキャッシュ（`~/.cache/speech.cpp/models/` 以下）に既に同じファイルがある場合は、コピーしなくてもそちらを読みます。

声ファイル（サチコ／ホムペくん）は `voices/` に同梱しているため、追加取得は不要です。

## 4. chibi（mio／yamato を使う場合）

生成するのは選択中の話者だけです。mio／yamato を使う場合だけ `chibi-tts` が要ります。  
Museの声（`900001`）は Muse 標準の声生成を使うため、追加の用意は不要です。

1. Python 環境に `chibi-tts` を入れます。生成スクリプトは `python3` で実行されるため、`python3 -c "import chibi_tts"` が通る環境にしてください。venv を使う場合は、その venv の Python で実行します（`make_ultra.py` では、環境変数 `CHIBI_PYTHON`、このフォルダ直下の `.venv/bin/python`、起動時の Python の順で自動選択します）。
2. chibi モデルを取得し、次の構成で置きます。

```text
models/chibi-tts/    （音声モデル）
models/chibi-yomi/   （読み推定。words.tsv を含む）
```

モデルは配布物に含みません。取得元とサイズを宣言して、許可を得てから落としてください。

## 5. コンフィグ

状態はサイドチャットごとに分けます。チャットごとに雛形をコピーします。

```sh
cp state.example.json state-<chat>.json
```

生成のときは、どのチャットの状態かと直前カードの状態 JSON を環境変数で示します（直前カードが無い初回だけ `MINI_PANEL_WIDGET_STATE='{}'` を渡します）。

```sh
MINI_PANEL_CHAT=<chat> MINI_PANEL_WIDGET_STATE='{}' python3 make_reply.py <返事文> <要約文> <カード出力先> <履歴ID>
```

各設定項目の意味は [README.md](README.md) の「設定（コンフィグ）」を参照してください。最初は雛形のまま（自動再生オン・全文・サチコ）で構いません。話者や Lock はカード側で変えられ、その変更が次のカードへ持ち越されます。

## 6. 動作確認

配布用そのものは触らず、コピー先で確かめます。

1. このフォルダを別の場所へコピーします。
2. コピー先の中で `state.example.json` を `state-<chat>.json` にコピーします。
3. 短い返事文と要約文のファイルを用意し、`make_reply.py` でカードを作ります。
4. できたカードをチャットに貼り、返事文を喋れば成功です。もう1枚作って、自動で喋るのは最新だけか、前のカードは再生ボタンで聞けるかも確かめてください。

## うまくいかないとき

- **「モデルがありません」と出る** — `models/Irodori-TTS-1.3B-v5-Q8_0.gguf` があるか、ファイル名が合っているか確かめてください。
- **生成が遅い** — カスタム版＋ステップキャッシュ（手順 2）を使うと速くなります。また、手早く試したいときは Museの声（`900001`・最大8並列）や Ultra mini Player（`make_ultra.py`）も選べます。
- **前のカードも自動で喋る** — 自動再生は「まだ一度も再生されていない最新のカード」だけの仕様です。古いカードが鳴る場合は、カードの型（`assets/card-template.html`）が古い可能性があります。
- **話者が勝手に変わる** — 話者はコンフィグと前のカードの状態に従います。`state-<chat>.json` の `speakerId` と `fixedSpeaker` を確認し、状態ファイルをチャット間で共有していないか確かめてください。
- **chibi で落ちる** — `python3 -c "import chibi_tts"` と `models/chibi-tts/`、`models/chibi-yomi/words.tsv` を確認してください。mio／yamato を使わない場合は別の話者（サチコ・ホムペくん・Museの声など）を選んでください。
