AD mA/mV改版 Rev.0 / 2026-12-02
開発配布ID: NF55G_Pico_20261202_AD_milli_Rev0

ATEへのDMM取得・照会値は従来の倍率を維持します。
NF55G AD書込み時にだけA/Vの絶対値を1000倍し、mA/mVのfloat32 HEX8で送ります。
例: 0.8075 A -> 807.5 mA / 4449E000。
範囲設定calibration_limits.pyはA/Vのままです。

payload/src/の2ファイルが既存親Pico FWへの差分更新対象です。
配置前に試行・製品通信を停止して既存2ファイルを退避し、両方を更新してください。
個体設定/src/config.pyと校正・製造情報設定は保持します。
配置後は2ファイルのSHA-256照合・再起動・設定確認が必要です。
この配布物作成では実機配置・製品通信は行っていません。

source_snapshot/は再現確認用の親Picoソース一式です。
同梱src/config.pyはリポジトリの既定値で、校正・外部機器等はFalseです。
source_snapshot/を個体設定の上へ一括コピーしないでください。
USBサブMCUとMicroPython UF2ランタイムは変更対象外です。
manifest.jsonはsource_snapshot/全件のSHA-256を記録しています。
tests/は配布ソースで実行したHost/Mock回帰です。
実製品の校正精度・内部保存・AR読戻し・再投入保持・量産Timingは未確認です。
