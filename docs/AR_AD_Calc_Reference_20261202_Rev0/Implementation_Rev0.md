# AR_READ：直近AD計算値の参考表示 Rev.0

2026-12-02 / 開発配布ID：NF55G_Pico_20261202_AR_calc_reference_Rev0。

## 今回のユーザー指示

AD応答calc_valueは補正後の計算値であること、書込み値の小数読戻しコマンドが未確認であることを承知のうえ、calc_valueの変動を参考に書込みを確認したい。その用途でARコマンドから小数付き計算値を表示する。

今回のAR_READは、同じ試行・同じ製品・同じ回路/A-B点で最後に正常受信したAD応答calc_valueを表示するATEコマンドとする。NF55Gが現在返したARデータ、EEPROM読戻し、現在の再計算結果としては扱わない。書込み完了・精度・再投入保持を証明するものでもない。

## コマンド

| ATEコマンド | 挙動 | 正常応答 |
|---|---|---|
| CAL_WRITE_<回路> <A/B> / 直接AD / 旧取得ID式 | 従来どおりADを送信し、正常calcを返して参考表示用に保存 | 受信calcの正確な十進数単独 |
| AR_READ_<回路> <A/B> | 直近の正常AD応答calcの参考表示。NF55GへのAR送信なし | 同じ小数付き数値単独 |
| AR_NF_READ_<回路> <A/B> | 実NF55G ARを送る明示診断。従来の実読出しを区別して保持 | 選択REFの整数単独（現行実装） |

例：CAL_WRITE_BATT_CHG BでAD応答444983FBを受信したら、CAL_WRITEと後続AR_READ_BATT_CHG Bはいずれも806.06219482421875＋CR。追加倍率・丸め・単位付加・OK接頭辞なし。終端は既存設定を使用。

## 参考値の有効範囲

- RAM専用で最大5回路×2点。INFOのFW_REVとUNIT_SERIAL、回路・点へ結び付ける。
- TEST_STARTで新試行開始、TEST_END成立、再起動時に全件破棄。
- 対象点への有効形式の書込み要求開始時に旧参考値を先に破棄。入力範囲拒否、未取得・未照会、通信異常・成否不明、応答不正等でも旧参考値を復活させない。
- INFO欠落・FW/号機条件不成立時は既存のERRを返し、参考値を破棄。製品識別が変われば以前の製品の値を返さない。
- 同回路の別点を後から更新しても、各点の表示はその点のAD応答受信時の記録。現在の係数で再計算しない。
- DMM取得だけでは参考値を更新しない。参考値は正常AD応答に基づく。
- 有効値がない場合はERR:AR_CALC_UNAVAILABLE。0や過去試行値で補完しない。受信calc自体が0.0/-0.0なら、それは有効な参考値として保持する。

## 記録と安全上の区別

AR_READ時はCAL/CALC_REFERENCEにsource=LAST_AD_RESPONSE、NF55G_TX=0、元のAD_ADC/CALC_RAW/VALUE8・AD応答フレームを記録する。NF55 RXのAR受信フレームを捏造しない。製品CacheのAR/STATUS/INFOをVALIDへ昇格させない。

AR_NF_READは実ARのRAWとAR_NF_READイベントを記録し、参考値を上書きしない。ACK後T2=100msとCommand Retryなしを維持。エラー接頭辞はAR_NF_READ_*へ区別する。実ARの小数情報・timeout等の既存Issueは未解決のまま。

AD入力の絶対値A/V・範囲保護・1000倍なし、AD成功の数値返却、関連Cache失効、FU禁止、製品判定をATEへ委ねる方針は維持する。

## 実装と互換性

変更対象はsrc/calibration_write.py、src/command_parser.py、src/main.pyの3ファイル。AR_READの意味を今回指示に合わせ変更したため、実NF55G AR読出しを行うATE工程はAR_NF_READへ明示変更が必要。参考表示を求める既存AR_READの書式はそのまま使用できる。

CAL_WRITEの応答とAR_READの参考値が同じことは、同じAD応答を表示している結果。独立した読戻し照合と見なさない。画面・ATEの項目名も「直近AD計算値（参考）」として扱うことを推奨する。

## 検証

Host Unit/Mock NF55G全707件成功（31.787秒）。新規tests/test_ar_calc_reference.pyの11試験で全5回路×A/B、数値/CR、無通信、入口別保存、更新、失敗/試行/製品変更失効、実AR分離、出所ログ、負ゼロを確認。従来の実AR回帰9ファイルはAR_NF_READへ移して継続。

直近実CSV T001571の8測定・4AD応答を新FWでオフライン再生。28 ATEコマンド、Mock AD4件、NF55G AR送信0件。

| 対象 | AR_READ参考表示 |
|---|---|
| BATT_CHG B | 806.06219482421875 |
| BATT_CHG A | 1889.3746337890625 |
| BATT_V A | 7955.615234375 |
| BATT_V B | 4937.45166015625 |
| DISCHG_I B | ERR:AR_CALC_UNAVAILABLE（範囲外でAD未成功） |
| DISCHG_I A | ERR:AR_CALC_UNAVAILABLE（最新値範囲外でAD未成功） |

## 配布と残課題

MicroPython更新ZIPのpayload/src/に上記3ファイル。実機の個体設定/src/config.py、校正・製造情報設定、/main.pyは保持する。source_snapshot/はリポジトリ既定設定を含む再現用であり、一括配置しない。3ファイルを同時に配置し、退避・SHA照合・再起動・起動後検証を行う。

この改修版は実機未配置。実MicroPython・実ATEの確認、製品精度・保持、実ARの小数形式・timeout、SD過去欠落等は未確認・継続。本変更で既存Open Issueを推測でCloseしない。

## 2026-12-02 配置追記

ユーザーのAR参考表示指示に従い、親Picoへ3件配置・再起動後51件SHA・実MicroPython RAM検証を完了。電源再投入後SD READY/drop0、新試行T001572の参考値保持を確認。実読戻しとの区別・残課題は維持。[配置結果](Deployment_Rev1/Deployment_Result_Rev1.txt)。
