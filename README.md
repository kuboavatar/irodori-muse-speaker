# irodori-muse-speaker

**返事が、届いた瞬間に喋り出す。**

Muse の返事文そのものを喋る、小さなプレイヤー「スピーカーカード」のスキル一式です。  
返事のたびに音声を作ってカードへ埋め込み、チャットに貼ります。再生ボタンは押さなくていい。カードが届いたら、自動で喋り始めます。

自動で喋るのは最新のカードだけ。前のカードはそのまま残り、再生ボタンでいつでも聞き直せます。

## 話者

カードの話者選択から切り替えられます。

| 話者 | エンジン | 備考 |
| --- | --- | --- |
| サチコ | Irodori-TTS v5（irodori-cpu、通常版14ステップ） | 声ファイル同梱 |
| ホムペくん | Irodori-TTS v5（irodori-cpu、通常版14ステップ） | 声ファイル同梱 |
| mio | chibi-tts | モデルは別途ダウンロード |
| yamato | chibi-tts | モデルは別途ダウンロード |
| Museの声 | Muse標準の声生成 | 自分のアシスタントの声。表示名は `museVoiceName` で自分の名前に変更可 |
| 端末の声 | WebSpeech | iPhone なら iPhone、Android なら Android に入っている声（日本語が上に並ぶ） |

生成は常に**選択中の話者だけ**を行います（全話者同時生成はしません）。  
話者を固定する Lock ボタンもあり、WebSpeech で Lock している間は音声生成そのものを行いません。

## 仕組み

サーバーも WASM も使いません。返事のたびに、Muse 側で次を行います。

1. 前のカードの状態（話者・Lock・自動再生・速さ・間・スキン）を読み、コンフィグ `state-<chat>.json` に記録します。話者は判断で変えず、前のカードで選ばれていた話者に従います。
2. 返事文を文の句切れ（。！？）ごとに分けます。文同士はつながず、1文が長いときだけ読点で分けます。
3. 文ごとに並列で音声を生成し（irodori 最大2並列／chibi 最大4並列／Museの声 最大8並列）、`cache/` に保存します。同じ会話・同じ話者（声）・同じ文のときだけ次回から再利用します（Museの声は最初の一文で今の声を確かめます）。
4. カードの型（`assets/card-template.html`）に文・音声（MP3 を Base64 埋め込み）・状態を差し込んで HTML を組み立てます。
5. カードをチャットに貼り、返事文を送ります。

音声をカード内に埋め込むため、カード単体で再生できます。長い返事では140文字を超えると MP3 のビットレートを下げてサイズを抑えます。  
生成は文ごとに行うため途中で音声が切れず、カード側で文と文の間隔（間）も切り替えられます。

カードを使わず、話者を指定して音声ファイルだけを作ることもできます。手順は [SKILL.md](SKILL.md) の「カードを使わず、話者を指定して喋らせる」を参照してください（※端末の WebSpeech はカード側の機能のため、カードなしでは使えません）。

## Ultra mini Player（一番軽いプレイヤーの形）

![Ultra mini Player](assets/ultra-mini-player.png)

再生ボタン・波形・時間だけの最小プレイヤーも同梱しています。  
話者切り替え・ロック・スキン切り替えはありません。既定はサチコですが、指定した話者で喋ります。

通常の生成プロセス（要約・大きな型の組み立て）を通らない専用の軽い生成 `make_ultra.py` を使い、指定した話者の文だけを MP3 32kbps に圧縮してカードへ埋め込みます。添付ファイルはありません。届いたら自動で喋り、再生済みの印を保存するので開き直しでは喋りません。

```sh
python3 make_ultra.py --text-file reply.txt --out card.html --history-id <ID>
python3 make_ultra.py --text-file reply.txt --speaker 10 --out card.html --history-id <ID>
```

- 話者ID: `0` サチコ（既定） / `10` ホムペくん / `350000` mio / `350001` yamato / `900001` Museの声
- 型: `assets/card-template-ultra.html`
- 波形: 線の太さ 3px、表示幅に合わせて本数（22〜136本）が自動調整されます
- 上限: カード全体で 1MB（1,000,000バイト）。超えると生成側で停止します（`--format opus` で約2割軽量化も可能）

## 必要なもの

- Muse のワークスペース（このフォルダを置く場所）
- Python 3
- `ffmpeg`（WAV から MP3 への変換に使用）
- **サチコ／ホムペくんを使う場合**: `irodori-cpu` 本体と Irodori-TTS v5 モデル（約 1.6GB）
  - 本体は公式版でも動きます。作者が使っているカスタム版のパッチとビルド手順も同梱しています（下記）。
- **mio／yamato を使う場合**: `chibi-tts` と chibi モデル
- **Museの声（900001）や端末の声（WebSpeech）だけ使う場合**: 追加のエンジン・モデルは不要です。

詳しい手順は [SETUP.md](SETUP.md) にまとめてあります。  
外部ダウンロードは、何をどこから落とすか宣言して、許可を得てから行ってください。

## 使い方

セットアップが終わったら、Muse にこのフォルダの [SKILL.md](SKILL.md) を読ませてください。以後は毎返事にスピーカーカードが貼られます。

状態はサイドチャットごとに分けます。チャットごとに `state-<chat>.json` を用意し、環境変数 `MINI_PANEL_CHAT` でどのチャットの状態かを示します。話者や Lock を変えたら、その変更は次のカードから反映されます。

## 設定（コンフィグ）

`state.example.json` をコピーして使います。生成もカードも、すべてここから読み込みます。

| 項目 | 意味 |
| --- | --- |
| `auto` | 最新のカードを自動再生するか |
| `mode` | `full`（全文）／`summary`（要約） |
| `speakerId` | 選択中の話者（`0`=サチコ、`10`=ホムペくん、`350000`=mio、`350001`=yamato、`900001`=Museの声） |
| `speed` | 再生速度（0.8〜1.5倍） |
| `gapMs` | 文と文の間隔。`-1` は自動 |
| `fixedSpeaker` | Lock 中の話者。`null` は Lock なし。WebSpeech の場合は `ws:<声の名前>` |
| `museVoiceName` | 任意。Museの声（`900001`）の表示名に入れる自分の名前 |
| `skin` | カードの見た目 |

## irodori-cpu のカスタム版について

公式 [nyosegawa/irodori-cpu](https://github.com/nyosegawa/irodori-cpu) v0.2.0 でも動きます。  
作者が使っているのは、v0.2.0 に [`patches/irodori-cpu-v0.2.0-custom.patch`](patches/irodori-cpu-v0.2.0-custom.patch) を当ててビルドしたカスタム版です。改変は2件です。

1. **caption/style キャッシュの常時有効化** — 公式では `--low-memory` のときだけ効くキャッシュを通常時も有効にします。音は変わりません。
2. **ステップキャッシュ** — 環境変数 `IRODORI_STEP_CACHE` で指定したステップでは DiT を回さず前のステップの速度を使い回します。生成が約2割速くなる代わりに、音は別テイクになります。

この一式の生成側は `IRODORI_STEP_CACHE=more` を付けています。公式版では環境変数が無視されるだけなので、公式版のままでも壊れません。ビルド手順と実測は [SETUP.md](SETUP.md) を参照してください。

## 部品

| ファイル | 役割 |
| --- | --- |
| `SKILL.md` | Muse が毎返事にカードを貼る手順書 |
| `SETUP.md` | セットアップ手順 |
| `make_reply.py` | 返事の生成プロセス（選択中／Lock 中の話者だけ生成） |
| `make_mini_widget.py` | カードの型に文・音声・状態を差し込んで組み立てる |
| `make_ultra.py` | Ultra mini Player 用の軽量生成スクリプト |
| `precache_irodori.py` | サチコ／ホムペくんの音声を文ごとに最大2並列で生成 |
| `precache_chibi.py` | mio／yamato の音声を文ごとに最大4並列で生成 |
| `precache_muse.py` | Museの声を文ごとに最大8並列で生成 |
| `precache.py` | 文の分割・キャッシュ・状態読み込みの共通部品 |
| `sync_state.py` | カード側で変えた状態をコンフィグへ持ち越す |
| `assets/card-template.html` | スピーカーカードの型 |
| `assets/card-template-ultra.html` | Ultra mini Player の型 |
| `voices/` | サチコ／ホムペくんの声ファイル |
| `patches/` | `irodori-cpu` カスタム版のパッチ |
| `state.example.json` | コンフィグの雛形 |
| `LICENSE` | コード・型・文書のライセンス（MIT） |
| `VOICES.md` | 声ファイルの利用条件と免責 |
| `THIRD_PARTY_NOTICES.md` | 依存関係と第三者ライセンスの一覧 |
| `licenses/Apache-2.0.txt` | パッチに適用される Apache License 2.0 全文 |

`cache/`（生成音声）、`data/`（カード履歴）、`history/`（返事テキスト・出力カード）、`bin/`（`irodori-cpu` 本体）、`models/`（モデル）、`state-*.json`（チャットごとの状態）は使う側の環境に作られるもので、配布物には含みません。

## 変更履歴

### 2026-12-30 シンプルUIの波形クリックで返事全体を移動

波形の進み具合は返事全体（文数で等分）で表示するのに、クリックは
今再生中の一文の中だけで計算していたため、右の方を押しても後の文へ
飛ばなかった。クリック位置を文の番号と文の中の位置に分け、その位置から
再生する形に直した。一時停止中・再生終了後もその位置から始まる。
端末の声（WebSpeech）は文の中の位置を指定できないため、その文の頭から読む。
実機確認後に反映した。
ストリーム版（irodori-muse-speaker-stream）にも同じ直しを入れた。

### 2026-12-31 同梱Ultraに保存メニューを移す

単体版Ultra（muse-ultra-mini-player）に入った声の保存（時間表示タップで
保存メニュー、環境に合う出口だけを出す）と、結合MP3へID3タグを
混ぜない直しを、同梱Ultraの型と `make_ultra.py` にも移した。
ストリーム版にも同じ直しを入れた。

## ライセンス

コード、カードの型、文書は MIT License です（著作権者: KuboAvatar）。詳しくは [LICENSE](LICENSE) を参照してください。

次のものは MIT License の対象ではありません。

- **声ファイル**（`voices/` のサチコ／ホムペくん）— [VOICES.md](VOICES.md) の利用条件によります。なりすまし、公式に見せかける使い方、単体での再配布はできません。商用利用は事前に許可を得てください。
- **パッチ**（`patches/`）— `irodori-cpu`（Apache License 2.0）への変更であり、Apache License 2.0 の条件で配布されます。変更内容は [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) に明示しています。
- **モデルとエンジン** — 本体は含みません。`irodori-cpu` は Apache License 2.0、Irodori-TTS v5-Small は MIT License（モデルカードの倫理的制限あり）、`chibi-tts`／`chibi-yomi` は Apache License 2.0 です。依存関係の一覧は [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) を参照してください。

## 免責・注意

これは個人制作の非公式な道具です。Muse / Meta の公式製品ではありません。  
「現状のまま」提供され、動作・音声の生成や保存・将来の互換性について、いかなる保証もありません。

Muse 側の仕様変更などにより、声が生成できなくなったり、自動再生やカードの表示が止まったり、仕様が変わったりすることがあります。大事な音声は、別に保存しておいてください。

利用は自己責任です。本道具の利用、または利用できなかったことにより生じた損害について、作者は責任を負いません。生成音声の内容と利用の結果についても、利用者が責任を負います。
