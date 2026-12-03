# Test Specification / Mock NF55G Specification

2026-12-02 AD_READ追加版 NF55G_Pico_20261202_AD_read_Rev0 を親Pico COM14へ3件配置。変更前53件退避、配置後/再起動後全53件SHA一致、個体設定保持。Host/Mock723件成功、実MicroPython隔離Mockで全10点の小数/CR・無通信・欠落時エラーを確認。実アプリAD_READ受理確認（現在試行外）。製品コマンド送信なし、SD OK/drop0、通常アプリ再開・ポート解放。実製品成功AD後の値取得/ATE実線受入は未確認。[配置結果](AD_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。


2026-12-02 AD_READ_<回路> <A/B>を追加。同一試行/製品/点の直近正常AD応答calcを、丸めず単位なし小数文字列で返す。製品へのAD送信・再書込み・AR代用なし。保存値なしはERR:AD_CALC_UNAVAILABLE、試行外はERR:CAL_NO_ACTIVE_TRIAL。AR_READ実AR読出しは維持。関連IssueはOpen継続。[仕様](AD_Read_20261202_Rev0/Implementation_Rev0.md)。



2026-12-02 AR実読出し改版 NF55G_Pico_20261202_AR_NF_read_Rev0 を親Pico COM14へ1件配置。変更前52件退避・配置後/再起動後全52件SHA一致、個体設定保持。実MicroPython隔離Mockで全10点の小数点付き数値/CRと無丸めを確認。製品コマンド送信なし。再起動後SD OK/drop0、通常アプリ再開・ポート解放。配布時の未配置記載は履歴となる。ATE実線受入・AR内部小数保持等のIssueは継続。[配置結果](AR_NF_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。





2026-12-02 ユーザー指示：`AR_READ_<回路> <A/B>`を直近AD参考表示から実NF55G AR読出しへ変更。選択点の整数HEX REF8を丸めず単位なし小数点付き十進数（例1.0）で返す。ARにない小数桁の復元やAD calcによる代用は行わない。既存AR_NF_READ整数診断、試行/個体保護、ACK後T2=100msを維持。配布準備のみ・実機未配置。関連IssueはOpen継続。[仕様・検証](AR_NF_Read_20261202_Rev0/Implementation_Rev0.md)。



2026-12-02 EXT_QUERY_VALUE回帰・実機RAM検証：`EXT_QUERY_VALUE 2500 MD?`で正負指数、ゼロ、末尾桁保持、数値単独応答を確認。`EXT_QUERY`は従来HEX原文、`EXT_SEND`は送信専用を維持。OL/NaN/Inf/単位混在/非ASCII/複数行は数値成功にしない。校正Queryは絶対値。Host/Mock全711件、focused 84件、親Pico RAM検証成功。実7355応答とATE実線受入は未確認。[配置結果](EXT_Query_Value_Deployment_20261202_Rev0/Deployment_Result_Rev0.md)。











2026-12-02 AR参考表示改版 `NF55G_Pico_20261202_AR_calc_reference_Rev0` を親COM14へ3件配置。再起動後全51件SHA一致・個体設定保持、実MicroPythonで直近AD calcの参考表示・無通信・失効・数値/CRを確認。AR_READはLAST_AD_RESPONSE参考表示、実AR診断はAR_NF_READへ分離。再起動後SD CMD0失敗は電源再投入でOK/READY/drop0へ復帰（原因未解決）。新試行T001572のBATT_CHG B参考値804.11181640625を読取り確認し、試行を終了せず常駐復帰・ポート開放。[配置結果](AR_AD_Calc_Reference_20261202_Rev0/Deployment_Rev1/Deployment_Result_Rev1.txt)。











2026-12-02 ユーザーの参考確認用途によりAR_READを直近正常AD応答calcの小数参考表示へ変更。試行/製品/回路/点を限定し、NF55GへのAR送信なし。無効時ERR:AR_CALC_UNAVAILABLE、失敗・試行終了等で旧値を返さない。ログにLAST_AD_RESPONSE/NF55G_TX=0を明記。実NF55G AR診断はAR_NF_READへ分離して保持。Host/Mock707件成功、実CSV28コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AR_calc_reference_Rev0`、実機未配置。[新仕様・検証](AR_AD_Calc_Reference_20261202_Rev0/Implementation_Rev0.md)。











2026-12-02 AD calc数値単独返却改版 `NF55G_Pico_20261202_AD_calc_numeric_Rev0` を親COM14／UID 2d35a1e11ac125e3へ1件実配置。変更前51件退避・再起動後全51件SHA一致、個体設定保持。実MicroPython RAMで5数値＋負ゼロの数値単独/CR出力、NaN/Inf/不正HEXの曖昧エラーを確認。製品AD/AR送信なし、通常常駐再開・ポート開放。書込み前SD MOUNT_ERR/drop563、再起動後SD OK/drop0。過去の欠落回復・原因解消とは扱わない。[配置結果](AD_Calc_Numeric_Response_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.txt)。











2026-12-02 ユーザー指示でAD成功応答をcalc_valueの数値単独へ変更。CAL_WRITE全入口・直接ADで受信float32を追加換算せず正確な固定小数点十進数へ展開。ADC/HEX/原文はログ保持。不正calc/NaN/Infは応答異常・ambiguous=True、既存範囲・Cache失効・AR整数/T2は維持。Host/Mock696件成功、実CSV6点の26コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AD_calc_numeric_Rev0`、親Pico実機未配置。[改修仕様・検証](AD_Calc_Numeric_Response_20261202_Rev0/Implementation_Rev0.md)。











2026-12-02 ユーザー指示でADの1000倍変換を取り消し、今朝の変更前バックアップへソース・親COM14の2ファイルを復元。再起動後の全51件SHAが変更前と完全一致。従来のA/V float32送信、ATE値維持、SD OK/drop0、通常常駐再開・ポート開放を確認。Host/Mock685件成功。NF55G保存校正値は今回戻しておらず、停止原因・製品精度は未確認。先の1000倍採用・配置記載は履歴として扱い、現行仕様には適用しない。[復元結果](AD_Scale_Rollback_20261202_Rev0/Rollback_Result_Rev0.txt)。











2026-12-02 親Pico COM14／UID 2d35a1e11ac125e3へAD mA/mV改版 `NF55G_Pico_20261202_AD_milli_Rev0` の2ファイルを実配置。変更前51件退避、再起動後全51件SHA一致・個体設定保持。実機RAMでAD用1000倍とATE値維持・厳密境界を確認。校正有効・号機照合OFF、SD OK/drop0、通常常駐再開・ポート開放。試行T001559は正常終了。製品AD/AR送信なし、製品精度等の既存Issueは継続。[配置結果](AD_Milli_Write_20261202_Rev0/Deployment_Rev2/Deployment_Result_Rev0.txt)。











2026-12-02 ユーザー指定：AD書込みのみA/V絶対値を1000倍し、mA/mVのfloat32 HEX8で送信する。ATEのDMM取得・照会値と範囲設定のA/V単位は維持。直接・Cache・旧ID経路を更新、AR整数返却は維持。開発配布ID `NF55G_Pico_20261202_AD_milli_Rev0`、実機未配置・製品精度未確認、既存Issueは継続。[仕様・配布・検証](AD_Milli_Write_20261202_Rev0/Implementation_Rev0.md)。











2026-12-01 ATE画像0062/0063の応答ずれを再現する2試験を追加。CAL_WRITE未読→AR_READ送信では受信先頭がCAL_WRITE詳細応答、次がAR整数となること、CAL_WRITE応答を先に消費すればAR整数＋CRだけを受信することを確認。既存AR UART試験と計4件成功。実機FW変更なし。[画像・再現結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_ATE_Output_Trace_Rev0/Photo_Response_Order_Rev0/Report_Rev0.txt)。







2026-12-01 ARの生データ混入申告に対し、NF55 MockのAR生フレーム→共通処理→1バイト分割ATE UARTの通し2試験を追加。REF0/42/1850に対し出力が整数ASCII＋CRのみで、不正REF時も原文や偽0が出ないことを確認。実受信CSVとの照合は受領待ち。[経路調査](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_ATE_Output_Trace_Rev0/Investigation_Rev0.txt)。







2026-12-01 整数返却を現行期待値へ更新。リアルタイム電流0/1/500/1850/65535の保持と分割ATE UARTで1850/500/65535を返す2試験追加。AR正常応答の小数点なし・REF8保持も検証し、全672件成功。[結果仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Integer_Readback_Rev0/Implementation_Rev0.txt)。







2026-12-01 AR数値単独返却5試験を追加。5回路×A/Bで異なるADC/REFを与え選択点REFだけを返すこと、HEX文字とuint32最大値の無丸め変換、不正値拒否、ADC/REFログ保持、書込み1.85に読戻し1.0をそのまま返す無判定を確認する。既存AR待ち時間・エラー試験は維持。[仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Decimal_Response_Rev0/Implementation_Rev0.txt)。







2026-12-01 製造情報6試験追加：初期0の全欄位置とFW/予約保持、任意値の明示SS→D5→6 Query、照会後設定変化でのDATA保持、不正設定の無送信、設定欠落、6桁号機境界。全662件成功。従来SS期待値を新9欄工程へ更新。[仕様・ログ](ADU_BBU_Manufacturing_Parameters_20261201_Rev0/Implementation_Rev0.txt)。







2026-12-01 校正号機照合切替の7試験を追加：Falseで000832のCache／直接書込み・ARを許可、Trueで000832拒否／000001許可、設定欠落の既存限定、FW・INFO・号機形式とA点範囲保護の維持。[暫定仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Serial_Gate_Temporary_Off_Rev0/Implementation_Rev0.txt)。







2026-12-01 BATT_CHG B点上限0.9 Aへの変更に伴い、±0.8086／±0.9の許可、±0.9000000001／±0.3999999999の無送信拒否を直接指定・Cache両入口で追加。A点の±0.8086拒否も維持。[結果・ログ](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Charge_B_Limit_20261201_Rev0/Result_Rev0.txt)。







2026-12-01 ユーザー指摘を反映：書込み直前だけでなく、CAL_MEASURE取得完了／CAL_MEASUREMENT照会のATE正常応答も絶対値へ修正。例-0.8086→0.8086。原文・内部Cache・詳細ログの符号は保持し、AR_READの無判定・ATE判定と書込み範囲保護は維持する。 [ATE絶対値応答仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/ATE_Absolute_Response_Rev0/Implementation_Spec_Rev0.txt)。











2026-12-01 絶対値AD回帰を追加：負のCache値全6点・直接指定・旧ID式、絶対値の厳密範囲検査と拒否時Cache保全、異なる整数REFの無判定AR返却・自動ARなしを確認する。 [絶対値書込み・読戻し仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Absolute_Write_Readback_Rev0/Implementation_Spec_Rev0.txt)。











2026-12-01 数値単独応答回帰：正負・負ゼロ・整数小数点・末尾0と精度、3回路×A/B・両照会入口、MD取得完了／照会の実送信バイトが数値と終端だけであること、詳細ログ保持、旧Cache失効・Query無送信・HOST復旧併用を確認する。 [現行数値応答仕様](DMM_MD_Format_Check_20261201_Rev0/FW_Decimal_Response_Preparation_Rev0/Implementation_Spec_Rev0.txt)。











2026-12-01 HOST復旧回帰：実HOST Cエンジンと親Pythonでfault→RESET→新nonce/READY→通常HELLO→新Q送信、旧Q非再送、ACK損失、READY未成立、期限、取消、UART異常、旧応答隔離とCAL取得を検証する。実機検証は別途必要。 [取り込み仕様](DMM_MD_Format_Check_20261201_Rev0/FW_Recovery_Preparation_Rev0/Implementation_Spec_Rev0.txt)。











2026-11-28 R3限定受入完了：ADC／DCV／R3（200 mVレンジ）・入力設定40 mV・セット間1秒で400／400セットを同一session・無リセット完了。ERR?全400件0、A/T/R相関・CRC等異常0、全セットSD／TEST_LOGGER／TEST_LOG_DROP正常・drop0。実SD CSV400件14列4,400行の開始終了／ATE原文／SHAとPC実ファイルSHA全件一致。回収後のR3／HOST同じnonce／自己診断／配置37件一致・常駐再開を確認。実シャント・製品校正精度・AD／AR通し等とは区別する。[基準・数値・証跡](7355_R3_Acceptance_20261128_Rev0/Final_R3_Acceptance_Rev0.md)。







2026-11-28 R3・入力源40 mV：DISCHG_I／BATT_CHGのA/Bと同点再取得の5件で、V原文→mV→Aの厳密換算、対象・点・ID・原文CRLF、再照会不変とHOST出力0、再取得旧ID拒否・終了失効を確認。診断原文13,315バイト163フレームは独立CRC検査0エラー。単発耐久1件と実SD CSV照合成功。Host／Mock596件・ランナー模擬6件成功、400セットは別記録で実行中。[取得・開始記録](7355_R3_Acceptance_20261128_Rev0/Corrected_R3_Acquisition_Rev0.md)。







2026-11-28 校正照合責任：VERIFY比較はPico機能として停止する。旧`AD_VERIFY`系コマンドが無送信で拒否されること、明示`AR_READ_<回路> <A/B>`が選択点のADCとREF8原文を返すだけであること、比較・0/1分類・製品判定をATE側のみが行うことを回帰試験する。AR_READ後もAR CacheをVALIDにしない。Host/Mock全597件成功。







2026-11-28 配線修正後：新HOST管理通信復旧、通常RESETの新nonce・READYと7355 IDN32バイト一致を確認。R3設定読戻し後の入力200 mVはOLとなり、校正Cache採用拒否・TEST_END=OK。40 mVへ変更依頼中。新個体ID引数の耐久模擬6件成功、旧IDでは試行開始しない。実機400セット未開始。[復旧証跡](7355_R3_Acceptance_20261128_Rev0/Corrected_Wiring_Recovery_Rev0.md)。







2026-11-28 HOST波形観測：HOST取り外しで親GP12波形あり／GP13 Highをユーザー確認。反復INFO74回後のATE空応答と親RST後の正常復帰を別記録。HOST再接続・GP1観測準備後は10回へ限定し、全回ERR:HOST_TIMEOUT、最後IDLEを確認。HOST端波形は回答待ちで、送信指令受理と物理信号到達を分けて扱う。[実測記録](7355_R3_Acceptance_20261128_Rev0/host_replacement_01/scope_host_gp1_01/README.md)。







2026-11-28 交換HOST受信端比較：待機中の親GP12を一時SIO出力で低／高各30秒へ固定し、20 ms待機後の親読戻し0／1とHOST GP1の手動電圧を対比。ユーザー測定値は両区間3.28 V。PIO CTRL=7・TX activeと常駐処理を復元。初回15秒条件は再実施指示によりHOST電圧値未採用。R3測定は実行せず、原因箇所は未確定。[結果・記録](7355_R3_Acceptance_20261128_Rev0/host_replacement_01/Rx_Level_Comparison_Rev0.md)。







2026-11-28 交換HOSTのPIO依存分離：親UART0を保守中だけGP12/13・115200/8N1へ切替え、CRC／新ID／challengeが正しい情報要求1件を送信。1,500 msで受信0。ATE57600/GP0/1とGPIO／パッド／PIO IRQ・activeを復元し、COM7占有解除後のATE正常応答を確認。通常INFO timeoutが継続し、給電実測待ち。製品指令・R3測定なし。[実機結果](7355_R3_Acceptance_20261128_Rev0/host_replacement_01/UART_Comparison_Rev0.md)。







2026-11-28 HOST交換時配置確認：新個体73AD3A60D10514E9を識別し元Flash全2 MiB退避・verify、通常.25.2 load -v・独立verify・版読戻し。親の接続先IDだけを変更し、事前compile・読戻し・再起動後の実行中新ID・37件SHA一致を確認。通常ATE経由INFOはtimeoutのため復旧判定しない。補助COM23欠落で停止した初回と、補助を任意扱いにした本経路の失敗は別記録。[結果](7355_R3_Acceptance_20261128_Rev0/host_replacement_01/Result.md)。







2026-11-28 HOST両方向診断：USB処理なしの一時候補で、親の141バイト要求時にHOST UART受信増分なし。native USB起点の診断応答書込みに同期して親UART受信0・GP13サンプル変化0を記録した。内部書込み計数と端子実信号は区別する。親GPIO12の20 ms待機後low／high読戻し・PIO設定復元を確認。一時候補は元の全Flashへ復元・verify済みだが通常INFOは未復旧。R3測定・400セットには加算しない。[復旧記録](7355_R3_Acceptance_20261128_Rev0/Host_Recovery_Rev0.md)。







2026-11-28 7355 R3事前切り分け：親37件SHA一致、HOST現行.25.2全Flash退避・既知UF2一致、UART単体診断でHOST起動と親照会時のUART受信増加なしを確認。元の全Flash復元・verify済み。通常構成復帰後もINFO timeout、IDLE／SD OK／drop0。R3校正取得・400セットは未開始。R3ランナー模擬4件とHost／Mock596件成功は実機受入とは区別する。[結果](7355_R3_Acceptance_20261128_Rev0/Result.md)。







2026-11-28 SS／D5追加実機試験：開始時D5全100バイトを退避・直前再照合し、実QR Bを通常ATE入口から取得・照会してQR_WRITE、別INFO_REFRESHでUNIT3欄一致と他86バイト保持を確認。UNIT開始値へSS復元後、D5全100バイト一致を独立照会で再確認。実SD CSV69行14列・SHA一致、自己診断全OK・drop0、配置37件一致。監視出力混在による初回停止・復元確認の履歴も保存。RSTなし起動・量産総合条件等は未確認。[結果と証跡](QR_Production_Integration_20261128_Rev0/product_02/Result.md)。







2026-11-28 QR双方向受付の実機試験：通常20＋旧QR排除10セットを、実スキャナー／通常ATE UART入口／専用実SD領域で確認。旧AのHID途中観測→同一ID破棄応答→Bだけ取得、原文35文字・SS候補50バイト、終了後旧ID拒否、drop0、CSV30件の14列・内容・SHA一致を照合した。RAM試験ハーネスを使用し製品UARTは未割当、SS送信0件。RSTなし起動、初回HID前遅延、実製品SS／D5、量産複合負荷と正式受入は未確認。[結果と手順](QR_Production_Integration_20261128_Rev0/Result.md)。







2026-11-28追加実機テスト：隔離した実SDで異常系6件、PC COM7経由の通常UARTサーバー30試行＋CONT（215要求、drop0）、CSV31件・397行の14列／時刻空欄を確認。ユーザーの全給電OFF／ON後に仮ID1→2と旧ログ保全、RTC未再設定での時刻進行・OSF=0も確認。[追加実機結果](RTC_Fallback_Log_Extended_Test_20261128_Rev0/Result.md)。書込み途中の電源断、物理RTC未接続、量産ATE・複合負荷は未検証。











2026-11-28 RTCログ改修を親Picoへ配置。変更4件の読戻しとアプリ対象37件のSHA-256一致、実SDの仮ID保存・S/N付加・CONT分割・busy延期、ハードリセット後の最大47→48採番を確認。常駐処理再開・COM6解放済み。[配置・実SD結果](RTC_Fallback_Log_Deployment_20261128_Rev0/Result.md)。実電源OFF/ON、物理RTC未接続、途中電源断・量産Timingは未検証。以下のPico未配置の記載はソース実装時点の履歴。











2026-11-28 RTC異常時ログ改善をソース実装。RTCなし／取得失敗／無効日時はNO_RTC_T番号.csvまたはNO_RTC_C番号.csvとし、S/N付加後もIDを保持。両BANKの確認済み番号最大値＋1を共用し、確認失敗時は採番・保存を行わない。全596件Host/Mock成功。Pico未配置・実カード電源断未検証。[実装・検証記録](RTC_Fallback_Log_Implementation_20261128_Rev0/Result.md)を参照。











2026-11-27 校正改版を実装：校正点はA/B、Cache書込みは回路＋点の一重指定、直接ADもA/B指定へ切替。必須3回路×A/Bの上下限をルートcalibration_limits.pyで管理し、送信直前に共通検証する。旧形式は拒否。現行契約は[校正実装仕様Rev.0](Calibration_AB_Implementation_20261127_Rev0.md)を優先する。以下の過去日付の旧点表記・実装許可待ちは履歴であり現行書式ではない。サンプル個体限定・AR小数保持等のOpen Issueは維持。2026-11-27に親Picoへ配置し、36件読戻し一致・起動・保護処理を確認。[親Pico配置結果Rev.1](Calibration_AB_Pico_Deployment_20261127_Rev1/Result.md)参照。実測校正は未実施。







## 2026-11-26 ARのT2を100msへ確定（山田承認）







- 保存情報を読むD5／EL／OLと同じく、有効ACK受信後のAR T2を100msに確定。config.T2_AR_MSを追加し、SampleCalibrationWriteのARだけへ適用。AD診断T2=1000msは維持。



- 新規tests/test_ar_timing.pyで、ACKが20ms後・応答が送信119ms後（ACK後99ms）なら正常、121ms後（ACK後101ms）ならtimeoutとなることを、回路名付き／旧互換AD_VERIFYの両入口で検証。timeout時のAR再送なし・AR Cache非昇格、および500ms後のAD応答受理も確認。時刻はFakeClockによる模擬値で実機測定ではない。



- 関連18件成功（2.311秒）。全Host Unit／Mock NF55G 569件成功（24.018秒）。ログ: tmp/ar_t2_100ms_host_mock_20261126.log。git diff --check成功（改行コード警告のみ）。



- OI-12のT2決定は承認によりResolved。OI-04の返却契約・小数保持、OI-20の正式長さ・順序等と実機Timing検証は継続。AR_REFRESH／AR Cache Queryの追加なし。



- 次回の親Pico配置候補はAD_Direct_Pico_Preparation_20261126_Rev1。34ファイルが原本とバイト一致しmanifest SHA-256一致。Rev.0は履歴として保持。実機配置・校正値変更は未実施。











2026-11-26 直接指定ADの回帰: `tests/test_direct_ad.py`でTYPE5種×Point2種の実フレームと負の小数、DMM／Cache不要、回路名・指数指定、構文とfloat32異常の無送信拒否、診断・試行・個体・BUSY gate、別ARの読戻し、Cache失効、後続timeout時の旧比較元破棄、対象不一致応答、UART例外・Command Retry禁止と原文ログを確認する。実機配置・AD書込みは別途。[手順](AD_Direct_ATE_20261126_Rev0.md)。







2026-11-25 7355のADCコマンド採用確認。`R3`／`R5` を指定後の `R?` と照合し、R3では40 mV設定の直流電源入力を5回取得した。R5でセット間1秒の400/400セットを完了し、CSV400件を照合した。[採用条件と実機記録](ADC_Decimal_Hardware_Test_20261125/run_02/ADCMT_ADC_Command_Compatibility_Rev1.md)







2026-11-25 7355 ADCコマンド取得。最初のEOMを使わず新たな完了を待つこと、照会間隔20 ms、誤設定時の取得拒否、総期限、送信前取消しをMockで確認。全548件成功。実機BATT_VでR5取得→R3オーバーレンジでキャッシュ失効→R5再取得を確認。[証跡](ADC_Decimal_Hardware_Test_20261125/run_02/ADCMT_ADC_Command_Compatibility_Rev0.md)







2026-11-25 測定器HOSTのUSB診断回帰。タイムアウトEへのOUT ACK／NAK／その他・最終PID・エンドポイントの追記で、X1のsession、request、mode、timeout、曖昧フラグを維持することを確認する。通常応答・対象外E・追記でpayload上限を超える場合は従来のフレームを返す。







2026-11-25 ATE終了直後の回帰。`TEST_END` 応答後120 msに到着する `PICO_SELF_CHECK?` を同期SD再認識より先に処理し、最後のATE処理後250 ms連続idleで再認識を1回実施する。未送信応答・待ち要求がある場合と、書込み障害後に再認識できることも検証する。







2026-11-25 CDC既着FIFO境界回帰の続報: 旧64byte処理で期待した5失敗を再現。変更後のHost Unit／Mock NF55Gは新規受信回帰6件を含む全534件成功。ARMビルドと実機耐久の受入は未完了。[検証ログと結果](USB_Host_Reset_Study_20261121/Debug_20261125_01/Firmware_Verification_20261125_Rev0.md)







2026-11-25 CDC既着FIFO境界回帰: `tests/test_external_meter_rx_service.py`で実C受信service＋engineを検証。応答2～192byteと分割境界、64/128byte終端後に既着の余分なデータがある場合のR禁止／fault／次Q拒否、256byte過長、未要求データ、空FIFOでreadを呼ばないこと、期限時の成否不明を6件で確認し成功。USB APIはFIFO stubであり実USB転送試験とは区別する。変更前全Host/Mock528件成功。変更後全体回帰・旧処理再現・ARMビルド完了・実機CDC／400セット耐久は未完了。[検証記録](USB_Host_Reset_Study_20261121/Debug_20261125_01/Result_Rev0.md)。







2026-11-24 CDCエラー値後の継続条件: 完全応答としてATEに届いたREADエラー値/OLはATEが判定し、必要なら次READ?を明示発行する。Pico/Hostは値の意味だけではfault停止せず、その後続要求を新規要求として応答する。Pico/Host自動再送はしない。timeout/AMBIGUOUS、応答欠落・破損・相関異常は計器値エラーと分けて停止し、成否不明要求を再送しない。実C HOST/親native回帰でoverrange相当の応答後の次READ成功を追加し、全528件成功。実機でのエラー値後続READと400セット/24時間試験は未確認。







2026-11-24 USB HOST CDC量産前耐久基準: レンジはATEが選択し、Pico/Hostは値を補正・最適化しない。固定した電源/配線条件でTEST_START→7355 READ? 1回→SYST:ERR?→TEST_ENDを1セットとし、24時間以内に400セット完了、Pico/Host/7355をリセットしないことを限定CDC受入条件とする。各回TEST_LOGGER/TEST_LOG_DROP、SD/drop、応答原文、要求とHOST A/T/Rの相関を照合し、timeout/AMBIGUOUS、欠落/重複、ログ異常、drop、切断またはリセットが1件でもあれば不合格・停止、再送しない。設定レンジ値は比較ゲートにしない。基準は[耐久受入計画](USB_Host_Reset_Study_20261121/CDC_Endurance_Acceptance_20261124_Rev0.md)。実機400セットは未実施で、限定CDC受入以外の製品量産適合を示さない。







2026-11-23 QR→SS経路: QR独立11項目追加、全527件成功（14.035秒）。異なる2件目で値を置換しない、照会・ID・試行・消費のgate、timeout／HOST/PIO異常、UART例外・ambiguousでの消費とDATA/INFO失効、明示D5読戻しを検証。実機T000022で同QR2連続→SS一回→D5全100文字比較を成功、UNIT以外不変。CSV80記録14列／親PC SHA一致、通信中SD書込み0。[実機結果と全ログ](QR_Hardware_Integration_20261123_01/SS_Write_Readback_Result_20261123_Rev0.md)。







2026-11-23 QR修正版の実機限定確認: 全516回帰成功のqr-fixed-20261123.1を配置・独立verify。Run_07でRST後のboot／個体／版一致、QR実原文35文字5件全一致、REV A1.／号機000001保持、85レコード連続／drop0／解析エラー0を確認。配線復帰直後の0byte原因、cold-start保証、正式ATE／SSは未受入。[実測と証跡](QR_Hardware_Integration_20261123_01/Write_Read_Test_Result_20261123_Rev0.md)。







2026-11-23 実QR REVピリオド: 提示原文`US250A-CGXE-009491-101A1.2601000001`のC HID再生・PC分解、別REV、REV欄以外のピリオド拒否と次読取復帰を検証。35文字／数字欄／先頭ゼロを維持。全515件成功後、新FW版ログと実原文の組合せ検証を追加。実機修正前のRun_03はHID388件・文字復元error07であり読取成功に数えない。[仕様](QR_Hardware_Integration_20261123_01/Revision_Period_Spec_20261123_Rev0.md)。







2026-11-23可変型式・REV対応後: 全511件成功（21.091秒）。正常サンプル10件と、サンプル番号を製品受付ホワイトリストにしない回帰も含む。[ログ](QR_Hardware_Integration_20261123_01/Variable_Fields_Host_Mock_Rev1.log)。







2026-11-23 QR可変値仕様への訂正: 型式／品目コード／REVを固定せず受け付け、構造35文字・年週数字4桁・号機数字6桁を確認。000001～000010の10サンプル全件と、範囲外番号も製品許可番号として排除しないことを追加検証。[仕様と回帰](QR_Hardware_Integration_20261123_01/Label_Definition_20261123_Rev1.md)。







2026-11-23 NF55802-G_03 QR profile回帰: 固定8/14文字の全文字照合、可変REV/年週/SN、数字欄・先頭ゼロ・旧汎用decoderを検証し、全509件成功（23.879秒）。実QR入力は未採取、可変欄実値の全文字期待値は未指定。[根拠と検証](QR_Hardware_Integration_20261123_01/Label_Definition_20261123_Rev0.md)。







2026-11-23 ADC/QR追加後の最終回帰は全503件成功（18.692秒）。TEST_STARTによる製品Cache全失効を追加検証し、QR途中接続・個体・gap/drop・CRLF・原文比較も確認。ADC実機は2試行4取得・Query無追加機器送信・旧ID失効を確認、最終assertの誤条件は別回収記録へ分離。CSV2本は親COM6復帰後に読戻し、QR実入力は結合後。[記録](ADC_Acquisition_20261123_01/Result_Rev0.md)。







2026-11-23 ADC取得/照会: adapter/core15件、実C HOST/親の追加6件を含め全497件成功（16.409秒）。数値OL/演算エラー、DCV単位、指数換算、単一総期限、取消/試行失効、3対象×A/B、Cache Query無送信、NF送信0を確認。実機受入は別記録。[仕様とログ](ADC_Acquisition_20261123_01/ADC_Acquisition_Spec_Rev0.md)。







2026-11-23 次段階: .23.2実機で設定前後一致、単発READ10/10、READ/D1/SD/RTC50burst成功。HOST A/T/R各50をrequest/session照合、D1 Retry0、NF送信D1/ACKのみ、drop/Queue0、通信中SD write/flush試行0。CSV55,879byte／853記録／14列正常／実機SHA一致。本番コード変更なし、Unit再実行なし。[詳細](USB_Host_Reset_Study_20261121/Debug_20261123_01/Next_Step_Result_20261123_Rev0.md)。







2026-11-23 7355通信再開: 前回と同じ親runtime／HOST起動世代で実ATE INFO→READY→明示IDN一回。I/H/Qとi/h/A/T/Rを実raw照合し、32byte期待原文一致。NF送信試行0／Cache不変／frame error0。既存FAULT／連続測定等は別受入。コード変更なし、Unit再実行なし。[実機結果](USB_Host_Reset_Study_20261121/Debug_20261123_01/CDC_Resume_01/Result_Rev0.md)。







2026-11-23 RST実機限定成功: 親管理版とHOST .23.2を配置後、COM7の実ATE入口からINFO／通常RST一回／INFO。COM22でi/i/K/iを受動取得し、新HOST nonce・同一親nonce・Cache不変・NF送信試行0・frame error0を確認。USB NOT_READY条件の結果であり、READY／既存FAULTからの復帰・7355通信再開は未受入。[実機結果](USB_Host_Reset_Study_20261121/Debug_20261123_01/hil_result.json)。







2026-11-23 HOST側追加回帰: ACK前の再起動要求消費0回、ACK後1000巡回で消費1回、再起動までdue／BUSY保持をnative Cで確認。固定SDKのwatchdog再設定を毎巡回で呼ばない修正を含め全476件成功（19.505秒）。HOST候補.23.2のARM／実機結果は[継続記録](USB_Host_Reset_Study_20261121/Debug_20261123_01/Result_Rev0.md)へ記載。







2026-11-23 HOST側追加回帰: ACK前の再起動要求消費0回、ACK後1000巡回で消費1回、再起動までdue／BUSY保持をnative Cで確認。固定SDKのwatchdog再設定を毎巡回で呼ばない修正を含め全476件成功（19.505秒）。HOST候補.23.2のARM／実機結果は[継続記録](USB_Host_Reset_Study_20261121/Debug_20261123_01/Result_Rev0.md)へ記載。







2026-11-23 RST追加回帰: native C／親連携で新boot未確認時の通常要求拒否、RST_DONE後H/h再確立と明示IDN、既存親fault保持の3件を追加。修正前2件失敗、修正後Host Unit／Mock全475件成功。実機RST受入は未完了。[記録](USB_Host_Reset_Study_20261121/Debug_20261123_01/Result_Rev0.md)。







2026-11-23 HOST管理RST: 通常Qから分離したI/i/S/K管理kind、FAULT/USB未接続時照会、BUSY、ID・親/HOST nonce・challenge・連続request ID、重複/遅着/CRC不正、ACK全送出期限、ACK欠落時RESULT_UNKNOWN/fault保持をnative C Host + 親Mockで検証する。新nonce確認とREADY/7355応答確認を分離し、Cache/製品PASSを復元しない。NF55G/7355への管理本文送信なし。詳細は[HOST管理RST仕様](USB_Host_Reset_Study_20261121/Host_Reset_Management_Spec_20261123_Rev0.md)。







2026-11-22 ADC小数の実機確認要求: [試験計画Rev.0](ADC_Decimal_Hardware_Test_Plan_20261122_Rev0.md)を追加。3系統×2点、整数対照/小数/同一整数部の異なる小数/範囲内境界、内部観測、校正後測定、再投入後保持を分離。AD/AR rawを保存し、AR整数化だけで保存値を断定しない。先行デバッグ後に実施、現時点では未実施。







2026-11-22 CDC下位診断: 実機.22.2の初回IDNがTIMEOUT_RX0_T1_C0_XNONE|1となった。自動再送なし・fault保持。候補.22.3は受信関数の戻り後に対象bulk INのNAK/PID/転送状態を観測し、TIMEOUT Eだけへ追記する。vendor原典・転送制御・fault規則は変更しない。Host/Mock全467件成功（19.094秒）、ARMビルド確認中・実機未配置。[記録](Parent_Host_Integration_20261122_01/USB_Lower_Diagnostic_Rev0.md)。











2026-11-22 CDC期限比較: .22.1で50回共存成功（CSV853行/D1 50件/drop0/SHA一致）。500回の2秒期限試験は116成功後117回目TIMEOUT、10秒期限試験も72成功後73回目TIMEOUT。両条件でD1 Retry0・SD/RTC OK・drop0、USB_RX_XFER/TX_XFER通知なし。DMMは連続OFF/IMM/trigger1/sample1/delay0/DCV/error0を読取り確認済み。TIMEOUT受信長/TX完成/応答完成/末尾を記録する候補.22.2を準備、全465回帰成功、ARM build/ELF/UF2照合成功・未配置。[最新診断](Parent_Host_Integration_20261122_01/Timeout_Snapshot_Diagnostic_Rev0.md)。







2026-11-22 Scheduler修正後の実機共存再試験: 新Host nonce11F71FF28CE2AC1D/READYとIDN照合成功、親は再起動せず再開。29回目READでHost A/T→E=TIMEOUT|1となり停止（2秒の明示期限、Rなし）。D1はRetry0、SD/RTC OK、終了後もログdrop0/Queue0。親PIOエラーなし、X1 frame decode error0。SD排出飢餓とは別の未確定事象として記録し自動再送しない。CDC transfer失敗をTIMEOUTと区別する候補.22.1を準備、全464回帰・ARM/link・UF2/ELF照合成功、対象Hostへ退避/verify配置済み（通常配線復元・実機検証待ち）。 [記録](Parent_Host_Integration_20261122_01/Transfer_Error_Diagnostic_Rev0.md)。







2026-11-22 CDC/NF55G/SD共存修正: 実機でREAD+D1+ローカル照会の連続burst時にSDログdrop（21回目6件、終了後8件）を検出。最終ATE応答後の無条件returnにより次巡回までSDを延期し、次burstが先着するとLoggerが飢餓になる経路を回帰試験で再現（修正前drop688）。最終応答送出後は同じ巡回の既存has_work/通信busy判定へ進め、ATE待ち/未送出/受信中は優先、NF55G/外部通信中のSD禁止は維持。追加2件を含むHost Unit/Mock全461件成功（9.859秒）。修正版の実機配置・共存再試験を進行中。[受入記録](Parent_Host_Integration_20261122_01/Acceptance_Status_Rev1.md)。







2026-11-22 CDC受入継続: 可変長応答1000回・途中応答切断/遅着拒否・不正/正常ATE交互の回帰3件を追加、Host Unit/Mock全459件成功（17.130秒）。実機は親PIO停止を確認して接続解除/起動を実施したが、Host hがFAULTかつ旧boot nonceのままで起動成立未確認。RESET対象を確認するまで追加要求を停止。実機反復・送信中切断・旧応答境界等は未完了、Issue Open。[受入状況](Parent_Host_Integration_20261122_01/Acceptance_Status_Rev0.md)。







2026-11-22 引継ぎ実行: 親69f7d45962cfdfadの旧9848 byteを実機hash照合し、親全Flash 4 MB/Host全Flash 2 MBを退避・verify。親candidate 10012 byteを配置・再起動後SHA照合、Host BFCF2EDB84B0B37Fへ`.21.1`をload -vし通常起動。初回IDN成功後、idle USB-B抜線中は`LINK_NOT_READY|0`で拒否し、再接続後はRESETせず同じHost起動sessionでREADY/IDN成功（1回）。Host/Mock全456件成功。送信中切断・旧応答排除・Cache INVALID連携・長期/複合負荷は未受入、Issue Open継続。[実行結果](Parent_Host_Integration_20261122_01/Result_Rev0.md)。以下の未配置記述は各記録時点の履歴。







2026-11-21 リセット受入対象の訂正（未実施）: Hostキャッシュ/バッファ/通信管理状態を対象とし、状態クリア/Host再起動後の旧転送・callback・旧応答混入と誤再送防止を確認する案。機器本体RESETやSCPI初期化を追加しない。[現行Rev.2](USB_Host_Reset_Study_20261121/Host_Communication_State_Reset_Rev2.md)。







2026-11-21 Host監視/WDT/RESET受入案（未実施）: FAULT中管理受付、停止注入、正常待機時の誤発火防止、古い/不正RESET拒否、ACK欠落・新boot確認、7355遅延応答/QR途中HID排除、再起動上限、ATE/NF55G/SD共存を[設計検討Rev.1](USB_Host_Reset_Study_20261121/Host_Supervision_and_Software_Reset_Rev1.md)に整理。採用条件・期限は未確定、コード/実機変更なし。







2026-11-21 CDC unmount初期FW対策（Host/Mock・ARM build済み、実機受入未実施）: idle unmount後はHost faultを立てず、remountでline coding/DTR/RTS設定を再実行して同一Host sessionで次の明示要求を処理する。CDC未接続中のQは`LINK_NOT_READY|0`でUSB送信せず、親はfaultを立てず後続要求を受け付ける。USB TX開始後のunmountは`DISCONNECTED|1`でfault保持・自動再送禁止。回帰3件を追加しHost/Mock全456件成功。candidate `.21.1`はARM build/UF2 metadata確認済み、対象へ未配置。実機でidle/要求前/USB TX開始後の抜差し、遅延/残留応答、連続反復、ATE/NF55G/SD共存を確認し、古い応答の鮮度を評価する。親側Cache INVALID連携も統合確認対象。合格前は量産対応完了としない。







2026-11-21 量産USB-B接続/切断受入（FW変更後に実施）: 7355 USB-Bの新規接続/切断、7355電源の後投入、CDC設定完了待ち、連続抜差し、idle/要求中の切断と再接続を検証する。処理中切断はambiguous/Cache INVALIDとし再送禁止。旧応答・遅延callbackが新要求へ混入しないこと、READY/新IDN/必要状態確認前にREADしないこと、手動RESETなしの復帰または明確な復旧不能応答、ATE順序と他Host/NF55G/SD Timing維持を確認する。未実施、USB-RELAY-HOTPLUG-01 Open。







2026-11-20 Codex直接送受信: ユーザー固定入力/COM7解放後、AUTO単発-2.91185V、続けてRANG20指定-2.9118V、RANG200指定-2.912V、AUTO-2.91186Vを取得。全機器エラー0、各READ一回/再送なし、最終AUTO ON/COM7解放済み。CONFは20指定で199.9999V、200指定で1099.999V、AUTO測定後19.99999Vを原文保持し、選択境界の理由は未解決でIssue Open維持。 [測定比較](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Hardware_Deployment_Rev0/Runtime_01/Host_CDC_Buffer_Fix_01/Codex_Fixed_Range_Comparison_01/Result_Rev0.md)。







2026-11-20 .3実機で設定Query5種×12周（60件、機器応答総1035byte）と終了エラーQueryを成功。全周で原文/書式/長さ一致、CONFは正常なVOLT +1.999999E+01,+1.000000E-06、AUTO=1、エラー0。先行の応答崩れは今回再現せず、受信健全性を確認。固定20V切替/前面一致/測定は未実施でレンジIssue等はOpen維持。COM7解放済み。 [結果](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Hardware_Deployment_Rev0/Runtime_01/Host_CDC_Buffer_Fix_01/CONF_FIFO_Validation_01/Result_Rev0.md)。







2026-11-20 USB-RELAY-CDC-BUF-01（Open）: 提示CONF?が36byteの不正文字列に復号。固定SDK CDCのrx配列はTX macro確保64byte/初期化RX深さ256byteという不一致を確認し、実FIFOで隣接領域書換えを再現。Host側TX/RX256整合+ビルド時guardへ修正、新FW.3をビルド中。回帰3件追加し全453件成功。提示崩れの実機因果/20V問題は未確定でCloseしない。 [修正記録](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Hardware_Deployment_Rev0/Runtime_01/Host_CDC_Buffer_Fix_01/Result_Rev0.md)。







2026-11-20 .2実機試行10で親経由7355識別中継成功。ATEへOK:EXT_RX:32:HEXを返しADC Corp.,7355,246410099,  A02+CRLFを原文保持。Host入力線にHとQ一件を正常捕捉、再送/レンジ/READなし。試行9の起動00byte付き照合成功と合わせ同期修正の効果を確認。全受入/Issue Closeとはせず切断復帰/実負荷等は残る。シリアルモニターCOM7/57600 8N1を解放済み。 [解決記録](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Hardware_Deployment_Rev0/Runtime_01/Host_UART_Sync_Fix_01/Resolution_Rev0.md)。







2026-11-20 起動時UART不具合を実原文で再現し修正: Host GP1で00 00+正常H（計77byte）を取得。旧Cは一行として破棄しhなし。Host受信を@先頭から同期させ、CRC/長さ/session/重複/故障保持/再送禁止を維持。回帰4件を追加して全450件成功。FW .2をビルド中、実機未配置。電気的起源と実機因果の最終確認は残りIssueはOpen。 [修正記録](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Hardware_Deployment_Rev0/Runtime_01/Host_UART_Sync_Fix_01/Result_Rev0.md)。







2026-11-20 中継縦通し32テスト追加: 実C engine/codecをnative DLLへリンクしてATE→FixtureApp→親adapter→Host→逆経路を検証。各種CRC/長さ・192byte原文・全USB応答分割境界・USB奇数長分割・遅着/重複/再起動/timeout/clock wrap・FU禁止・ATE順序・試行BUSYを確認。公式v1.27.0 asm_pioでTX4+RX12=16命令を組立て、PIO FIFO/IRQリングも検証。全Host/Mock 446件成功。実波形/IRQ負荷/実USBは別途受入。 [リンク実装記録](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Result_Rev0.md)。







2026-11-20 確定中継契約の13テスト追加: EXT_QUERY/EXT_SENDの本文/終端/期限/上限、独立CRC計算との照合、CRC破損、CRCが正しくても不正なheader/lengthの拒否、全192byteのフレーム往復、モニター向けHEX応答とエラー文字列注入の拒否を検証。親/Host実UART・PIO/CDC接続は別途検証する。 [確定仕様 Rev.1](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Interface_Spec_Rev1.md)。







2026-11-20 中継コア19テスト追加: 実測IDNの全2分割境界、原文保持、200V CONFの無変形返却、応答有無、送受信callback逆転、timeout境界、部分送信、取消/切断、再確立/旧token、複数行、上限を検証。全Host Unit/Mock NF55G 401件成功（5.327秒）。実UART/CDC adapterとATE縦通しは未試験。 [実装記録](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Result_Rev0.md)。







2026-11-20 .5実機試行1: UART 1,756 byte、USB/CDC設定・IDN成功、引用符付き機能応答を受理。レンジ設定後のSCPI error=0だがCONF約200V、前面報告20V。READ前停止の動作を確認。測定受入は未完了。 [実機結果](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Handoff_20261120_Rev0/Runtime_v5_run01/Result_Rev0.md)。







2026-11-20 CDC応答検証追加: `tests/test_external_meter_scpi_validation.py`で実FWのCモジュールをnative実行し、00001/指数表記、20V CONF受理、実測200V CONF拒否、NaN/Inf/16進数/NUL/数値桁あふれ、部分・複数行、不正機能・分解能、既存19～21V境界を検証。全Host Unit/Mock 382件成功（10.344秒）。実機配置・READ・測定精度は未検証。ユーザー報告の前面20VとCONF約200Vとの相違を残す。[記録](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Handoff_20261120_Rev0/Result_Rev0.md)。







2026-11-19シャント換算テスト追加: 電流2系統×2点でmV→同値A、BATT_Vの両点でV保持、符号/指数/精度の保持、誤単位の拒否、元Cacheの保護、失効後の候補拒否を確認する。親Pico相当のFixtureApp＋Mock NF55Gで換算のみではAD送信なしも確認する。前回ログを保持し、追加後の全試験結果を`ADC_Calibration_Shunt_Host_Mock_20261119.log`へ保存する。







2026-11-19 外部測定器Host診断FW準備（当時未配置）: RP2350-USB-A専用のPIO USB CDC ACM Host FWを追加し、固定SDK 2.2.0でARM build/link成功。Host/Mock全375件は既存治具回帰であり、新Hostの機能確認ではない。以下の11-20追記で配置状態を更新。







2026-11-20 外部測定器Host診断FW配置・UART/USB Host確認: WAVESHARE-30274対象serial BFCF2EDB84B0B37FへUF2配置・Flash verify OK、全Flash退避済み。SH-U05A COM22、115200/8N1、flow controlなし、DTR/RTS OFF、送信なしの30秒採取で、ユーザー申告の試験前提確認後に7355 USB-BをUSB-A Hostへ固定接続し、PC USB-Cを外して外部電源を投入。raw `temp/meter_host_com22_capture_20261120_06.raw`は124 byte、SHA-256=`3c06c23cecb91cf7c58cb4e9ceac961dd9e1a95c50cb8c000e85477cc52f715a`。FW版/Chip IDと`USB_HOST_READY rhport=1 dplus=12 dminus=13`を受信したが、`USB_MOUNT`/`CDC_MOUNT`/`IDN_TX_ONCE`/IDN応答なし。FW・UART・PIO Host初期化は確認済み、7355列挙・CDC/IDNは未達。次回通電前に電源OFFでUSB-A–USB-Bケーブル経路と7355側USB interface設定を照合する。QueryはFWが認識後に一度だけ送信し、再送しない。







2026-11-20 7355 CDC/IDN再試験: USB-A–USB-Bケーブル経路と7355 BUS=CDCを確認後の試行で、USB/CDC mount、9600/8N1、DTR/RTS ON、`*IDN?`一回送信とCRLF終端応答を確認。raw `temp/meter_host_com22_capture_20261120_07.raw`は436 byte、SHA-256=`cac1ab22e6655a323671938428ce66037773c6bd3cc140867f9c394445f5222b`。実測IDN=`ADC Corp.,7355,246410099,  A02`。過去資料の`246410072 / A01`は別個体の参照値であり、ユーザー確認により差は想定内。通信確認は成立。測定試験は前面LANG=SCPIと既知の低電圧DC入力・V/COM接続を確認後、試験用FWを準備して実施する。







2026-11-20 単発DCV測定FW初回/再試験: `.1`は対象chipid `0xbfcf2edb84b0b37f`へ配置・Flash verify OK。raw #08（1171 byte、SHA-256=`be7b8158d54450fa3cc6a43c842bef7c30599568583a388ff93f4aaa78b619c1`）で引用符付き`"VOLT:DC"`を誤拒否、READ未送信。`.2`を再配置・verify後のraw #09（1969 byte、SHA-256=`19eaccdde561ccc6ccc78f0d008e8c29fe5736df2023c66442c6258fe88f43b6`）では`:TRIG:COUN?`の`00001`を文字列不一致として停止、READ未送信。`:CONF?`応答は`VOLT +1.999999E+02,+1.000000E-05`で約200Vに見え、指定20Vとの相違は未解決。前面表示の確認が必要。`.3`は配置済みだが未実行・外部電源OFF。`.4`は`:CONF?`のfull-scale値が19～21V以外ならREAD前停止するゲート付きでbuild/hash検証済み、未配置。約0.2V DC・無負荷、BUS=CDC、LANG=SCPI、V/COM接続済み、初期設定記録済みとのユーザー確認あり。測定値はまだない。測定精度・PASS判定は行わない。







2026-11-19 ADC測定Cache基盤: `tests/test_calibration_measurement.py`に、3系統×A/Bの保持、原文/数値桁/単位の保持、再取得失敗時の旧値破棄、遅着・重複・別点/試行の拒否、不正数値、コピー保護、使用Cache破棄を追加。Mock NF55G付きFixtureAppでATEのTEST_START/再START/TEST_END、BUSY拒否時の保持とNF55G無送信も確認する。正式DMM取得/Cache照会/AD送信、換算とCDC実機試験は未実装/未実行。[範囲・結果ログ](ADC_Calibration_Development_20261119.md)。







2026-11-16 DMMのATE指定ASCII中継の試験要件（未実装・未実行）: 宛先分離（治具/DMMのIDNを混同しない）、SCPI本文の引用符/空白/カンマ等の保持、設定送信完了とQuery完了の区別、終端の二重付加防止、分割/過長/timeout/切断/遅着の要求分離、任意ASCII応答と明示測定Cacheの採用分離（OPCの1を測定値にしない）、QR同時動作とATE/NF55G優先を対象とする。[分担とデバッグ工程](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/DMM_ATE_ASCII_Control_Debug_Plan_20261116_Rev0.md)。正式API/上限/期限等の設計後にHost/Mock/実機で具体化する。







2026-11-14 DMM/QR取得Cache書込みの追加試験要件（未実装・未実行）: 取得だけではNF55G送信なし、ATE確認後の明示指令で確認したCache値だけを付加、書込み中の再取得なし、欠落/INVALID/対象・試行・取得不一致は無送信エラー、確認後の別取得・遅着による値差替え拒否、数値直接指定方式は事前取得なしで利用可、をHost/Mock/実機の対象とする。書込み完了後の再書込み拒否、TEST_ENDで未使用分も破棄、終了後の遅着・次試行でCache復活なし、ambiguous時INVALID、履歴ログ保持も確認する。正式ID/API・追加期限・完了単位/明示拒否時処理は詳細設計で具体化。[確定要件](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Acquired_Value_Write_Requirement_Rev0.md)。







2026-11-14 7355 CDC次回試験の準備（未実行）: RP2350-USB-A→7355 USB-B構成を対象に、PC成功条件とメーカーSCPIコマンドを[CDC設定・電圧初回試験手順](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/CDC_Settings_Voltage_Quick_Test_Rev0.md)へ集約。BUS/LANG確認後、IDN→DC20V単発→200V固定→AUTOを順次確認する。設定とQuery応答を交互に処理し、原文・前面表示・既知入力を記録する。Host実機適合・測定は未実行、既存NF55G試験と合否契約は変更しない。







2026-11-11 D1～D5時間測定: D1／D2／D3／D5各10回の通常ATE取得はすべてOK・再送0、ACK後完全応答平均14.0／22.0／18.6／58.9ms、最大15／23／34／74ms。D4は再送なしのRAM観測で10回、平均116.0ms・最大133ms、全回で現行100ms超過。D4通常Transaction成功とは区別し、Cache非採用・製品用T2／ソース変更なし。全50標本・102フレームBCC、CSV hash・14列と別計算一致、破棄0・通常待受復帰済み。長時間・全動作状態・原因の確定は未実施。[測定結果と方式](Spec_Review_20261111/D1_D5_Timing_20261111_112941/Timing_Result_Rev0.md)。







2026-11-11 D0 T2=300ms実機追記: configのみ配置・hash確認後、S1.13／PS_ON=1／BATT_ON=0でD0正常系10回がOK、ACK後完全応答180～182ms、再送0。DATA327文字、CSV全14列・BCC・SD／PC hash一致、破棄0、通常待受復帰済み。実機の境界・EB競合・異常系と量産全条件は未確認。下記のD0未配置記述は実装時点の履歴。[実機結果](Spec_Review_20261111/Hardware_D0_T2_300ms_Result_20261111.md)。







## 2026-11-11 D0 T2の300ms化







ユーザー指定によりD0のT2だけ通信r2事前確認版p.17／28の300msを採用。tests/test_read_cache_integration.pyの送信契約を300msへ更新し、3件の境界・異常系テストを追加した。







- 有効ACKを7ms遅延させ、ACK後299／300msの完全D0応答を再送なしで受理し、DATAのみVALIDにする。



- 初回無応答後の最終試行でACK後301msとなる応答は採用せず、RESP_TIMEOUT、command retry=1、response retry=0、ambiguous=True。旧DATAは復元せず、Queryから追加送信しない。



- ACK後250msのEBを独立ACKし、元の300ms期限を延長しない。再送を含む仮想時計602msで最終RESP_TIMEOUTとし、STATUS／INFOへ昇格しない。







関連29件成功、全Host／Mock287件成功（4.797秒）。Mockのフレームは仮想時刻にまとめて到着するため、実UARTの送出時間・受信処理負荷の保証ではない。Pico配置と実機Timingは未実施。詳細は[変更・検証記録](Spec_Review_20261111/D0_T2_300ms_Implementation_20261111.md)を参照。







## 2026-11-11 再TEST_STARTの試行分離







Host／Mock284件成功（従来273件＋再START関連11件）。tests/test_trial_restart.pyで、同一秒3試行の実ファイル分離、QR／S/N非継承、前試行の部分QR受信破棄、全Cache失効、SC→D0→Query→10秒→再START、再START時のNF55G無送信、通信中・drain中・close guardの延期、SDなし／close異常時の履歴、CONT競合拒否、8件RAM履歴上限、再mount後の採番、旧／新形式のBANK容量集計・循環対象を確認する。既存QR命名テストの期待値は試行ID付きへ更新し、同名rename衝突で原本と新規ログの保持を継続検証する。







修正版の実機配置は未実施。実機では修正版配置hashを照合し、既存のSC→DATA_REFRESH→Query→10秒→再STARTと3回連続STARTを確認する。期待値は再START=OK、別CSV、旧DATA Query=ERR:CACHE_INVALID。新DATAはATEの明示Refresh後に取得する。保存異常・QR実入力・通信TimingはHost結果だけで合格としない。SSは今回対象外。[実装記録](Test_Interruption_20261111/Implementation_20261111.md)。







2026-11-10 SL通常値実機結果: LIFE_SET_123→D0 RAW07B／12.3％、元値RAW000を明示書戻し→D0 RAW000／0.0％。SL2回は正常応答DATA0文字・46ms・cmd/rsp retry0。各SL後のDATA無効化と明示Refresh、STATUS／INFO維持を確認。OFF期間は元に戻らない実測を記録。CSV91行14列・SD/PC SHA-256一致、終了時自己診断正常・drop0。通常値1点のみ、範囲外・保持・外部動作は未確認。直下の未送信記述は準備時点の履歴。[SL実機記録](Life_Set_Hardware_Test_20261110.md)。







2026-11-10 SL実機準備: Host／Mock273件再確認成功（2.496秒）。COM6へSL用3ファイルを配置、24ソースcompile・hash一致。COM20でD0元値RAW000／BATT_DEG_TOTAL?=0.0とOFF期間を退避し、CSVのSD/PC SHA-256一致を確認。SL自体は物理接続条件の確認待ちで未送信。通常値・復元の合格とは扱わない。[SL準備記録](Life_Set_Hardware_Test_20261110.md)。







2026-11-10追加試験計画（未実施）: QR／7355共通USB下位RP2350-USB-Cの電源・UART単体、QR完全一致、7355単体取得、USBハブ共存、治具PIO双方向UART、ATE／NF55G／Logger併用、取得と書込みの工程分離を順に確認する。遅延応答・重複・取消・切断・再起動・overflow・旧値不採用を含める。[開発準備資料](USB_Host_SubMCU_Integration_Plan_20261110.md)の§7に準備物・確認点・証跡を記載。正式通信仕様確定後にCode／Testを追加し、既存Host／Mock合格を新構成の実機合格に転用しない。







通信仕様基準: `reference/RW11用電源通信仕様書r1.pdf`（GVT-284454-001-00、初版 2026/9/4）。基準切替日: 2026-09-07。D6は過去比較用。未確定事項・暫定値は引き続きOpen Issuesに従う。 ただしD0のT2のみ、2026-11-11ユーザー指定により通信r2事前確認版p.17／28の300msを採用。r2の他項目は一括採用しない。



Revision: Rev.1-draft







## Goal







2026-11-10 ATE終端変更: CR／LF／CRLF各終端でD0要求が1回だけ実行されること、定期CR単独で応答・受信待ち状態が残らず次の要求が正常なこと、分割CRLF・空行混在・Queue上限・ASCII／FRAME／長さ異常から各終端で復帰することをHost／Mockで確認する。当時の応答はCRLF。2026-11-13以降は下記の応答終端設定（既定CR）を適用する。



Before real NF55G connection, verify parser, protocol, decoder, cache, command integration and safety rules on host PC.







## Test levels



T0 Parser



T1 Frame/BCC



T2 Protocol state machine



T3 Decoder



T4 Cache



T5 Command integration



T6 Mock NF55G end-to-end



T7 Safety



T8 Pico hardware



T9 Real NF55G HIL







T0-T7 must pass before HIL.







## Current execution boundary as of 2026-09-07



Desktop Codex has completed the currently available pre-NF55G checks:



- Host T0-T7 baseline: 91 tests OK.



- Pico 2 RTC REPL HIL: DS3231 I2C0 GP20/GP21 address `0x68`, check/read OK.



- Pico 2 SD REPL HIL: mount, CSV write/readback, logger queue path, 2000-record load, card removal detection, and reinsert recovery OK.



- Pico 2 RS232C 2ch REPL HIL: CH0 GP0/GP1 115200 bps 8N1 loopback OK; CH1 GP4/GP5 38400 bps 8E1 loopback OK; 100-frame stress OK.



- Host-testable hardware/transport skeletons are present for ATE UART, NF55G UART, diagnostics, parser routing, and bootstrap.







VSC+Codex must continue from this boundary:



- Re-run host T0-T7 baseline after `git pull`.



- Decide final firmware placement/build/flash path.



- Re-run RTC/SD/UART checks through final fixture firmware, not only REPL HIL scripts.



- Keep Real NF55G disconnected until final firmware smoke and safety checklist are reviewed.







## T8 hardware pre-check



- Confirm ADA-5703 PiCowbell GP4/GP5 are physically isolated before starting final fixture debug.



- GP4/GP5 must be dedicated to Pico-2CH-RS232 NF55G UART1. Disabling the PiCowbell RTC in software is not sufficient.



- Confirm ADA-5703 SD operation uses only GP16=MISO, GP17=CS, GP18=SCK, GP19=MOSI after GP4/GP5 isolation.



- Reference: `docs/Open_Issues.md` HW-01.







## r1に基づくOFF期間データの実機確認







- r1 §13.5.1に従い、PS_OFF期間中のOFF期間データ更新を確認する。PS_ON中も継続更新されることを前提にしない。



- D0内OFF_PERIODとD2の対応を、取得時刻差を考慮して確認する。個別Queryでは自動Refreshしない。



- GET DATA2後のSET LIFEによるBATT_DEG以外のクリアと、途中のAC OFF/PS_OFFによる例外、バッテリ異常ではクリアされない条件を実NF55Gで確認する。



- これは製品側挙動のHIL確認項目。既存Host/Mockの合格を代替証拠にしない。FU禁止および既存の実機接続Gateは維持する。







## Required tests



### Runtime integration (2026-09-10)







`tests/test_runtime_integration.py` adds 31 tests; total Host/Mock count is 136.



Coverage: Pico-style ticks wrap, deadline edges, EB during ACK/response/retry/idle,



bounded buffers, UART errors/short writes, CRLF ATE receive/partial transmit,



SD scheduling/deferred flush/fault recovery, RTC CSV names and filesystem readback.



See `Runtime_Integration.md` for evidence and remaining real timing/SD HIL requirements.







### D0/D1/D5 common command path (2026-11-07)







`tests/test_read_cache_integration.py` covers the Host/Mock path through FixtureApp,



parser, dispatcher, protocol, decoder, and cache:



- D0/D1/D5 command IDs, empty DATA, D0=300ms/327 chars（2026-11-11改訂）, D1=100ms/15 chars, and D5=100ms/100 chars.



- D0 decoder validates TIME as ASCII HEX, keeps embedded STATUS/INFO raw-only, and populates only DATA Cache.



- All 43 DATA, 37 STATUS, and 26 INFO queries read cache without additional NF55G transmission.



- D0 protocol/decode failure leaves DATA INVALID; OI-03 product-side CHARGE_END behavior remains unresolved and is not emulated by Host code.



- All 37 STATUS and 26 INFO queries; flags 0/1, decimal values, leading-zero text.



- Invalidation before transmission; no invalid-query TX or automatic Refresh.



- No unrelated cache updates; missing hardware invalidates the requested target.



- Payload rejection without cache mutation/transmission; reserved fields remain unsupported.



- Decode failure/partial dictionary, NAK, timeout, BCC, wrong CMD/length, HWE, UART OSError.



- Response retry recovery with plain NAK and separate retry counters.



- Control invalidation followed by invalid Query; FW_UPDATE still has no NF55G TX.







Host/Mock total: 105 tests pass (14 added). This does not complete EB, scheduler,



Pico clock, SD integration, or final-firmware HIL gates.







### D2_REFRESH read path (2026-11-07)







`tests/test_read_cache_integration.py` covers the D2 path through FixtureApp,



dispatcher, protocol, decoder, and cache:



- D2 command ID, empty DATA, T2=100ms, exact 30-character response.



- D2 Cache invalidation before transmit and validation only after complete Decode.



- Successful D2 invalidates DATA per Cache_Master; unrelated STATUS/INFO remain unchanged.



- Ambiguous and malformed-response paths leave D2 INVALID and invalidate DATA when the D2 transaction may have completed.



- No D2 ATE individual-Query command is defined or inferred by this implementation.







Product HIL must execute D2 only through the supported `D2_REFRESH` entry after



the tested firmware is deployed. r1 says OFF_PERIOD is updated during PS_OFF;



compare against D0 only with acquisition-time separation recorded and OI-03



resolved by the responsible design authority. Pico does not judge returned



values or product PASS/FAIL.







### D3_REFRESH and D4_MAINT_READ







`tests/test_read_cache_integration.py` covers the documented D3/D4 read routes:



- D3 command, empty DATA, T2=200ms, exact 21-character response; D4 command, empty DATA, T2=100ms, exact 212-character response.



- ATE parser/dispatcher routing, target Cache invalidation before transaction, full Decode before validation, and DATA invalidation on success.



- Decode failure leaves the target Cache INVALID; ambiguous transaction failure leaves both the target and DATA Cache INVALID.



- No individual D3/D4 Query names are defined or inferred. These reads have LIFE_CALC/AC_FAIL_COUNT clear side effects and must only be issued explicitly.







Pico deployment and product HIL remain required. Protocol success does not confirm



product behavior or test PASS/FAIL.







### CLOCK_SYNC and TIME numeric encoding (2026-11-07)







Host/Mock tests cover decimal ATE datetime to six ASCII HEX SC fields, invalid



input with no transmission, zero-length SC response, ambiguous invalidation,



and D0/D4 TIME field conversion back to decimal. Hardware SC/D2 and time



retention remain unverified. SC can affect AC OFF time calculations; select



the test time with the operator and do not infer acceptance from the Pico RTC.







### Protocol



- normal ACK/response/ACK



- NAK30-36 then one command retry recovery



- second NAK final error



- ACK timeout recovery/final



- response timeout recovery/final



- response BCC NG -> Pico plain NAK -> NF55 response retry



- command retry count independent from response retry count



- CME/PME/SQE/HWE/MCM/FUE



- wrong STX/CMD/length/ETX/BCC



- partial frame



- EB while idle



- EB while waiting response without resetting T2 deadline







### Decoder



- D0 327 chars



- D1 15



- D2 30



- D3 21



- D4 212



- D5 100



- BC 30



- AR 140



- EL/OL 82



- FD 64 ASCII HEX



- signed values



- scale mV->V, mA->A, 0.1h, 0.1%







### Cache



- power-on invalid



- refresh start invalid



- success valid



- failure invalid



- invalid query does not transmit NF55G



- D0 does not update STATUS or INFO



- control invalidation matrix



- ambiguous invalidation







### Safety



- FW_UPDATE -> ERR:FU_DISABLED and NF55 TX count 0



- no automatic D0/D1 after control command



- Pico never converts product state to PASS/FAIL



- logger does not block protocol







### SD real-hardware debug



Run as a separate debug/HIL check after SD hardware arrives. Do not treat host



`MemorySDSink` tests as completion of these items.



- Mount



- CSV creation



- Write



- Flush



- Close



- Continuous logging



- Card removal



- Write error



- Reinitialization







NF55 RAWの`raw_ascii`はRAM Queueの書出し時に生成する。ASCII印字可能文字、



制御文字・非ASCII、バックスラッシュ、CSVのカンマ・引用符、および変換後に



通信がbusyになった場合の書込み待避をHost/Mockで検証する。`raw_hex`は変更しない。







Current SD status:



- PASS: mount, CSV creation, write, flush, close, continuous/logger queue logging, 2000-record load, card removal detection, reinsert/remount recovery.



- INCONCLUSIVE: forced write-error through an already-open MicroPython file did not surface a logger-visible error.



- VSC+Codex remaining item: define a lower-level write-error fault-injection method and verify SD reinitialization after confirmed write error.







### RTC real-hardware debug



- I2C scan on I2C0 GP20/GP21.



- DS3231 check/read.



- DS3231 set/readback.



- Backup battery retention after power cycle.



- Re-run after final firmware image/stack changes.







Current RTC status:



- PASS: I2C scan `0x68`, read/write, OSF clear, one power-cycle backup retention check, and 2026-09-07 readback.



- VSC+Codex remaining item: final firmware image rerun; do not close OI-13 without human confirmation.







### UART / RS232C 2ch real-hardware debug



- ATE UART0 / CH0 init: GP0=TX, GP1=RX, 57600 bps, 8N1.



- UART1 / CH1 init: GP4=TX, GP5=RX, 38400 bps, 8E1.



- RS232C-side TX/RX loopback for CH0.



- RS232C-side TX/RX loopback for CH1.



- Channel independence / crosstalk check.



- Multi-frame stress check.



- Re-run after final firmware image/stack changes or UART baud changes. The historical CH0 loopback at 115200 bps does not verify the new 57600 bps setting.







Current UART status:



- PASS: CH0 and CH1 REPL HIL loopback, 256-byte pattern, no crosstalk, 100-frame stress.



- LIMIT OBSERVED: 512-byte single-write REPL HIL attempt was partially received; treat as a MicroPython/UART buffering limit observation and keep production protocol handling byte/packet oriented.



- VSC+Codex remaining item: final firmware transport/scheduler rerun.







## T9 Real NF55G HIL entry gate



Do not connect or command a real NF55G until all are true:



- Desktop Codex changes are committed/pushed and VSC+Codex worktree is clean after pull.



- Host T0-T7 baseline passes in VSC+Codex.



- Final firmware image/build path is selected and recorded.



- RTC/SD/UART smoke passes through final firmware.



- ADA-5703 GP4/GP5 final physical isolation method and inspection record are documented for HW-01.



- Real NF55G HIL checklist separates read-only smoke from control command testing.



- `FW_UPDATE` / `FU` blocking path is verified before any NF55G control command sequence.







## Mock NF55G



Provide:



- MockUART



- FakeClock



- ResponseFactory



- Scenario engine



- stateful NF55 simulation for integration tests







Mock is a Pico test peer, not the authoritative product specification.











## 2026-09-10: Chat CMD0 diagnostic handoff validated







Corrected pre-mount diagnostic contamination: preserve first baseline mount failure, then probe only an unmounted CMD0 failure, without auto-remount. Bounded repeated-CMD0 method; actual regression tests replace synthetic assertions. Host/Mock 143 passed; Pico warm CMD0 10/10 idle responses, SD remount and existing 65-line CSV readback passed. Temporary diagnostic boot deployed for cold-power evidence; root cause unresolved. See [handoff validation](SD_CMD0_Chat_Handoff_Validation.md).











## 2026-09-10: Verification-method handoff







Updated verify_sd_diagnostics.py to execute diagnostic regressions; aligned instructions to current 400 kHz baseline. Added simulated SPI constructor/command coverage for idle clocks, exact CMD0 frame, error preservation and timeout. Diagnostic 5 passed; full Host/Mock 144 passed. No Pico/runtime changes; see [verification handoff](SD_CMD0_Chat_Handoff_Validation.md).











## 2026-09-10: RETRY_ONLY comparison prepared







Temporary diagnostic entry retains the SDCard object whose constructor failed,



via ObservedSDCard, and records the original mount error before follow-up.



PROBE_MODE=RETRY_ONLY issues one CMD0 on that same object/SPI: no SPI constructor



or init, no additional 128-clock train and no explicit retry delay. Ordinary



cmd() CS transitions and post-response FF clocks remain; "no extra clocks" does



not mean zero clocks between commands. SPI is deinitialized only after the probe.



CASE remains CMD0_NO_PRE_FF to keep the preceding trial's command bytes unchanged.



The baseline of this comparison is that preceding trial, not the original driver.







If first mount succeeds or no retained object exists, probing is skipped. No



automatic remount follows a failure. First evidence is not overwritten by a



successful follow-up. All additional probing is diagnostic, not production retry.







Host/Mock: 146 passed. New checks enforce retained-object reuse, exactly one



attempt, zero requested delay and no fallback reconstruction when object missing.



Pico warm test injected a software CMD0 error after a real 0x01 reply, confirmed



constructor-failure object retention, then obtained 0x01 from one same-SPI retry.



SD remount and existing 65-line CSV readback passed. This injected failure is NOT



a reproduced cold-power failure and does not establish a fix.



Evidence: temp/pico_retry_only_warm_injection.log; reproducible script:



scripts/pico_cmd0_retry_only_smoke.py. Warm boot evidence:



temp/pico_retry_only_warm_boot.log.







Pico /main.py and /sd_cmd0_probe.py contain the updated diagnostic module.



The next operator power-cycle must be captured before host reset/reinit; inspect



startup_sd_diagnostic and REPL global diagnostic_report, including probe_mode,



mode, attempts and results. Cold result pending; root cause remains unresolved.











## 2026-09-10: CLOCKS_ONLY comparison prepared







PROBE_MODE=CLOCKS_ONLY retains the failed card/SPI, drives CS High and writes



16 FF bytes (128 clocks), then sends one CMD0 with zero explicit delay. No SPI



constructor/init occurs before that retry; deinit is cleanup after the result.



CASE remains CMD0_NO_PRE_FF, matching RETRY_ONLY. Report includes mode, attempts,



delay_ms and extra_idle_bytes=16. First failure is retained without automatic remount.







Host/Mock: 147 passed. New test verifies CS High during all 16 writes, same SPI,



no reconstruction factory, then exactly one retry and cleanup. The warm Pico



smoke uses injected failure; cold-power evidence still requires a physical cycle.



Evidence paths: temp/pico_clocks_only_warm_injection.log and



temp/pico_clocks_only_warm_boot.log. No permanent workaround has been selected.







## QR機能の受入観点（2026-09-18、仕様確定後に実装）



以下は将来の試験要求であり、既存テストの合格はQR機能の動作確認を意味しない。



- ATEの読取開始前には読取結果を新しい有効Cacheとして取り込まない。



- Pico専用読取開始とQR受信ではNF55Gへの送信が発生せず、読取完了後にCacheを利用できる。



- 後続の明示ATE指示により、確定したフィールド/コマンド対応でNF55Gへ書き込む。FUは送信しない。



- ログ名が確定したQR Cacheと対応し、別製品の情報を再利用しない。



- timeout、不正/部分受信、再読取、製品交換、未読時のログ開始、ファイル名重複の試験はOI-14/OI-23の回答に基づいて具体化する。



- Host Unit/Mock NF55Gに加え、実リーダ・USBホスト・PicoによるHILを実施する。







### 工程別の追加受入観点（未実装）



- 読取後に原文を取得でき、解析後に版数・製造年・製造週・製造号機等をATEへ返せる。



- 桁数・文字種・範囲の各不正を検出し、部分解析値をVALIDにせず、不正値を書込みに使用しない。



- QR_SCAN/QR_GET/QR_PARSE/QR_DATAだけではNF55G書込みが発生しない。



- 有効な解析値の変換結果が確定したNF55G書込み形式に一致する。



- 必要時の明示READと照合が一致/不一致を正しく扱い、自動Refreshも製品PASS/FAIL判定も行わない。



- QR原文・解析値・書込み結果をCSVから追跡でき、各工程異常が確定したエラーコードでATEに返る。



- 再実行・製品交換時に古い解析値や読出し値が混入しない。ログ待ちでNF55G通信Timingを阻害しない。



具体的な試験データと期待値はOI-23の確定後にCodeと同時追加する。







### QRフィールド長の受入観点（2026-09-18追加、未実装）



- 品名8桁、品目コード14桁、REV3桁、製造年2桁、製造週2桁、製造号機6桁を桁数検証の基準とする。項目合計35桁を、区切り・終端を含む受信文字列全長とはみなさない。



- レイアウト確定後、各フィールドの規定長と1桁不足/超過を検証する。規定長のみでは文字種・範囲を含む全体の妥当性合格としない。



- 文字種、切出し位置、空白埋め、文字コードは未確定のため、推測した実行テストやパーサを追加しない。







### QR CacheとSSの連携（詳細確定後に実装）



保存Cache名とフィールド対応の決定後、ATEの明示指示によりQR解析値がSS DATAへ正しく変換されること、読取だけではSSが送信されないこと、SS後の既存DATA/INFO無効化規則が維持されることを検証する。







### SS書込み項目の受入観点（詳細確定後に実装）



- UNIT/ADU/BBUのREV・LOT・SERIALの9項目について確定した値の取得元・変換・配置を検証する。



- QR REV3桁からUNIT_REV4桁への変換は人間が確認した規則で検証し、未確定の末尾文字やゼロ値を補完しない。



- 画面のGET値を既定書込値としない。FW_REVISIONを今回のQR書込み対象に含めない。







- 生産LOT・生産年月・S/N情報の書込み対象範囲がUNIT_REV～BBU_SRLの9項目であることを確認する。製造週と生産月の関係は未確定のため、週から月への推測変換を試験期待値にしない。







### FW_REVISION照合（詳細確定後に実装）



- 明示INFO_REFRESH後のFW_REV?読出し値をFW書き込み仕様書のREVSIONと比較し、確定した比較規則で一致/不一致を検証する。



- 比較元仕様書・版・期待値と照合担当は未確定。表示例S1.10を期待値として固定しない。



- FW_REVISION照合によるSS書込み・FU送信・Queryからの自動Refreshを行わない。Cache INVALID時の既存エラーとRefresh失敗を扱い、古い値で照合成功としない。







- QRのREVを製品REVとしてUNIT_REVへ対応させ、FW_REVISIONの期待値として使用しないことを検証する。3桁から4桁への格納方法は未確定のため推測しない。







## 2026-09-26 QR単独試作のHost検証



tests/test_qr_reader.pyで固定位置・先頭ゼロ、全分割境界、開始前/2件目破棄、超過/不足/文字種異常、CRLF不正、期限切れ、再開始INVALID、busy/cancel/Query、FU禁止とハイフン方針を検証する。



上記の「文字種・切出し位置未確定」は当時の記録。今回ユーザー指定で順序/35文字/英数字とハイフンが確定し、この範囲の試作を許可された。実機試験の合格とは別。







2026-09-26: PIOリングwrap、満杯時の破棄、フレーム異常時の破棄をHostで3件追加し全159件合格。COM14でPIO初期化・待機Highを確認。実際のHID QR→ATE受付→REPL表示は未確認。







2026-09-26 QR試験: ATE応答後のbytearray item deletion TypeErrorをスライス再代入で修正。Host159件合格、Pico実機上のMockポートでrun()の2byte分割応答完了を確認。ATE_PARTIAL_TX_PICO_OK。光学QR読取の成功とは別。







## USBキーボード入力のPico受信確認



COM14実測: QR_TEST READING → QR_TEST ERROR QR_LENGTH。QR_DIAG scan_bytes 4 raw_len 3 wire b'ABC\n'、QR_RX_TOTAL 4。通常USBキーボードからABC+Enterを受信し、ホストTX1→GP9 PIOの9600bps/8N1経路とLF終端検出を確認。QR_LENGTHは35文字要件に対し3文字だったための期待どおりの形式エラー。L-46Xの認識/実QR35文字読取の成功は未確認。







## QR再試験成功（COM14実測）



ATE開始後、QR_TEST READING → QR_TEST READYを確認。



原文: US250A-CGXE-009491-10101A2623000001



受信36byte = 本文35文字 + LF。QR_DIAG scan_bytes 36 raw_len 35。



分解値: 品名=US250A-C、品目コード=GXE-009491-101、製品REV=01A、製造年=26、製造週=23、製造号機=000001。



一時RAM CacheのREADYとREPL表示を確認。前回のドットを含む入力はQR_CHARで拒否され、今回の入力ではドットなしで正常完了した。入力が変わった理由は未確認で、許可文字規則は変更していない。



確認範囲はATE受付→QR経路からの受信→形式検証/分割→一時Cache/REPL表示。SS送信・CSV記録・量産Timing・全入力パターンを含むHIL完了ではない。L-46X認識が改善した要因は未特定のまま。







2026-09-26 HOST TX0診断: Host/Mock全161件合格、git diff --check合格（既存ファイルの改行警告のみ）。COM14への転送は接続不可で未完了。serial.tools.list_portsではCOM10のみ列挙、COM14は認識されていない。診断受信開始・230400bps実受信・ログ比較は未実施。Pico USB再接続後に転送から再開する。







## SD抜き差し・終了後復帰（2026-11-09）







Host／Mock: SD未認識のTEST_START後もD1取得が成功し、試験中のSD_REINITがERR:BUSYとなること。抜去検出後に再挿入しても試験中に再認識・書込みを再開しないこと。TEST_END後のATE応答と待ち要求を優先して1回だけ復帰し、失敗時の周期再試行がないこと。通信busy中の復帰は待機し、次のTEST_STARTで記録を再開すること。







実機未実施: SDなし電源投入→試験継続、記録中の抜去→通信継続、試験中の再挿入→復帰なし、TEST_END後の再認識→次回ログ作成、未挿入での終了、別カードへの交換、close／unmount失敗、既存ファイル保持、フォーマットが行われないことを確認する。ATE応答時間・NF55G通信TimingとLOG_DROP_COUNTも記録する。







## 2026-11-09 試験ログ・QR命名・最終Self Check







Host／Mock: 試験開始後のQR受信callbackから末尾6桁を取得し、実ファイルをS/N＋開始日時名へ変更すること。先頭ゼロ、未取得／不正値の日時維持、試験外／前回S/N不使用、命名衝突時の既存／新規ログ保持、再mount後のS/Nファイル容量集計を検証する。ATE要求・Query結果・拒否結果・QR原文・終了前Self Check行をCSVで確認する。SDなしでもTEST_START／TEST_ENDがOK、NF55G通信継続、最終Self Checkが装置NGを報告し、復帰成功でもTEST_LOGGER異常を保持すること。終了時の認識確認失敗とclose失敗も検証する。







実機未実施: 新QR入力との接続、開始後の光学読取り、最終S/Nファイルの存在とCSV内容、SDなし／試験中抜去／再挿入、最終Self CheckのATE表示と製品判定分離、flush／close／rename失敗、通信Timingを確認する。







2026-11-09 実機前レビュー: ATE transportで拒否したASCII／FRAME／LINE_TOO_LONGも、試験中はRECEIVE_ERRORとしてRAM記録する。保存できるのは受信層が保持したprefixであり、入力全体のRAW取得とは扱わない。Host／Mock回帰試験を追加。







2026-11-09 実機確認: 日時ログ、SD抜去時のWRITE_ERR・試験継続、再挿入中の復帰禁止、TEST_END後の復帰と異常履歴保持、次試験のログ再開を確認。D3正常（31ms・再送0）、D4はD4-TIM-01として継続。TEST_ENDの先行OKをEND_REQUESTに修正し、期限境界の部分RAW／ACK待ち異常byteも記録。Host／Mock全198件成功。詳細はReal_Hardware_Test_Log.md。







2026-11-09: D4量産不使用をユーザー指定として記録。r1 p.35に基づきCLEAR4種をParser／Builderへ接続し、CD／CL正常応答DATA0文字を検証。Host／Mockでは送信形式、T2、成功／ambiguous時のCache無効化、SQE、不正引数の無送信、異常応答へのplain NAKを試験する。実機結果はReal_Hardware_Test_Log.mdへ記録。







2026-11-09 CLEAR実機結果: POWER／BATT／ALL／LOGの4種がOK、19／19／20／19ms、再送0、BCC一致。CD後のDATA／STATUS無効化、CL後の全EL／OL無効化と96件の空ログ表現を確認。CLEAR_ALLは先行個別消去後の0維持を確認したもので、単独非ゼロ値消去は未検証。Host／Mock全203件合格。詳細・制限はReal_Hardware_Test_Log.md。







2026-11-09実機: ATE経由RTC_DATE?／RTC_TIME?とPC現在JSTによるRTC_SET_YYYYMMDD_HHMMSS・読戻しを確認。設定値との秒差0、直後PCとの差-1.260秒。RTCコマンドはPico専用でSCへ連動しない。詳細とログはReal_Hardware_Test_Log.md。今後、製品動作／出力の確認を伴う送信時はユーザーへ観測項目を伝え、実測結果を受け取る。







2026-11-09実機: LOG_CONT_START／STOPを2回確認。CONT状態、停止前の定期保存、二重開始・SD_REINITのBUSY拒否、停止時closeとQueue0、日時別ファイルでの再開始、ログ破棄0を確認。RTC要求・応答を記録し、CSVをtempへ順次コピー。長時間／100MBロールオーバーは未確認。詳細はReal_Hardware_Test_Log.md。







## 2026-11-09 次試験計画：PARAM_SET同一値書戻し（未実施）







### 選定と範囲



- 次対象は既存ATEコマンドPARAM_SET（NF SP）。r1 p.19の50文字設定DATAと、p.38のD5読出し値を使う。現行値をそのまま送り、設定通信・Cache無効化・読戻し一致を先に確認する。設定変更動作そのものの検証とは区別する。



- PARAM_RESET（RP）は初期値への変更を伴うため次段階に分離。D4は量産不使用として今回送信しない。保護しきい値・自動充電等を別値へ変更しない。







### 実機前の準備



1. SP正常応答DATA0文字の厳密検証を追加する。現行DispatcherはSC/CD/CLのみexpected_length=0であり、SPは長さ未指定。Code／Host Test／Docs／CHANGELOGを合わせ、異常DATA長・SQE・不正引数・ambiguousとCache規則を検証してから配置する。RPにも同じ原典上の0文字応答契約があるが、その対応・実機試験は別段階とする。



2. 現行Picoソースを退避して配置・全ファイルhash照合。COM20=ATE、COM14=USB保守を使用し、SD正常・通信IDLEを確認する。



3. ユーザーにAC／バッテリ／負荷／出力の現状態と電圧観測方法を確認する。出力変化の許容値は設計またはユーザーの条件を使い、Picoで製品PASS/FAILを決めない。







### 試験手順



1. *IDN?、COMM_STATUS?、SD_STATUS?、PICO_SELF_CHECK?を確認後、TEST_START。



2. INFO_REFRESH（D5）とSTATUS_REFRESH（D1）を明示実行。D5 DATA100文字・BCCを検証し、後半50文字のPARAMETERをreserve18文字も含めRAW保存する。製造情報前半50文字も保存。表示用10進Queryから送信文字列を再構成しない。



3. 読出しRAWの桁数・文字種・項目範囲を原典r1と照合し、符号化不明・範囲外等があれば送信前に停止してIssueへ記録。前値と送信候補50文字の一致を照合する。



4. 送信直前にユーザーへ「現行設定と同値のPARAM_SETを送信する。12V出力電圧、出力断・再起動の有無を監視し、結果を返してほしい」と通知し、監視準備後にPARAM_SET <取得した50文字>を1回送信する。仕様のCommand Retry最大1回は別管理し、ATEから反復送信しない。



5. Protocol結果、ACK、BCC、応答DATA0文字、T2=100ms、cmd/rsp retry、elapsed、ambiguousを保存。OKを製品動作成立とは扱わない。



6. RefreshせずFW_REV?（INFO）とPS_ON?（STATUS）がERR:CACHE_INVALIDであることを確認。NF55_DATETIME?（DATA）もINVALIDを確認するが、送信前からINVALIDの場合はVALIDからの遷移を証明したとは扱わない。



7. ユーザーから送信時の実機観測結果を受け取る。異常があれば後続操作を止め、実測値・時刻・現状態を記録する。



8. 異常がなければINFO_REFRESH／STATUS_REFRESHを明示実行し、D5後半50文字が送信前と完全一致、製造前半50文字が変わっていないこと、STATUS変化を確認する。個別QueryはCacheのみ参照する。



9. TEST_END→PICO_SELF_CHECK?／SD_STATUS?／LOG_DROP_COUNT?。SD CSVとATE送受信・設定前後RAW・ユーザー実測結果をtemp直下へ順次コピーし、hash一致を確認。アプリ稼働・通信IDLEとポート解放を確認する。







### 中断・復旧・残確認



- timeout／FRAME／BCC最終異常では実行成否不明として扱い、DATA／STATUS／INFOのINVALIDを保持。盲目的な再書込み・PARAM_RESET・製品電源切入は行わない。



- 読戻し不一致時は原本・受信値・実測を保存して原因確認。元設定の復元が必要なら、保存済みRAWと回復した通信状態を確認して別の明示操作として行う。推測で値を補完しない。



- 本試験は同一値書戻しであり、設定値の実変更・電源切入保持・保護動作・PARAM_RESETは未確認のまま。計画作成のみで実機送信・コード修正は今回行っていない。







2026-11-09 PARAM_SET実機前準備: r1 p.19のSP正常応答DATA0文字をDispatcherで厳密検証する。非空応答のplain NAK・最終FRAME異常、SQE、ACK_TIMEOUTとDATA/STATUS/INFOの無効化／保持をHost試験へ追加。今回の試験はD5の現行設定RAW50文字を同値で書き戻す。RPは別段階。







2026-11-09 PARAM_SET同値書戻し実機結果: 現行D5の設定RAW50文字をreserve込みで退避・同値送信し、SP正常応答DATA0文字、72ms、BCC一致、再送0を確認。INFO/STATUS無効化と再取得後の設定・製造情報の完全一致を確認。ユーザー報告は出力変化・瞬断・再起動なし（電圧数値未提示）。ログ3本をtemp直下へ順次コピー。Host／Mock全206件成功。設定の実変更・保持・RPは未確認。詳細はReal_Hardware_Test_Log.md。







2026-11-09 PARAM_RESET準備: r1 p.21に従いRP正常応答DATA0文字をDispatcherで厳密検証。空応答・T2=100ms、非空応答plain NAK、SQE、ACK_TIMEOUTとCache規則を回帰試験に追加。現在のD5 RAW50文字を退避→RP初期値読出し→元RAWをSPで復元→完全一致確認の順で実機試験する。RESETは全項目を数値0にする意味ではなく、電源初期値へ戻す。







## 2026-11-09 SET ERP実装・Sample併用試験準備







### Host／Mockの確認対象







- ERP_SET_1_0→SE DATA1000、ERP_SET_0_0→SE DATA0000、T2=100ms、正常応答DATA15文字。



- 成功・ACK／応答timeout・最終BCC／FRAME異常でDATA／STATUSを無効化。他Cacheは保持。SQE／PMEでCache保持。



- 応答長0／14／16文字の拒否とplain NAK、BCC応答再送とCommand Retryの分離、Command Retry上限1回。



- 不正名・余分な引数の無送信、Queryの自動Refresh禁止、SE応答からSTATUSへの昇格禁止、明示D1後のBURST?取得。



- 実行対象: tests/test_erp_commands.py（10テスト、全4コマンドをsubTestで確認）および既存Host／Mock全体。







### Sample併用の実機試験（未実施）







1. 今回の3モジュール（command_parser.py／nf55_command.py／command_dispatcher.py）を含むソースをPicoへ配置し、旧ファイル退避と読戻しhash照合を行う。配置前後のSample識別、NF55G FW版、治具版、AC／PS_ON／バッテリ／負荷条件を記録する。



2. 出力電圧、瞬断・再起動の観測方法とSampleの比較条件を確認する。製品の低消費動作を検証する場合は、設計条件に基づくPS_OFF条件と入力電力／電流測定を別途準備する。今回の手順で電源断や配線変更を自動実行しない。



3. TEST_START後、PICO_SELF_CHECK?／COMM_STATUS?／SD_STATUS?を確認。STATUS_REFRESH→BURST?／BURST_ON?／PS_OFF_CHARGE?／PS_ON?で設定前を記録。DATAが開始前からINVALIDなら無効化遷移の実証とは扱わない。



4. ERP_SET_1_0を1回要求。送信DATA1000、応答DATA15文字・BCC、elapsed、cmd/rsp retry、ambiguousを保存。直後のBURST?／PS_OFF_CHARGE?がERR:CACHE_INVALIDであることを確認する。



5. 明示STATUS_REFRESH後、BURST?=1／PS_OFF_CHARGE?=0を確認。BURST_ON?と出力電圧・入力電力／電流・瞬断／再起動の観測値をSample条件と対応づけて記録する。BURST_ONはBURST入力信号の受信状態で、仕様上バースト有無に依存しない（r1 p.30）。BURST_ON=1を実際のバースト動作成立の判定に使わず、外部測定で確認する。



6. 異常がなければERP_SET_0_0を1回要求し、DATA0000と同じ通信／Cache項目を記録。明示STATUS_REFRESH後、BURST?=0／PS_OFF_CHARGE?=0を確認して同条件で外部測定する。



7. TEST_END→PICO_SELF_CHECK?／SD_STATUS?／LOG_DROP_COUNT?。SD CSVとATE TX/RX、設定前後値、Sample比較値、操作者観測を案件のtempへ保存する。



8. 終了後の設定はBURST=0／PS_OFF_CHARGE=0となる。設定前が異なる場合の復元方法・最終設定は担当者が確認する。追加実装したERP_SET_0_1／ERP_SET_1_1でPS_OFF_CHARGE=1の保存済み元設定へ復元できる。自動復元せず、BURST／PS_OFF_CHARGEの保存値に対応するコマンドをATEが明示送信し、STATUS_REFRESH後に両設定を確認する。







timeout／最終FRAME／BCC異常では成否不明としてCache INVALIDを保持し、盲目的なATE反復要求をせず記録・状態確認を行う。設定反映と低消費動作成立、Protocol OKと製品PASSを分ける。実機結果はReal_Hardware_Test_Log.mdへ記録する。







2026-11-09 ERP全4組合せ対応: ERP_SET_0_1→SE DATA0100、ERP_SET_1_1→SE DATA1100を追加。既存ERP専用10テストを4組合せへ拡張し、送信形式・T2・D1読戻しの両設定・異常時のCache・再送分離・不正要求無送信を確認。Host／Mock全220件成功（7.416秒）。ログ: temp/erp_all_modes_host_mock_20261109_run01.log。Pico配置・Sample実機試験は未実施。







## 2026-11-09 読出し優先実装とERP同時デバッグの記録







### ユーザー指定







読出しコマンドを優先実装し、実機デバッグはERP全4種と同時に後日実施する。今回はPico配置・実機送信・Sample試験を行わない。既存ERPのHost／Mock確認済み状態と、実機未確認を区別して引き継ぐ。







### Host／Mock結果







tests/test_log_fd_read_commands.pyに13テストを追加し、全233件成功（5.717秒）。全12ブロックと全96履歴の両Query、開始番号10進→HEX、日時HEX→10進、ID FF→255、空履歴、FDアドレスとRAW64文字保持、開始前INVALID、失敗時旧値復元禁止、ブロック独立、CL後全ブロック無効化、異常長・不正HEX・日時異常・START_NO不一致、不正要求の無送信、T2・ACK／応答timeout・再送分離、HWE、未接続を確認。記録: temp/read_commands_host_mock_20261109_run01.log。







### 後日の実機デバッグ対象と順序







1. 現行Picoソース退避、配置ファイルhash照合、Sample／FW／信号・負荷条件を記録。通信IDLE、SD、自己診断を確認する。



2. TEST_START後、EL4ブロック・OL8ブロックを明示取得。各ブロックの全8件をQueryし、ATE送信・NF RAW・START_NO・日時変換・ID・T2・再送・Cache範囲を照合。読出しで履歴消去や自動CLを行わない。



3. FDはREAD-FD-01の正式IDと、読出し可能アドレス・OI-10の取扱いを担当者が確認してから実施。FD_READとFD_DATA?の64文字、次取得での置換、失敗時INVALIDを確認。FUは送信しない。



4. ERPは本書のSample手順に従い全4組合せを確認。BURST／PS_OFF_CHARGEの元値退避、明示D1読戻し、外部測定、終了時の明示復元を行う。BURST_ONだけで実動作成立を判定しない。



5. TEST_END後、最終Self Check・SD・drop count、通信IDLEを記録。SD CSV、ATE TX/RX、Sample観測、設定前後、ファイルhashを案件tempへ保存。実機結果はReal_Hardware_Test_Log.mdへ追記する。







ARは仕様確認待ちで今回未実装。BC診断開始などの制御追加、未定義Query、CL自動実行、製品PASS／FAIL判定は今回の読出し実装へ追加しない。







## 2026-11-09 項目別PARAM設定







- 通常10項目を実装。tests/test_parameter_item_commands.pyの10テストで、各項目の0／上限、10進→規定幅HEX、他項目Fと予約0、先頭ゼロ、範囲外・未変更sentinel・小数・符号・HEX・未知項目・余分な引数の拒否を確認。



- 保護5項目と未確定CHG_IR_THDの無送信拒否、INFO未取得でも自動D5なし、成功／ambiguousのDATA／STATUS／INFO無効化、SQE／PME／CMEのCache保持、応答0文字、plain NAK、Command Retry／Response Retry分離、未接続時の構文拒否、明示INFO_REFRESH後のQueryを確認。



- Host／Mock全243件成功（7.565秒）。記録: temp/parameter_items_host_mock_20261109_run01.log。Pico配置・実機設定は未実施。



- 後日実機確認では対象項目・変更値・影響と元設定復元方法を担当者と確認し、INFO_REFRESHで元値を保存してから1項目ずつ実行、D5読戻しと非対象項目の保持、外部出力観測、終了時の明示復元を記録する。INFO読戻しで電源初期値指定0が0のまま返る仕様を値の補完で変えない。



- 先の「ERPと履歴読出しのデバッグは後日まとめて実施」の記録を維持する。今回の項目別設定もHostのみ確認済みとして区別し、実機で確認済みとは扱わない。保護設定は変更せず、CHG_IR_THDはPARAM-IR-01の設計確認後に扱う。







## 2026-11-09 バッテリ診断開始・停止と結果Query







- tests/test_battery_check_commands.pyへ13テスト追加、Host／Mock全256件成功（6.585秒）。記録: temp/battery_check_host_mock_20261109_run01.log。



- BC開始1／停止0、両方応答30文字・T2=6秒、開始前BC INVALID、完全8項目のみ公開、停止後BC無効と停止応答非採用、Query無送信、MODE13／未解釈MODEの受信値公開、0データ、符号・単位変換、SQE／PME／CMEのCache保持範囲、timeout・最終FRAME・HWEの無効化、NAKと再送分離、不正引数・未接続・BUSYを検証。



- START成功はDATA／STATUS INVALID、BC VALID。BC Queryは保存結果で、STATUSのBATT_CHECK_RUN?は別Cacheのため必要なら明示STATUS_REFRESHする。D0からBCを自動生成しない。



- STOP空応答・29／31文字は拒否し、予約領域を含む不正HEXもDECODE失敗とする。Partial DecodeをBCへ保存しない。MODE取得エラーであってもProtocol OKと区別し、Picoによる製品判定・値補正を行わない。



- 実機試験は未実施。評価用BCで充電DCIR測定が動作するため、接続バッテリ・充放電・負荷・外部観測・復旧手順を確認する。AUTO_CHARGEの設定に関係なくBCが実行される仕様を踏まえ、Picoから事前CN／CF／PARAM変更を自動送信しない。



- OI-06（STOP現FW）／OI-07（MODE13詳細）はOpen継続。START処理へのSTOP割込みを想定せず、Transaction完了後の別コマンドとして扱う。ATEの応答待ち時間にはT2と規定再送を考慮する。



- 先のERP／読出しの後日デバッグ予定を保持し、BCも今回Hostのみ確認済みとして記録する。Pico配置・実機確認は別途、条件確認後に行う。







2026-11-09 BC最終回帰: 引数なし契約としてBATT_CHECK_START=／BATT_CHECK_STOP=の空追加指定もERR:UNEXPECTED_PAYLOADで送信前拒否する試験を追加。最終コードのHost／Mock全256件成功（7.088秒）。最終記録: temp/battery_check_host_mock_20261109_run02.log。







## 2026-11-09 13:12 COM14配置後の確認状態







- 先の各実装時点における「Pico配置未実施」は履歴。ユーザー指示により変更5ファイルの配置を完了し、対象25ファイルの読戻しSHA256一致、Pico上compile25件、RAM Mock31ケース成功を確認した。最終Host／Mockは256件成功のまま（製品コード追加変更なし）。



- 実ハード初期化後のローカル自己診断・RTC・SD・未取得Cache応答・不正要求拒否を確認。NF55G送信をガードした確認区間の送信試行は0。通常app.runを開始しCOM14を解放済み。



- 製品コマンドの実通信、Sample外部測定、ATE物理往復、電源再投入は今回未確認。ERP／履歴読出しをまとめて後日デバッグする予定と、FD／PARAM／BCに関する既存の条件・Open Issueを維持する。取得前CacheはINVALIDなので、実機試験では明示Refresh／取得を行う。



- 詳細: [実機記録](Real_Hardware_Test_Log.md)、[配置照合](../temp/pico_debug_deploy_20261109_run01/deployment_manifest.json)、[起動結果](../temp/pico_debug_deploy_20261109_run01/runtime_result.json)。







## 2026-11-09 COM6開発機への配置と組立後の確認引継ぎ







- COM6／unique_id=69f7d45962cfdfadへ現行25ファイルをクリーン配置し、全読戻しSHA256一致。COM14配置済みソースとも同一。MicroPython v1.27.0上のcompile25件・RAM Mock31ケース成功、製品通信未実施。



- ユーザー指示により作業範囲はPico書込みまで。RTC・SDはハード組立後に確認する。組立前の初期化応答（RTC NG／SD MOUNT_ERR）から原因・故障を断定しない。組立後はRTC_CHECK、SD_STATUS、自己診断と既定のLogger確認を行い、今回の配置確認と区別して実機記録へ追記する。



- [配置・退避・起動記録](Real_Hardware_Test_Log.md)を参照。







## 2026-11-09 寿命情報設定SL







- tests/test_life_set_commands.pyの12テストを追加。通常値0／1／123／4094／4095、先頭ゼロ、上限超過4096／65535、負数、RAW不正HEX・予約非0・小文字・長さ異常・空DATA・内部空白が指定どおり送信されることを確認。PME／SQE／CMEの無補正とCache保持、ACK／応答timeout・HWEのambiguousとDATA無効化、Command Retry最大1回・Response Retry分離・plain NAK、非空成功応答拒否、構文不正・制御文字・未接続・BUSYを検証。



- 明示D0後のBATT_DEG_TOTAL?、Query無送信、DATAのみ更新、STATUS／INFO非昇格、範囲外PME／受理後のMock読戻しを確認。模擬の応答と値は実機結果ではない。



- Host／Mock全268件成功（5.237秒）。記録: temp/life_set_20261109_run01/host_mock.log。量産使用未確定、OI-08継続。ユーザー指定により今回は実装・試験手順作成まで。Pico追加配置・Sample実送信なし。



- 後日手順: [SL範囲外書込み・読戻し・復元](Life_Set_Hardware_Test_Procedure_20261109.md)。元値退避とOFF期間データ副作用を記録し、明示読戻しで実挙動を確認する。







## 2026-11-11 再START修正版の実機正常系結果







事前提示手順で対象4ファイルを配置・hash照合。COM20でSC→D0→Query→10秒→再STARTと3試行を確認。再STARTはOK、各開始直後の旧DATA QueryはINVALID、明示Refresh後は新データ取得成功。CSV3本の試行ID・区切り理由・Transaction分離、全行14列、SD／PC hashとNFフレームBCC一致。保存診断正常・破棄0。再STARTのPC往復163.3／200.2ms。QR実入力・SS・実機保存異常系・量産Timing全般は含まない。[実機結果](Test_Interruption_20261111/Hardware_Deployment_Result_20261111.md)。







## 2026-11-11 USB SubMCU単体確認FWの受入







隔離したUSB CDC確認FW dev-20261111.1について、scripts/usb_submcu_acceptance_hil.pyでUSB serial A06FEA01012EC137とBUILD 583b3b6ba99e14bfを照合して試験する。確認項目は識別、CR／LF／CRLF、分割／連結、95文字境界、過長・不正ASCII行の拒否と復帰、空行無応答、100件連番echo、DTR切断／再接続時の部分行失効。書込み後・USB経由再起動後の各123チェック成功、Host／Mock287件成功、元Flash全2MB退避・verifyと配布UF2書込みverifyを確認した。[原文証跡・結果](USB_SubMCU_FW_Acceptance_20261111/Result.md)。物理的な電源再投入・QR／7355 Host・UART・電気保護・併用Timingは試験範囲外。この診断USB仕様を内部リンクの正式仕様へ流用しない。







## 2026-11-11 Type_C2 Host電気受入の具体化案







[Host回路条件Rev.0](USB_Host_SubMCU_Host_Circuit_Conditions_Rev0_20261111.md)のH0〜H5で、部品変更の人間確認・写真、無給電施工、1系統給電、電流保護、電圧・突入・読取時負荷、両向き、QR完全一致、後続7355共存を分けて記録する。D+=GPIO12／R12、D−=GPIO13／R11を期待配線とし、R13のD+プルアップとCC Rd／Rpを照合する。微細DB_Nの測定は必須としない。デバッグPC給電と機器用Expander5V・1A供給枠を切り替え、同時直結しない。VBUS常時直結の固定機器限定評価を、接続検出・給電制御を伴う最終Sourceの合格へ読み替えない。今回は資料照合のみで、改造・Host実機試験は未実施。







## USB SubMCU実機前準備（2026-11-11）







[QR単体Host probe仕様・段階手順](USB_SubMCU_Host_Preparation_20261111/Preparation_Rev0.md)を追加。列挙とHID原文のみ、診断はRAM／任意TX候補で正式UART仕様とは区別。欠落・破損ログを検査し、35文字一致や製品合格に昇格しない。2 Host制約USB-SUB-03を追加。既存ATE／NF55G／Cache契約は変更せず、実機書込み・施工は今回行わない。







## USB SubMCU UART版の準備完了（2026-11-11、実機未受入）







[UART診断仕様](USB_SubMCU_Host_Preparation_20261111/UART_FW_20261111/Specification_Rev0.md)と[ビルド・検証結果](USB_SubMCU_Host_Preparation_20261111/UART_FW_20261111/Result_Rev0.md)を追加。qr-uart-20261111.1は追加基板GP0／115200・8N1のTX専用。既存76byteレコードをHEXで返し、起動版・IDをUSB開始前に送出する。ログは原文取得だけでQR35文字一致・製品合格としない。Host／Mock301件とファイル検証は成功、UART実機・QR・2 Hostは未受入。ATE／NF55Gの契約と正式親子UARTは変更しない。







## 2026-11-13 ATE応答終端の設定化







Host／MockでCR既定、CR／LF／CRLF応答と全3種要求終端の組合せ、正常／UNKNOWN／ASCII／FU拒否の共通終端、1byte部分write・0／None受理、未送信中の二重reply拒否、生成時設定保持、不正値／EOI拒否を確認する。製品frame・Cache・Retry仕様は変更しない。実機は配置hash・compile・通常再起動後のCR末尾raw bytesと余分なLF／NULがないことを確認する。PIA5100経由のEOI／ATE受信はPC直結とは区別する。







実行結果（2026-11-13）: Host／Mock全315件成功、実機CR／LF／CRLF各8件＝24件成功、保存CR設定の通常起動7件成功。26 Pythonの実機hash一致・compile成功、NF55G送信0byte。[設定・検証証跡](ATE_Response_Terminator_Config_20261113_Rev0.txt)。







## 2026-11-14 USB Host基板内の診断QRデコーダ検証







qr-uart-20261114.2にqr_alt_decoder.c／hを追加。VID／PIDと実機63byte記述子に限定し、Alt＋テンキー5桁から英数字・ハイフン35文字＋Enterでkind12を1回出力する。部分データ非公開、異常時Enterまで破棄、切断初期化、暫定inter-report5秒は診断版だけの規則であり、正式ATE／親子UART／Cache／SSへ接続しない。







tests/test_usb_submcu_qr_alt_decoder.pyはFWと同じCをnative DLLへコンパイルし、両向き実機HID再生・大小文字／ゼロ／ハイフン・重複押下・連続2読取・終端欠落・34／36文字・文字種・report異常・Alt桁・timeout境界／wrap・初期化・profile拒否を16件で確認。tests/test_usb_submcu_probe_log.pyへkind12／13・新版容量の4件追加。全Host／Mock346件成功、skipなし。ARMビルドも成功。新FWの実機配置・新kind12の実受信・連続読取は未実施。[仕様・結果](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/Decoder_FW_20261114/Result_Rev0.md)。







2026-11-14追加指示: QRリーダーをAlt設定から英語キーボードへ変更したため、上記Alt専用診断実装とnativeテストはケース内履歴へ退避し、現在のビルド・テスト対象を.1原文取得版へ復元。復元後Host／Mock326件成功。英語設定での実機再試験は書戻し後に実施し、旧設定の実績は流用しない。[復元結果](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/English_Keyboard_Retest_20261114/Restoration_Result_Rev0.md)。







2026-11-14方針再指定: ユーザーが英語設定の調査はここまでとしてAltデコードで続行と指定。保存済み.2のC・テスト・両向き実機fixtureを復元、Host／Mock346件成功（skipなし）。実機への.2再配置・診断kind12受信と連続2読取を次工程とする。前の撤回・.1復元は当時の履歴として保持。[再開記録](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/ALT_Decode_Resume_20261114/Resume_Result_Rev0.md)。







## 2026-11-14 固定接続・継続送信候補の検証







C FIFOの10000件周回順序、満杯時非上書き・drop・再利用、空読み時旧値非公開、同じCデコーダ200読取を検証対象へ追加。parserは新ストリーム版だけ生涯1024件制限を解除し、heartbeat/stage破損・seq gap・dropを検査。実機では固定QR接続の電源投入をRSTなしで複数回と20回以上の連続読取を確認する予定。Host成功を実機完了としない。[仕様](USB_SubMCU_Host_Preparation_20261111/Hardware_Modification_Power_20261111/QR_Evaluation_20261114/ALT_Decode_Resume_20261114/Fixed_FW_20261114/Specification_Rev0.md)。











## 2026-11-14 QR／7355の2基板・独立2経路構成（試験計画）







ユーザー指示の新構成ではHost単体試験を基板別に行う。親リンクは各々の分割／連結・破損・旧起動・旧要求・取消・timeoutを確認し、同時入力と片側切断／再起動／受信あふれ時に他方の応答が混入しないことを検証する。ATE／NF55G Timing優先・Logger非blocking・取得だけでは補正書込みしない境界を維持。親GPIO／PIO資源・正式APIは未確定で、今回は試験計画のみ。既存354件やQR単体実績を新構成の試験成功と扱わない。[新構成・段階試験](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Split_Host_Architecture_Rev0.md)。











## 2026-11-28 統合・反復試験草案（校正・QR除外）







`scripts/run_integration_endurance_20261128.py` を追加。10セット、正常完了セット間60秒。SC・Self Check・D0/D1/D2/D3/D5・全正式DATA/STATUS/INFO Query・DMM参考電圧・ERP4組合せと元値復元・CD系1種／CL・TEST_ENDを対象とする。D2/D3専用Queryは未定義のため送信しない。CD系は消去範囲を選択するまで実機実行不可。既定はポートを開かない手順表示。







timeout・確定ERR・応答形式不正・ERP不一致・装置診断／保存異常で停止。PC timeout後はTEST_ENDも追送せず、同期を維持した確定応答の場合だけ一度終了処理する。製品PASSや負荷電流試験として扱わない。







新規Mock12件、既存Host/Mock597件成功。実機試験未実施。[手順と未確定事項](Integration_Endurance_20261128_Rev0/Plan.md)、[検証結果](Integration_Endurance_20261128_Rev0/Validation.md)。











## 2026-11-28 制御・Query拡張 Rev.1







ユーザーが「できるだけ多く」の制御・Queryを指示し、バッテリ未接続を確認。`scripts/run_integration_expanded_20261128.py`で10セット／60秒待機、全制御後のD0/D1・通常10項目同値SP・CF・BE/BF・条件付きOR・全CD・CL前後全履歴を対象とする。元値復元と非対象INFO照合を行い、全ERR・timeout・NG・不一致で停止。CN/BC・校正・QRは除外。新規6件＋既存runner12件成功、現行parser3258要求受付確認。[手順と制約](Integration_Endurance_20261128_Rev1/Plan.md)。実機結果は別記録。











## 2026-11-28 統合動作テストの固定1セットと回数指定入口







- `scripts/run_integration_sequence.py`を追加。呼出し名は「統合動作テスト」、識別子NF55G_INTEGRATION_NO_BATTERY_V1。実機実行時は--count必須、セット間60秒。D0/D1/D5全Queryを全制御後に取得し、セット別回数とPCソースSHAを保存する。



- 既存拡張runnerを再利用し、バッテリ未接続・DMM参考値・校正/QR除外・CLEAR_ALL/LOG・エラー停止を継承。過去のスクリプト・実機結果を変更しない。INT-SP-ACK-01は未解決のまま。



- Host/Mock24件成功（固定入口5＋拡張7＋旧12）。今回は実機送信なし。[固定1セット仕様](Integration_Sequence/Sequence_V1.md)。











## 統合動作テストV2：20セット・全ATE 0.1秒・セット間10秒







- 最終ユーザー指定に合わせた別入口scripts/run_integration_sequence_v2.pyを追加。D0/D5全Query、全制御と履歴を継承し、RAM限定疑似QR→通常QR_WRITE→D5照合→元UNIT3欄SS復元→D5生100バイト一致を追加。保存済みFW・設定・通信deadlineは変更しない。



- 全ATE送信開始を最低0.1秒間隔とし、長い応答は完了を待つ。セット間10秒、指定20セット。試験異常で停止し、Issueを自動Closeしない。



- 新規V2 5件＋先行24件、Host/Mock29件成功。実施結果は[シーケンスV2](Integration_Sequence/V2/Sequence_V2.md)配下runsへ別保存。











## 2026-11-29 統合試験V3（タイムアウト計数・再送・継続性）







継続性試験V3を追加。全ATE0.1秒以上・セット間60秒・既定50セット。タイムアウト回数と指令を記録し、受信境界・識別・IDLEを確認して同一指令を1回再送。応答・読戻し正常なら継続、再送拒否／無応答／回復確認失敗なら保存して停止。開始/終了INFO14項目、SP対象1項目、QRのUNIT3 Query・生100バイト照合へ削減。D0/D1全Queryは維持。







[手順・実行条件・検証](Integration_Sequence/V3/Sequence_V3.md)。











## 2026-11-29 PC進捗保存の一時アクセス拒否への対応







V3初回実機開始run_20261129_113158_576587は正常0セット、timeout0、QR書込み0でPC進捗JSON保存のPermissionErrorにより停止。ロック元は未確定。元ログ・修正前ソースを保全し、COM7でTEST_ENDと自己診断正常を確認した。JSON書込み・置換のPermissionErrorだけ最大2秒再試行し、永続エラーは停止。COM6初期設定完了後の解放メッセージを追加。Host/Mock48件成功。試験は別runで開始する。







[初回停止記録](Integration_Sequence/V3/runs/run_20261129_113158_576587/Report.md)。











## 2026-11-29 V3可視ターミナル・Pacing修正







V3は正常1セット後、2セット目送信前に負sleep例外で停止、ATE timeout0。時刻読取りの境界競合をV3で修正し52件Host/Mock成功。ログ終了・SD/drop0正常。ユーザーのターミナル実行指示により正常1＋残49＝通算50の専用入口を追加。[記録](Integration_Sequence/V3/runs/run_20261129_114028_768361/Report_PC_Pacing_Stop.md)。











## 2026-11-30 QRのID省略・直前情報方式







ユーザー指示によりQR_GET?／QR_DATA?／QR_WRITEはIDなしで現試行・直前QR_SCANの取得を処理する。ATEは取得IDの抽出・照合・返送不要。新形式の応答はOK:QR_GET:<原文>／OK:QR_DATA:<100桁HEX>／OK:QR_WRITE。既存ID付き形式は互換用に維持。QR_DATA?照会済み、取消/期限切れ/終了の失効、実行後消費、内部HOST遅着排除を維持。親Pico2台への反映を準備する。







[改良仕様・固定指令手順](QR_Latest_ATE_20261130_Rev0/Specification.md)、[全Host/Mockログ](QR_Latest_ATE_20261130_Rev0/Host_Mock_Tests.log)。











## 2026-11-30 DMM電源投入時の初回接続対策







初回H未応答後の明示再要求、遅延HOST出現、NOT_READY→READY、要求期限保持、部分H、H間隔、遅着h、機器Q1回、HOST/曖昧FAULT維持、ID不一致、MicroPython管理エラーの11件を追加。全620件成功。電源OFF/ONの実機受入は待機。 [仕様・検証状況](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0/Report.md)。











## 2026-11-30 DMM起動待ち対策・全体電源投入3回確認







親COM14/2d35a1e11ac125e3とHOST BFCF2EDB84B0B37Fで全体OFF/ON3回、各回新nonce/READY・7355識別・F01成功。2回目初回2500msは未送信LINK_NOT_READYを観測、追加リセットなしで次の明示要求が成功。3回目初回10000msで初回成功。量産開始時の初回DMM識別はEXT_QUERY 10000 *IDN?、通常照会2500ms。全620回帰成功。機器コマンドの再送や曖昧FAULT解除は追加なし。COM7解放。実機の変更前全体電源症状との単一原因の断定や、別治具/片側起動の保証はしない。[受入結果](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0/Cold_Power_Acceptance_Rev1.md)。











## 2026-12-01 QR詳細エラーレコード







追加tests.test_qr_error_detail：実Cパッカーの20バイト境界、短長HIDの切詰め/0埋め、桁数とuint32値の保持、親kind13受信互換性を検証。既存Cデコーダ/ARM Mockと合計32件成功。実機HID再現・配布バイナリの動作保証とは区別する。











2026-12-01 REV正規化回帰：実C入力Alt165→完成ASCII QR→親serial_data_from_qrのSS候補50バイト・UNIT_REV A5.空白を確認。REV位置22～24のみ許容、他位置165拒否、65/065/0065/164/166/0165/00165/000165拒否、全角中点拒否と次読取りを検証。関連36件成功。実SS送信は行わない。 [対応方法・検証](QR_HOST_ERROR_20261201_Rev0/REV_Normalization_Proposal_Rev0.txt)。











2026-12-01 REV156組合せ：A5/B6/C0/Z9×英大文字26・数字10・ASCIIドット・Unicode中点・Alt165中点。実Cデコーダで連続再生し、親生成のUNIT_REVと試行ごとに異なるシリアルを照合。関連47件成功（2.677秒）。候補FW7ソースのハッシュ一致、FW未変更・未書込み。 [組合せ検証](QR_HOST_ERROR_20261201_Rev0/REV_Combinations_Rev0.txt)。



