# AD_READ追加 / 2026-12-02 Rev.0

配布ID：NF55G_Pico_20261202_AD_read_Rev0。

`AD_READ_<回路> <A|B>`をATEコマンドとして追加する。回路はDISCHG_I、BATT_V、ACDC12V_V、BATT_CHG、12VOUT_V。

同一試行・同一製品・対象点の直近正常AD応答に含まれるcalc_valueを、単位なし・丸めなしの正確な十進数文字列で返す。例：`444983FB`→`806.06219482421875`。ATE UART終端はCR。追加の1000倍換算なし。

このコマンドは保存済みAD応答の照会であり、NF55GへADを送信しない。再書込み・再測定・現在値の再計算・ARからの代用をしない。NF55Gにcalc専用読出しがないため、新鮮な実測calcを取得する機能ではない。再起動前や試行外に行われた校正から値を復元する機能もない。

有効な試行とINFOの対応FW/製品識別が必要。試行外は`ERR:CAL_NO_ACTIVE_TRIAL`、個体条件不一致は`ERR:CAL_SAMPLE_IDENTITY`、未取得/失効/同点成功AD応答なしは`ERR:AD_CALC_UNAVAILABLE`、対象不正は`ERR:AD_READ_TARGET`、点引数不正は`ERR:AD_READ_ARGUMENTS`。試行開始/終了・製品変更・再起動・対象点の書込み失敗などの既存失効条件を維持する。

ログはCAL/AD_CALC_READ、source=LAST_AD_RESPONSE、NF55G_TX=0、回路・点・ADC・calc HEX・入力VALUE8・AD応答原文を記録する。SD書込みは既存RAM Queue運用。

AR_READは別のままで、NF55GへARを送り補正REFを取得する。AR_NF_READ旧診断も維持。FU禁止、同時通信禁止、通信期限・Cache失効・Pico無判定の規則は変更しない。

変更：src/command_parser.py、src/main.py、src/calibration_write.py。試験：tests/test_ad_read_calc.py。旧参考表示試験をAD_READ専用に移し、全回路点、反復照会、失敗時失効、試行/製品分離、正確な小数・負ゼロ、ATE CR、NF55G送信ゼロ、AR診断との分離を確認。

Host/Mock全回帰の実績はRegression.log、配布ハッシュはManifest.json。実配置結果はDeployment_Rev0配下に別途保存する。新規の校正書込みはこの改版適用で行わない。実ATE線上受入と、実AD書込み成功後の実製品値取得は未確認。AR小数保持等の既存Open Issueは継続。
