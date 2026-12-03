# AD書込み単位の改版 Rev.0（2026-12-02）

ユーザー指示：DMM取得・照会のATE返却は現在の数値を維持し、NF55GへのAD書込み時だけ1000倍してmV/mAで送信する。

## 確定仕様

- CAL_WRITE（取得ID式・回路/A-B式）とAD直接指定の全TYPE1～5へ適用。A/Vの絶対値を1000倍した後、従来のbig-endian IEEE754 float32→大文字HEX8に符号化する。整数化・切捨てはしない。
- 例：BATT_CHG BのATE値0.8075 A→807.5 mA（VALUE8=4449E000）、1.85 A→1850 mA（44E74000）。BATT_V Aの8.12525 V→8125.25 mV。
- CAL_MEASURE/CAL_MEASUREMENTの倍率・小数精度・絶対値返却、符号付き原文Cache、既存50A/50mVシャント換算は維持する。「そのまま」はAD用1000倍をATE返却へ適用しないことを指す。
- calibration_limits.pyの設定単位はA/Vのまま。原入力の厳密な上下限包含を検査し、送信float32と境界はともに1000倍の単位で比較する。全6点の設定について換算後の非有限・float32範囲外・非ゼロのゼロ化も無送信拒否する。
- ログへinput/value（A/V）、wire_scale=1000、wire_unit=mA/mV、VALUE8とAD_DATAを記録する。
- AR_READはREF整数単独返却を維持。ADの単位指定からAR内部保存・係数・精度・保持を推定しない。
- 再送なし、既存Timeout、成功/成否不明時のCache失効、INFO/STATUS非昇格、Picoでの製品判定禁止を維持する。

## 改版出力

開発配布識別子：NF55G_Pico_20261202_AD_milli_Rev0。親PicoはMicroPythonであり、更新形式はMicroPythonアプリの配布ZIP（payload/src/に変更2ファイル、source_snapshot/にmain.py・src/・設定ファイルの再現用一式）。UF2ベースランタイムやUSBサブMCU FWの変更は不要。source_snapshot/src/config.pyはリポジトリ既定値（校正・外部機器等False）。差分更新はpayload/の2ファイルだけとし、実機の個体設定・校正設定は保持する。実機への書込みは今回未実施。

## 未確認事項

Host/Mock結果はResult_Rev0.txtとログを参照。製品AD/AR実通信、内部保存、再投入保持、校正精度・量産Timingは未確認。既存D5 ACK_TIMEOUT等のOpen Issueは継続し、本変更を根拠にCloseしない。

## 2026-12-02 実機配置追記

本書作成後、ユーザー指示により親COM14へ更新2件を実配置し、再起動・全51件SHA照合・実機RAM確認を完了。個体設定を保持、SD OK/drop0、通常常駐再開・ポート開放。製品校正精度等の未確認範囲は継続。[配置結果](Deployment_Rev2/Deployment_Result_Rev0.txt)。
