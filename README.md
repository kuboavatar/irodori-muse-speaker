# irodori-muse-speaker

**返事が、届いた瞬間に喋り出す。**

Muse の返事文そのものを喋る、小さなプレイヤー「スピーカーカード」のスキル一式です。  
**Irodori-TTS v5（`irodori-cpu`）** と **`chibi-tts`** を主軸にしつつ、**端末の声（WebSpeech）**・**Muse の声**・**VOICEVOX 互換エンジン／各種 TTS 受け口（AivisCloud 等）**まで 1 枚のカードで自由に切り替えられます。

- **届いたら自動で喋る**: 返事のたびに音声をカードへ埋め込んでチャットに貼ります。自動で喋るのは最新のカードだけ。前のカードはそのまま残り、再生ボタンでいつでも聞き直せます。
- **幅広い音声エンジンに対応**: 同梱の声ファイルで動く Irodori-TTS v5 や `chibi-tts` に加え、追加モデル不要ですぐ使える **WebSpeech（端末の声）**・**Muse の声**、さらに **VOICEVOX / AivisSpeech / COEIROINK v2 / AivisCloud など 13 種の外部エンジン・受け口**にも対応。
- **音声の保存・軽量版同梱**: カードから MP3 で音声を保存でき、最小プレイヤー「Ultra mini Player」も同梱しています。

> [!IMPORTANT]
> **音声エンジン・モデル・声データの利用について**
> このリポジトリには各音声エンジン本体や外部モデルは含まれていません。Irodori / chibi / VOICEVOX 互換 / AivisCloud / AquesTalk / Piper / Kokoro / Style-Bert-VITS2 などの**外部エンジン・音声モデル・キャラクターを導入・利用・公開する際は、必ずそれぞれのライセンス条項および利用規約（商用利用可否・クレジット表記・禁止事項など）をよく確認のうえご利用ください。**  
> 同梱の声ファイル（サチコ／ホムペくん）の利用条件は [VOICES.md](VOICES.md) を参照してください。

## 話者

カードの話者選択から切り替えられます。生成は常に**選択中の話者だけ**を行います（全話者同時生成はしません）。話者を固定する Lock ボタンがあり、WebSpeech で Lock している間は音声生成を行いません。

### 基本の話者（主軸エンジン・標準／端末の声）

| 話者 | エンジン | 備考 |
| --- | --- | --- |
| サチコ | Irodori-TTS v5（`irodori-cpu`、通常版14ステップ） | 主軸・声ファイル同梱 |
| ホムペくん | Irodori-TTS v5（`irodori-cpu`、通常版14ステップ） | 主軸・声ファイル同梱 |
| mio | `chibi-tts` | 主軸・モデルは別途ダウンロード |
| yamato | `chibi-tts` | 主軸・モデルは別途ダウンロード |
| Museの声 | Muse標準の声生成 | 追加モデル不要。表示名は `museVoiceName` で変更可 |
| 端末の声 | **WebSpeech** | 追加モデル不要。iPhone / Android / PC に入っている声（日本語が上に並ぶ） |

### VOICEVOX互換エンジン・外部受け口（500000〜650000台）

VOICEVOX 互換 API のエンジンや同梱の受け口が動いていれば、その話者もカードの一覧にそのまま出て選べます（エンジンが無い環境では一覧に出ないだけで、基本の話者はそのまま動きます）。

| 棚 | エンジン | 既定のアドレス | 対応 |
| --- | --- | --- | --- |
| 500000台 | VOICEVOX | `127.0.0.1:50021` | 対応 |
| 520000台 | VOICEVOX Nemo | `127.0.0.1:50121` | 対応 |
| 530000台 | SHAREVOX | `127.0.0.1:50025` | 対応 |
| 560000台 | ITVOICE | `127.0.0.1:49540` | 対応 |
| 570000台 | AivisSpeech | `127.0.0.1:10101` | 対応（対応表方式） |
| 580000台 | COEIROINK v2 | `127.0.0.1:50032` | 対応（対応表方式・独自API） |
| 590000台 | AquesTalk | `127.0.0.1:50029` | 受け口のみ（本体・キーは各自用意、入力はかな） |
| 600000台 | OpenJTalk | `127.0.0.1:50030` | 受け口のみ（本体・辞書・声は各自用意） |
| 610000台 | Piper | `127.0.0.1:50033` | 受け口のみ（本体・モデルは各自用意） |
| 620000台 | Kokoro | `127.0.0.1:50034` | 受け口のみ（モデルは各自用意） |
| 630000台 | Style-Bert-VITS2 | `127.0.0.1:50035` | 受け口のみ（本体・モデルは各自用意） |
| 640000台 | piper-plus | `127.0.0.1:50036` | 受け口のみ（本体・モデルは各自用意。Piper とは別棚） |
| 650000台 | AivisCloud | `127.0.0.1:50037` | 受け口のみ（`AIVIS_API_KEY` と `AIVIS_CLOUD_VOICES` で設定） |

自動起動・棚の非表示（`hidden`）・起動スクリプト・AivisCloud の注意点は下の「[VOICEVOX互換エンジン・外部受け口の設定](#voicevox互換エンジン外部受け口の設定)」を参照してください。

## 仕組み

基本の話者（サチコ／ホムペくん／mio／yamato／Museの声／端末の声）は外部サーバーも WASM も使いません。返事のたびに、Muse 側で次を行います。

1. 前のカードの状態（話者・Lock・自動再生・速さ・間・スキン）を読み、コンフィグ `state-<chat>.json` へ引き継ぎます。話者は判断で変えず、前のカードで選ばれていた話者に従います。
2. 返事文を文の句切れ（。！？）ごとに分けます。文同士はつながず、1文が長いときだけ読点で分けます。
3. 文ごとに並列で音声を生成し（irodori 最大2並列／chibi 最大4並列／Museの声 最大8並列／VOICEVOX互換棚 最大4並列）、`cache/` に保存します。同じ会話・同じ話者（声）・同じ文のときだけ次回から再利用します（Museの声は最初の一文で今の声を確かめます）。
4. カードの型（`assets/card-template.html`）に文・音声（MP3 を Base64 埋め込み）・状態を差し込んで HTML を組み立てます。
5. カードをチャットに貼り、返事文を送ります。

音声をカード内に埋め込むため、カード単体で再生できます。長い返事では 140 文字を超えると MP3 のビットレートを下げてサイズを抑えます。  
生成は文ごとに行うため途中で音声が切れず、カード側で文と文の間隔（間）も切り替えられます。

カードを使わず、話者を指定して音声ファイルだけを作ることもできます。手順は [SKILL.md](SKILL.md) の「カードを使わず、話者を指定して喋らせる」を参照してください（※端末の WebSpeech はカード側の機能のため、カードなしでは使えません）。

## 使い方

セットアップが終わったら、Muse にこのフォルダの [SKILL.md](SKILL.md) を読ませてください。以後は毎返事にスピーカーカードが貼られます。

状態はサイドチャットごとに分けます。チャットごとに `state-<chat>.json` を用意し、環境変数 `MINI_PANEL_CHAT` でどのチャットの状態かを示します。話者や Lock を変えたら、その変更は次のカードから反映されます。

## 音声の保存

カードから、今選んでいる話者・モードの音声を MP3 で保存できます。

- **保存メニューの開き方**:
  - **通常スキン**: スキン切替の隣の **💾** ボタンを押す
  - **シンプル UI / 同梱 Ultra**: 右側の **時間表示**（`0:00 / 0:00`）をタップ／クリックする
- **保存方法**（環境に合わせて自動で切り替わります）:
  - **iPhone / iPad**: 「ダウンロード」を押して共有シートから保存
  - **PC**: 「右クリックで保存」を右クリックして保存（ドラッグ＆ドロップにも対応）
- ※ 端末の声（WebSpeech）は音声ファイルの実体がないため保存できません。

## Chromeで自動再生しないとき

PCのChromeでは、ブラウザの自動再生制限でカードが自動で喋らないことがあります（FirefoxやiPhoneでは喋るのにChromeだけ喋らない、という形です）。Chromeの通常の設定には自動再生を許可するスイッチがありません。音声の許可リスト（`chrome://settings/content/sound`）へ入れても自動再生の許可にはなりません。

Windowsでは、管理者として開いたPowerShellで、自動再生の許可リスト（AutoplayAllowlist）へMuseのサイトを入れると自動再生できるようになります（2027-01-02に実機で確認）。

```powershell
New-Item -Path 'HKLM:\Software\Policies\Google\Chrome\AutoplayAllowlist' -Force | Out-Null
Set-ItemProperty -Path 'HKLM:\Software\Policies\Google\Chrome\AutoplayAllowlist' -Name '1' -Value 'https://muse.ai' -Type String
Set-ItemProperty -Path 'HKLM:\Software\Policies\Google\Chrome\AutoplayAllowlist' -Name '2' -Value '[*.]muse.ai' -Type String
```

入れたらChromeを完全に閉じて開き直してください。`chrome://policy` を開き、`AutoplayAllowlist` の右側が「未設定」でなくなっていれば入っています。なお `HKCU:` 配下へ入れようとするとアクセスが拒否されることがあります。その場合は上記のとおり管理者PowerShellで `HKLM:` 配下へ入れてください。

Edgeでは設定画面で許可できます。アドレスバーに `edge://settings/content/mediaAutoplay` と入れて開き、上の「サイト上でオーディオとビデオを自動再生するかどうかを制御します」は「制限」のままにして、下の「カスタマイズされた動作」の「許可」にある「サイトの追加」で `https://muse.ai` を追加してください。ページを更新すると自動再生できるようになります（2027-01-02に実機で確認）。

## Ultra mini Player（一番軽いプレイヤーの形）

![Ultra mini Player](assets/ultra-mini-player.png)

再生ボタン・波形・時間だけの最小プレイヤーも同梱しています。  
話者切り替え・ロック・スキン切り替えはありません。既定はサチコですが、指定した話者で喋ります。

通常の生成プロセス（要約・大きな型の組み立て）を通らない専用の軽い生成 `make_ultra.py` を使い、指定した話者の文だけを MP3 32kbps に圧縮してカードへ埋め込みます。添付ファイルはありません。届いたら自動で喋り、再生済みの印を保存するので開き直しでは喋りません。

```sh
python3 make_ultra.py --text-file reply.txt --out card.html --history-id <ID>
python3 make_ultra.py --text-file reply.txt --speaker 10 --out card.html --history-id <ID>
```

- 話者ID: `0` サチコ（既定） / `10` ホムペくん / `350000` mio / `350001` yamato / `900001` Museの声 / `500000〜659999` VOICEVOX互換・各受け口の棚（例: ずんだもん ノーマルは `500003`）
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
- **Museの声（`900001`）や端末の声（WebSpeech）だけ使う場合**: 追加のエンジン・モデルは不要です。
- **VOICEVOX 互換エンジン・外部受け口を使う場合**: 使いたいエンジン本体・モデル（または API キー）を各自用意します。

詳しい手順は [SETUP.md](SETUP.md) にまとめてあります。  
外部ダウンロードは、何をどこから落とすか宣言して、許可を得てから行ってください。  
※ 各エンジン・音声モデルを導入・利用する際は、それぞれのライセンス条項・利用規約をよくご確認ください。

## 設定（コンフィグ）

`state.example.json` をコピーして使います。生成もカードも、すべてここから読み込みます。

| 項目 | 意味 |
| --- | --- |
| `auto` | 最新のカードを自動再生するか |
| `mode` | `full`（全文）／`summary`（要約） |
| `speakerId` | 選択中の話者（`0`=サチコ、`10`=ホムペくん、`350000`=mio、`350001`=yamato、`900001`=Museの声、`500000〜659999`=VOICEVOX互換・各受け口の棚） |
| `speed` | 再生速度（0.8〜1.5倍） |
| `gapMs` | 文と文の間隔。`-1` は自動 |
| `fixedSpeaker` | Lock 中の話者。`null` は Lock なし。WebSpeech の場合は `ws:<声の名前>` |
| `museVoiceName` | 任意。Museの声（`900001`）の表示名に入れる自分の名前 |
| `skin` | カードの見た目 |

## VOICEVOX互換エンジン・外部受け口の設定

棚の設定は `engines.json` で管理します。

### 仕様と注意点

- **話者番号のルール**: 「棚の基数＋エンジンの話者ID」です（例: ずんだもん ノーマル ID 3 → `500003`）。
  - AivisSpeech（570000台）と COEIROINK v2（580000台）はエンジン側の番号が巨大・UUID 形式のため、一覧取得時に順に割り当てて `vv-mapping.json` に保存します（一度割り当てた番号は変えません）。
- **一覧の更新とキャッシュ**: カード作成時にエンジンから話者一覧を取得して `vv-speakers.json` に保存します（エンジン停止中は保存分を表示）。カードの 🔄 ボタンは端末の声（WebSpeech）専用で、エンジンの話者は次のカード作成時に更新されます。
- **自動起動**: `engines.json` の棚に `start`（`cwd` と `cmd`）があると、その話者の生成時にエンジンが止まっていれば自動起動します（選んだだけでは起動しません）。受け口の棚（590000〜650000台）は既定で `start` 入りです。本体エンジンもよくある置き場所を自動で探して起動を試みます。
- **棚の非表示（`hidden`）**: 既定では全棚表示（`"hidden": false`）です。一覧から隠したい棚だけ `"hidden": true` にすると、設定と生成機能は残したまま話者一覧に「（非表示）」ラベルだけが残ります。
- **AivisCloud（650000台）の注意**:
  - 非公開の自分の声も使えるのが利点ですが、別途利用料金がかかり、生成する文が公式 API（`api.aivis-project.com`）へ送信されます。**秘密の文は喋らせないでください**。
  - API キーはファイルやリポジトリへ書かず、環境変数 `AIVIS_API_KEY` で渡します（Muse 内では安全な保管庫に登録した鍵を代理で付ける形も利用可）。
  - Muse 内では外部送信のたびに許可カードが出ることがあり、文ごとに送るため長い返事では複数回許可が求められます。
  - 話者は環境変数 `AIVIS_CLOUD_VOICES` にモデル UUID を JSON で並べます（例: `[{"model_uuid":"<モデルUUID>"}]`）。`name` を省略するとモデル名から自動取得します（複数話者モデルは `speaker_uuid` も指定可）。
- **AivisSpeech のテレメトリ抑止**: 自動起動時は Sentry 送信を止めるため `--disable_sentry` を付与します。手動起動や `start.cmd` へ直接書く場合も付けてください（※AivisHub 等への接続はこの引数では止まりません）。
- **クレジット・利用規約**: 生成音声を外へ公開するときは、各エンジン・話者の利用規約とクレジット表記（例: 「VOICEVOX:話者名」）を確認してください。

### エンジン起動スクリプトの書き方

受け口の棚（590000〜650000台）は既定の `start` で `tts_bridges.py` / `aquestalk_bridge.py` を直接起動しますが、本体・モデル・声の場所は環境変数で渡す必要があります。エンジンごとに起動スクリプトを用意し、環境変数を設定してから起動する形がおすすめです。

```sh
#!/bin/sh
# 例: Piper（パスは自分の環境に置き換える）
export PIPER_BIN=/path/to/piper
export PIPER_VOICES='[{"name":"声の名前","model":"/path/to/model.onnx"}]'
exec python3 /path/to/irodori-muse-speaker/tts_bridges.py piper --port 50033
```

ポートは `engines.json` の該当棚の `url` と合わせ、`start.cmd` を起動スクリプトへ差し替えます。

```json
"start": { "cwd": ".", "cmd": ["/path/to/start-piper.sh"] }
```

| エンジン | 起動コマンド | 主な環境変数 |
| --- | --- | --- |
| VOICEVOX（500000台） | 本体エンジン（`run --host 127.0.0.1 --port 50021` 相当） | なし（本体の置き場所をスクリプトに記載） |
| AquesTalk（590000台） | `aquestalk_bridge.py --port 50029` | `AQUESTALK_LIB`（既定ライブラリ）、`AQUESTALK_VOICES`（JSON: `name`、任意で声ごとの `lib`） |
| OpenJTalk（600000台） | `tts_bridges.py openjtalk --port 50030` | `OPENJTALK_BIN`、`OPENJTALK_DIC`、`OPENJTALK_VOICES`（JSON: `name`、`htsvoice`） |
| Piper（610000台） | `tts_bridges.py piper --port 50033` | `PIPER_BIN`、`PIPER_VOICES`（JSON: `name`、`model`、任意で `speaker`） |
| Kokoro（620000台） | `tts_bridges.py kokoro --port 50034`（`kokoro`/`misaki[ja]` 導入済み Python で） | `KOKORO_VOICES`（JSON: `name`、`voice`）。モデル置き場変更時のみ `HF_HOME` 等 |
| Style-Bert-VITS2（630000台） | `tts_bridges.py sbv2 --port 50035` | `SBV2_URL`（本体 API の URL。既定 `http://127.0.0.1:5000`、本体は別途起動） |
| piper-plus（640000台） | `tts_bridges.py piper_plus --port 50036` | `PIPER_PLUS_BIN`、`PIPER_PLUS_VOICES`（JSON: `name`、`model`、任意で `speaker`） |
| AivisCloud（650000台） | `tts_bridges.py aivis_cloud --port 50037` | `AIVIS_API_KEY`、`AIVIS_CLOUD_VOICES`（鍵はスクリプトやリポジトリへ書かない） |

※ 起動スクリプトは、既にエンジンが動いていれば何もせず終わる形にしておくと、手動起動と自動起動が重なっても安全です。

## irodori-cpu のカスタム版について

公式 [nyosegawa/irodori-cpu](https://github.com/nyosegawa/irodori-cpu) v0.2.0 でも動きます。  
作者が使っているのは、v0.2.0 に [`patches/irodori-cpu-v0.2.0-custom.patch`](patches/irodori-cpu-v0.2.0-custom.patch) を当ててビルドしたカスタム版です。改変は2件です。

1. **caption/style キャッシュの常時有効化** — 公式では `--low-memory` のときだけ効くキャッシュを通常時も有効にします。音は変わりません。
2. **ステップキャッシュ** — 環境変数 `IRODORI_STEP_CACHE` で指定したステップでは DiT を回さず前のステップの速度を使い回します。生成が約2割速くなる代わりに、音は別テイクになります。

この一式の生成側は `IRODORI_STEP_CACHE=more` を付けています。公式版では環境変数が無視されるだけなので、公式版のままでも壊れません。ビルド手順と実測は [SETUP.md](SETUP.md) を参照してください。

## 部品（ファイル構成）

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
| `precache_vv.py` | VOICEVOX互換エンジン・各受け口（500000〜650000台）の音声を文ごとに生成・自動起動 |
| `engines.json` | VOICEVOX互換・各受け口の棚定義（ポート・自動起動・`hidden` 設定） |
| `vv_shelves.py` | 棚ごとの話者一覧・対応表（`vv-mapping.json`）・話者番号の解決 |
| `tts_bridges.py` | OpenJTalk / Piper / piper-plus / Kokoro / Style-Bert-VITS2 / AivisCloud の VOICEVOX互換受け口 |
| `aquestalk_bridge.py` | AquesTalk の VOICEVOX互換受け口 |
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

`cache/`（生成音声）、`data/`（カード履歴）、`history/`（返事テキスト・出力カード）、`bin/`（`irodori-cpu` 本体）、`models/`（モデル）、`state-*.json`（チャットごとの状態）、`last-widget-*.txt`（直前カードID）、`vv-speakers.json` / `vv-mapping.json`（棚の話者一覧・対応表）は実行環境に作られるもので、配布物には含みません。

## 変更履歴

- **2027-01-02**:
  - スタックチャンプラグの字幕同期を直しました。音声は文ごとの mp3 を
    フレーム連結で1本化し（Opus は禁止。iPhone で現在位置が0のままに
    なり、文が時々無音化するため）、文とタイムコードの対応表
    （`plug/stackchan/playlist.py`）で字幕・吹き出し・口・表情を
    音の現在位置へ合わせます。シークは一番近い文の頭へ跳びます。
    文ごと再生時代の再生プリキャッシュ・温め・壁時計の表示時計は
    外しました。詳細は `plug/stackchan/README.md` の変更履歴にあります。
- **2027-01-01**:
  - スタックチャンプラグ（`plug/stackchan/`）を同梱しました。明示指定
    （`MINI_PANEL_STACKCHAN=1`）のときだけ、顔描画・字幕・吹き出し付きの
    カードを生成します（🎨巡回・状態には乗せません）。表情タグ
    `[happy]` 等は字幕・読み上げに出さず表情だけに効きます。
    失敗時は通常カードに落とします。顔は simple / dog / deal-with-it の
    3種切り替え、表情の飾り（ハート・涙・怒りマーク・泡）とその
    オンオフ、シークバー、再生速度、音のループに対応します
    （音声は mp3 のみ。2027-01-02 に Opus を禁止しました）。
    クレジットは credits.json の規則で
    自動組み立てし、未確認の話者は推測で作りません。
- **2026-12-31**:
  - VOICEVOX 互換エンジン・各種受け口（500000〜650000台、AivisCloud・AquesTalk 等）の棚分け接続、自動起動、棚の `hidden` 非表示設定に対応しました。
  - 直前カードの状態取得（`MINI_PANEL_WIDGET_STATE`）を生成の必須条件とし、WebSpeech を含む話者・設定の引き継ぎズレを解消しました。
  - カード本体・同梱 Ultra の両方に音声保存メニューを追加し、結合保存する MP3 から ID3 タグを除外しました。
- **2026-12-30**:
  - シンプル UI の波形クリックで、現在の文内だけでなく返事全体から該当位置へシークして再生できるよう改善しました。

### 2027-01-01 直前カード状態の保険（履歴IDの照合）

- 方針: 手書き・古い状態JSONで話者が上書きされるミスを、生成を止めずに
  無効にする。止めると声が出なくなるため、受け皿は「捨てて続ける」形にする。
- 結果: `make_reply.py` の入口で一度だけ、渡された状態の `historyId` を
  直前カードの履歴ID（`last-history-<chat>.txt`、生成成功のたびに更新）と
  照合する。合わなければ上書きを捨て、最後の同期状態
  （`state-<chat>.json`）で生成を続け、ずれを stderr へ一行出す。
  `sync_state.py` は写す役のまま分ける。
- 注意: 本筋は毎回直前カードの状態を読むことであり、この保険は
  代わりにならない。カード側で変えた話者（WebSpeech含む）は、
  読みに行かないと分からない。

## ライセンス

コード、カードの型、文書は MIT License です（著作権者: KuboAvatar）。詳しくは [LICENSE](LICENSE) を参照してください。

次のものは MIT License の対象ではありません。

- **声ファイル**（`voices/` のサチコ／ホムペくん）— [VOICES.md](VOICES.md) の利用条件によります。なりすまし、公式に見せかける使い方、単体での再配布はできません。商用利用は事前に許可を得てください。
- **パッチ**（`patches/`）— `irodori-cpu`（Apache License 2.0）への変更であり、Apache License 2.0 の条件で配布されます。変更内容は [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) に明示しています。
- **モデルとエンジン** — 本体は含みません。`irodori-cpu` は Apache License 2.0、Irodori-TTS v5-Small は MIT License（モデルカードの倫理的制限あり）、`chibi-tts`／`chibi-yomi` は Apache License 2.0 です。依存関係の一覧は [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) を参照してください。
  - **外部エンジン・音声モデル（Irodori / chibi / VOICEVOX 互換 / AivisCloud / AquesTalk / Piper / Kokoro / Style-Bert-VITS2 等）を導入・利用・公開する際は、必ず各エンジン・各モデル・各キャラクターのライセンス条項および利用規約（商用利用可否・クレジット表記・禁止事項など）をよく確認のうえご利用ください。**

## 免責・注意

これは個人制作の非公式な道具です。Muse / Meta の公式製品ではありません。  
「現状のまま」提供され、動作・音声の生成や保存・将来の互換性について、いかなる保証もありません。

Muse 側の仕様変更などにより、声が生成できなくなったり、自動再生やカードの表示が止まったり、仕様が変わったりすることがあります。大事な音声は、別に保存しておいてください。

利用は自己責任です。本道具の利用、または利用できなかったことにより生じた損害について、作者は責任を負いません。生成音声の内容と利用の結果についても、利用者が責任を負います。
