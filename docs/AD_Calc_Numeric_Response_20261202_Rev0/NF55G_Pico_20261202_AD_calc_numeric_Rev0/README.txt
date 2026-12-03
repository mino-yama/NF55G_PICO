AD calc_value 数値単独返却改版 / 2026-12-02
開発配布ID: NF55G_Pico_20261202_AD_calc_numeric_Rev0

CAL_WRITE全入口・直接ADの正常応答を、NF55GのAD calc_valueの十進数単独へ変更。
例: 4448E230 -> 803.5341796875 / 45F83C38 -> 7943.52734375。
追加倍率・単位換算なし。AR_READの返却・期限、校正範囲・個体設定は維持。
ATE側の受信処理は、旧OK接頭辞・詳細形式から数値受信へ合わせる必要がある。
エラーは従来のERR形式。数値・エラーとも設定終端（現行CR）まで消費する。

配置対象はpayload/src/calibration_write.pyの1ファイルだけ。
試行・通信停止とログ正常終了を確認し、現在の同ファイルを退避してから配置、
SHA照合・再起動・起動後照合を実施する。
実機の/src/config.py、calibration_limits.py、manufacturing_parameters.pyは保持する。
source_snapshot/は正本の再現用。src/config.pyは機能False等の既定値のため一括配置しない。
NF55G本体FW・USBサブMCU・UF2ランタイムは更新対象外。
この作業では実機接続・配置は行っていない。実MicroPythonでの動作・Timingも未確認。

検証: Host Unit / Mock NF55G全696件、新規11試験、実CSV6点26コマンド再生成功。
通常値・負値・符号付き0・有限float32境界、NaN/Inf拒否、分割UART、Cache・ログを確認。
ソース38件を構文検査し、正本とのバイト一致・SHA-256を照合。
全回帰の再実行には元リポジトリのUSBサブMCUソース・nativeテスト用依存が必要。
製品精度・保持・実ATE通し、既存AR timeout原因は別途確認事項。
