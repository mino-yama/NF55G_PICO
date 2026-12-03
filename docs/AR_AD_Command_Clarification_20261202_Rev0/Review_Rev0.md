# NF55G AR ADとPicoコマンドの対応確認

2026-12-02 / Rev.0。原典読取りのみ。今回、Pico FW変更・配置・実機送信は行っていない。

## ユーザーが意図する対応

NF55G製品仕様・製品FWを優先する。その上で、ARを校正値書込み、AR_READを直前書込み値の読戻し、ADを補正後計算値読出し、AD_READをそのPico入口として認識している。ATE返却形式は単位なし、小数点を含む10進数文字列、整数に丸めない方式を維持する。

## 手元の原典から確認できた事実

| 原典 | 確認内容 |
|---|---|
| reference/FW_Review_S1.15_r1_20261118/S1.15_r1/NF55G/src/NF55_tbl.c:32–33 | ADの要求DATA長は10、ARは0。コメントはADJUST / ADJUST READ。 |
| 同版src/NF55_define.h:304–305 | CMD_ID_ADをADJUST、CMD_ID_ARをADJUST READとして定義。 |
| 同版src/NF55_serial.c:1221–1227 | ADはcmd_ad_procを実行、ARは処理完了へ分岐。 |
| 同版src/NF55_serial.c:1776–1804 | ADのTYPE/POINT/VALUE8を読み、float値とADCを補正領域へ設定し、EEPROM書込みを要求。DISCHG_I以外も同様の分岐。 |
| 同版src/NF55_serial.c:2350–2365 | AD応答は対象/点/ADC6/calc8。calcはfloat_to_aschexで出力。独立した計算値読出しではなくAD処理の応答。 |
| 同版src/NF55_serial.c:2368–2416 | AR応答は全5回路×2点の保存ADCとpoint値。point値はint_to_aschexで出力。 |
| reference/FW_Review_S1.15_r1_20261118/S1.13/NF55G/src/NF55_tbl.c:32–33 | 旧版もAD DATA10、AR DATA0、ADJUST / ADJUST READ。 |

したがって、照合した参考FWではAD=書込み、AR=補正情報読出しであり、ユーザー認識の製品コマンド対応と逆になる。

NF55192-G_S2.docxの7.3は電流/電圧の2点補正とSET操作を説明するが、AR=書込み/AD=計算値専用読出しという通信対応は今回の該当抽出から確認できない。試験治具仕様書Rev0にはAD_<TYPE>_<POINT>_<VALUE>、AR_REFRESH/AR読出しという既存対応がある。抽出内容と原本SHAはSource_Extract.jsonに記録。

RW11通信仕様r1/r2事前確認PDFの文字抽出は日本語が文字化けする。ASCII独立語AD/AR/ADJUSTの掲載は抽出上見つからず、これを製品専用拡張コマンドの正式仕様が存在しないという断定には使わない。r2の他項目を新規採用しない。

既存の実機記録ではAD423F4E147Bを送信してAD420003D04449766Eを受けている。別途実AR空DATAは146 bytesの全10点応答を返した。これらは参考FWの要求形と整合するが、接続中製品と参考S1.15_r1ソースの完全一致を証明しない。

## 現在適用済みのPico FW

- CAL_WRITE/直接AD入口：NF55GへADで校正書込み、応答calcを正確な小数文字列で返す。
- AR_READ：NF55GへARで補正情報を読出し、整数REFを例43.0の書式で返す。
- AD_READ：同一試行・製品・点の直近正常AD応答calc保存値を返す。NF55Gの現在値を独立読出しする機能ではない。

ユーザーが要求している独立した現在calc読出しと、現行AD_READ保存値表示は異なる。現在の試行外/保存値なしエラーはPico実装の条件であり、NF55G全体で読出しが不可能だという証拠ではない。

## 未確認と次に必要な情報

参考S1.13/S1.15_r1とは別に、AR=書込み、AD=計算値専用読出しへ変更された正式製品仕様・実使用FW版の有無と、その要求/応答形式は未確認。最新原典がある場合はその版を特定して比較する必要がある。確認前に製品コマンドを逆転させたり、空DATAのADを読出しとして送らない。

ATE返却形式は変更しない。AR/AD数値表現・小数保持等の既存Open IssueをCloseしない。
