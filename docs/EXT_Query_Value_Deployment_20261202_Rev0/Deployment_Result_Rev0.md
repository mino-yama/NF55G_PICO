# EXT_QUERY_VALUE 親Pico配置結果 Rev.0

日付：2026-12-02  
配布ID：`NF55G_Pico_20261202_EXT_query_value_Rev0`  
対象：親Pico COM14 / UID `2d35a1e11ac125e3`

## 配置

次の5ファイルを配置した。

- `/src/calibration_acquisition.py`
- `/src/command_parser.py`
- `/src/external_instrument_contract.py`
- `/src/external_instrument_link.py`
- `/src/numeric_response.py`（新規）

切替え前にPico上のPythonファイル51件をPCへ退避。配置前SHAを照合し、command_parser.pyは直近のAR参考表示配置で採用された実機版と一致することを確認した。`/src/config.py`はSHA-256 `516aa258cfa737338e7e56d37e1bbe485eb5c1430336584654c25119fc886dbf`を維持した。

初期状態はT001572終了済み、logger inactive、test_running=False、communication busy=False、外部Link busy=False、queue=0、SD OK/drop0。全配置ファイルをStageへ転送し、SHA・MicroPython compileを確認後、数値変換・parser分類・校正絶対値返却をPico上のRAMで検証してから切り替えた。

切替え後の5ファイル読戻し一致と全51件SHA一致を確認し、Picoを再起動。起動後も全51件SHA一致、IDN=`NF55G_PICO_FIXTURE,Rev.0`、個体config SHA一致、test_running=False、通信idle、SD OK/drop0を確認した。RAMで以下を再検証した。

- 正数・負数・ゼロおよび指数応答の十進展開
- OL、NaN、Inf、単位混在、非ASCII、複数行応答を数値成功にしない
- `EXT_QUERY_VALUE`は符号付き数値モード、`EXT_QUERY`は従来HEXモード
- 校正取得・Cache返却は絶対値

通常schedulerの再開を要求し、COM14を解放した。配置中にraw REPL移行・Stage検証で停止した回があったが、製品ファイル切替え前に中断し、原因（MicroPython printの未対応引数、REPL状態遷移）を修正後に配置を完了した。最終的な配置・起動後ハッシュ照合は成功。

## 配置ファイルSHA-256

- `calibration_acquisition.py`: `f33f21c050e9c4dab32cfb1d481017799953c25faacafa4e681702b7db67c55a`
- `command_parser.py`: `57239498f58b90661a0029e158ba80daa482cc3084ea902490bda01f900953b7`
- `external_instrument_contract.py`: `5cfb3c80f086dce14676380ccc492eb3756c0a63a4b0cd053c18279575c99aa5`
- `external_instrument_link.py`: `6b78139393a4baa883919c410e79024163191e8cb3d27990fe70c66097b80de0`
- `numeric_response.py`: `3365834d8422d0b4c72d93f4443b36160f3451e7e66dcfd456c772bc38926501`

## 範囲と残課題

- NF55G製品コマンド、実DMM Query、`EXT_QUERY_VALUE`の実ATE線上送受信は実施していない。
- 7355の実MD?応答形式、実ATE受信・表示、量産Timingは未確認。
- 製品PASS/FAIL判定なし。
- 既存SD課題など、今回の変更外のOpen Issueは継続。

Host/Mock回帰711件成功。関連focused suite 84件成功。`git diff --check`および変更ファイル診断にエラーなし。

## 証跡

同一フォルダの`Preparation.json`、`Applied.json`、`Verification.json`、`Runtime_Recovery.json`、`backup/`、`payload/`、`readback/`、各`*_operations.jsonl`を参照。
