# ATE Command Master

2026-12-02 AD_READ追加版 NF55G_Pico_20261202_AD_read_Rev0 を親Pico COM14へ3件配置。変更前53件退避、配置後/再起動後全53件SHA一致、個体設定保持。Host/Mock723件成功、実MicroPython隔離Mockで全10点の小数/CR・無通信・欠落時エラーを確認。実アプリAD_READ受理確認（現在試行外）。製品コマンド送信なし、SD OK/drop0、通常アプリ再開・ポート解放。実製品成功AD後の値取得/ATE実線受入は未確認。[配置結果](AD_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。


2026-12-02 AD_READ_<回路> <A/B>を追加。同一試行/製品/点の直近正常AD応答calcを、丸めず単位なし小数文字列で返す。製品へのAD送信・再書込み・AR代用なし。保存値なしはERR:AD_CALC_UNAVAILABLE、試行外はERR:CAL_NO_ACTIVE_TRIAL。AR_READ実AR読出しは維持。関連IssueはOpen継続。[仕様](AD_Read_20261202_Rev0/Implementation_Rev0.md)。



2026-12-02 AR実読出し改版 NF55G_Pico_20261202_AR_NF_read_Rev0 を親Pico COM14へ1件配置。変更前52件退避・配置後/再起動後全52件SHA一致、個体設定保持。実MicroPython隔離Mockで全10点の小数点付き数値/CRと無丸めを確認。製品コマンド送信なし。再起動後SD OK/drop0、通常アプリ再開・ポート解放。配布時の未配置記載は履歴となる。ATE実線受入・AR内部小数保持等のIssueは継続。[配置結果](AR_NF_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。





2026-12-02 ユーザー指示：`AR_READ_<回路> <A/B>`を直近AD参考表示から実NF55G AR読出しへ変更。選択点の整数HEX REF8を丸めず単位なし小数点付き十進数（例1.0）で返す。ARにない小数桁の復元やAD calcによる代用は行わない。既存AR_NF_READ整数診断、試行/個体保護、ACK後T2=100msを維持。配布準備のみ・実機未配置。関連IssueはOpen継続。[仕様・検証](AR_NF_Read_20261202_Rev0/Implementation_Rev0.md)。



2026-12-02 `EXT_QUERY_VALUE <timeout_ms> <command>`を実装し親COM14へ配置。既存`EXT_QUERY`のHEX原文応答と`EXT_SEND`は維持し、数値Queryだけ受信ASCIIを浮動小数点へ通さず指数なし十進数へ展開して返す。汎用値は符号付き、V/A等の機器単位および桁を維持し、1000倍換算なし。校正Cache取得・照会は従来どおり絶対値返却。異常な数値応答は`ERR:EXT_VALUE:AMBIGUOUS=0`、通信異常・timeoutは既存中継ERR。全51件SHA・config・RAM検証済み。7355実機Query・実ATE受信は未実施。[配置結果](EXT_Query_Value_Deployment_20261202_Rev0/Deployment_Result_Rev0.md)。











2026-12-02 AR参考表示改版 `NF55G_Pico_20261202_AR_calc_reference_Rev0` を親COM14へ3件配置。再起動後全51件SHA一致・個体設定保持、実MicroPythonで直近AD calcの参考表示・無通信・失効・数値/CRを確認。AR_READはLAST_AD_RESPONSE参考表示、実AR診断はAR_NF_READへ分離。再起動後SD CMD0失敗は電源再投入でOK/READY/drop0へ復帰（原因未解決）。新試行T001572のBATT_CHG B参考値804.11181640625を読取り確認し、試行を終了せず常駐復帰・ポート開放。[配置結果](AR_AD_Calc_Reference_20261202_Rev0/Deployment_Rev1/Deployment_Result_Rev1.txt)。











2026-12-02 ユーザーの参考確認用途によりAR_READを直近正常AD応答calcの小数参考表示へ変更。試行/製品/回路/点を限定し、NF55GへのAR送信なし。無効時ERR:AR_CALC_UNAVAILABLE、失敗・試行終了等で旧値を返さない。ログにLAST_AD_RESPONSE/NF55G_TX=0を明記。実NF55G AR診断はAR_NF_READへ分離して保持。Host/Mock707件成功、実CSV28コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AR_calc_reference_Rev0`、実機未配置。[新仕様・検証](AR_AD_Calc_Reference_20261202_Rev0/Implementation_Rev0.md)。











2026-12-02 AD calc数値単独返却改版 `NF55G_Pico_20261202_AD_calc_numeric_Rev0` を親COM14／UID 2d35a1e11ac125e3へ1件実配置。変更前51件退避・再起動後全51件SHA一致、個体設定保持。実MicroPython RAMで5数値＋負ゼロの数値単独/CR出力、NaN/Inf/不正HEXの曖昧エラーを確認。製品AD/AR送信なし、通常常駐再開・ポート開放。書込み前SD MOUNT_ERR/drop563、再起動後SD OK/drop0。過去の欠落回復・原因解消とは扱わない。[配置結果](AD_Calc_Numeric_Response_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.txt)。











2026-12-02 ユーザー指示でAD成功応答をcalc_valueの数値単独へ変更。CAL_WRITE全入口・直接ADで受信float32を追加換算せず正確な固定小数点十進数へ展開。ADC/HEX/原文はログ保持。不正calc/NaN/Infは応答異常・ambiguous=True、既存範囲・Cache失効・AR整数/T2は維持。Host/Mock696件成功、実CSV6点の26コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AD_calc_numeric_Rev0`、親Pico実機未配置。[改修仕様・検証](AD_Calc_Numeric_Response_20261202_Rev0/Implementation_Rev0.md)。











2026-12-02 ユーザー指示でADの1000倍変換を取り消し、今朝の変更前バックアップへソース・親COM14の2ファイルを復元。再起動後の全51件SHAが変更前と完全一致。従来のA/V float32送信、ATE値維持、SD OK/drop0、通常常駐再開・ポート開放を確認。Host/Mock685件成功。NF55G保存校正値は今回戻しておらず、停止原因・製品精度は未確認。先の1000倍採用・配置記載は履歴として扱い、現行仕様には適用しない。[復元結果](AD_Scale_Rollback_20261202_Rev0/Rollback_Result_Rev0.txt)。











2026-12-02 親Pico COM14／UID 2d35a1e11ac125e3へAD mA/mV改版 `NF55G_Pico_20261202_AD_milli_Rev0` の2ファイルを実配置。変更前51件退避、再起動後全51件SHA一致・個体設定保持。実機RAMでAD用1000倍とATE値維持・厳密境界を確認。校正有効・号機照合OFF、SD OK/drop0、通常常駐再開・ポート開放。試行T001559は正常終了。製品AD/AR送信なし、製品精度等の既存Issueは継続。[配置結果](AD_Milli_Write_20261202_Rev0/Deployment_Rev2/Deployment_Result_Rev0.txt)。











2026-12-02 ユーザー指定：AD書込みのみA/V絶対値を1000倍し、mA/mVのfloat32 HEX8で送信する。ATEのDMM取得・照会値と範囲設定のA/V単位は維持。直接・Cache・旧ID経路を更新、AR整数返却は維持。開発配布ID `NF55G_Pico_20261202_AD_milli_Rev0`、実機未配置・製品精度未確認、既存Issueは継続。[仕様・配布・検証](AD_Milli_Write_20261202_Rev0/Implementation_Rev0.md)。











2026-12-01 ユーザー再書込み指示で、承認済みAR整数単独返却FWを親COM14へ実際に再配置。0有効・ADC/原文ログ保持、CAL_WRITE応答は変更なし。起動後全37件SHA一致、RAM上AR経路0/1/42/1850確認、SD OK/drop0、通常常駐復帰・ポート開放。[Rev.2配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Integer_Confirmed_Deployment_Rev2/Result_Rev2.txt)。







2026-12-01 ユーザー承認「ARのREF読戻しを整数単独で返す、0も有効」を確定反映。親COM14へcalibration_write.pyを実際に再配置・読戻し・再起動し、全37件SHA一致とRAM上のAR返却0/1/42/1850を確認。関連37件成功。製品AD/AR送信なし、監視停止維持・ポート開放。[配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Integer_Confirmed_Deployment_Rev1/Result_Rev1.txt)。







2026-12-01 整数返却を親COM14へ2件配置・再起動済み。全37件SHA一致、実機RAMでmA電流1850/500/65535とAR整数整形を確認。校正有効・号機照合OFF・B点上限0.9 Aを維持。全672件／実機設定込み関連62件成功。SD OK/drop0、製品AD/ARは自動送信なし。[配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Integer_Readback_Rev0/Deployment_Result_Rev0.txt)。







2026-12-01 ユーザー確定：13.4.1の電流はmA整数をそのまま返す。IOUT12?／CHG_CURR?／BATT_CURR?は旧A小数からmA十進整数へ変更（073A→1850）。AR_READも選択点REF8を十進整数単独で返し、.0付加・÷1000換算はしない。AR8桁と通常電流4桁の定義は区別し、ADC/REF原文はログ保持。旧小数点付きAR候補を優先しない。実機未配置。[整数返却仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Integer_Readback_Rev0/Implementation_Rev0.txt)。







2026-12-01 AR数値単独候補は単位確認まで配置保留。HEX整数表現とmA/A等の物理単位を分けて確認する。ARがmA定義なら1000で割ってAへ返す必要があり、単に.0を付ける案はA換算として未確認。手元r1/r2/d6の通常取得表からAR単位を推測しない。[単位再確認](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Unit_Review_Rev0/Result_Rev0.txt)。







2026-12-01 AR_READ正常応答を校正照会と同様の数値単独へ変更。指定点REFの整数HEX8を小数点付き十進数へ変換（00000001→1.0）。OK・回路名・点・ADC・単位・ID・指数は付けず、ADC/REF原文は詳細ログに保持。Pico比較・小数復元は行わない。エラー形式と明示ARのみの方針は維持。実機未配置。[現行仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Decimal_Response_Rev0/Implementation_Rev0.txt)。







2026-12-01 ユーザー追加指示：QR_WRITEをUNIT3欄＋ADU/BBU6欄の9欄書込みへ拡張。UNITはQR、ADU_REV/LOT/SRL・BBU_REV/LOT/SRLはルートmanufacturing_parameters.pyの文字列設定を使用（初期値0000／000000を承認済み）。FW_REV・予約は維持し、取得時にSS50文字を固定、QR_DATA?確認後に明示QR_WRITEで送る。設定不正は無送信拒否。実機未配置。過去の3欄工程は当時の履歴。[追加仕様](ADU_BBU_Manufacturing_Parameters_20261201_Rev0/Implementation_Rev0.txt)。







2026-12-01 暫定号機照合OFFを親COM14へ配置・再起動済み。実行中False・校正機能True、全37件SHA一致、実機設定込みHost/Mock656件成功。000832許可をRAM上で確認。実製品AD/ARは自動送信せず、FW・INFO・範囲保護は維持。 [配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Serial_Gate_Temporary_Off_Rev0/Result_Rev0.txt)。







2026-12-01 現行変更：ユーザー指定でCALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED=False（暫定）。校正の000001限定号機比較だけを停止し、S1.14B・有効INFO・6桁号機・現在試行・照会済み・範囲保護は維持する。Trueまたは設定欠落時は000001限定へ戻る。過去の個体制限維持記載は当時の履歴。[仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Serial_Gate_Temporary_Off_Rev0/Implementation_Rev0.txt)。







2026-12-01 BATT_CHG B点0.4～0.9 A設定を親COM14へ配置・再起動・RAM読込確認済み。全37件SHA一致。他5点、診断個体制限、AR無判定は維持。[配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Charge_B_Limit_20261201_Rev0/Result_Rev0.txt)。以下の未配置記載は変更準備時の履歴。







2026-12-01 ユーザー指定によりBATT_CHG B点の書込み許可範囲を0.4～0.9 Aへ変更（旧上限0.6 A）。SETTINGS_REV=20261201-Rev0。他5点、絶対値化、診断個体制限、AR無判定は維持。実機への設定配置は未実施。[更新記録](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Charge_B_Limit_20261201_Rev0/Result_Rev0.txt)。







2026-12-01 本日修正分を親COM14へ一式書込み、起動後37ファイルSHA一致、実機設定込みHost/Mock648件成功。実DMMの負値から取得・照会とも0.0009応答、明示要求によるHOST復旧、SD OK/drop0を確認。S1.14B/000001診断制限はユーザー指定で維持し、製品000832への実AD/ARは未実施。INFO_REFRESHのERR:ACK_TIMEOUTが残り、最新版確定は保留。 [書込み・限定検証結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Latest_FW_20261201_Rev0/Result_Rev0.txt)。







2026-12-01 ATE戻り値の絶対値化を親COM14へ反映済み。CAL_MEASURE／CAL_MEASUREMENTとも0.8086を返す実機共通処理確認、全648件回帰成功。内部符号付き原文は保持。 [修正結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/ATE_Absolute_Response_Rev0/Result_Rev0.txt)。











2026-12-01 ユーザー指摘を反映：書込み直前だけでなく、CAL_MEASURE取得完了／CAL_MEASUREMENT照会のATE正常応答も絶対値へ修正。例-0.8086→0.8086。原文・内部Cache・詳細ログの符号は保持し、AR_READの無判定・ATE判定と書込み範囲保護は維持する。 [ATE絶対値応答仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/ATE_Absolute_Response_Rev0/Implementation_Spec_Rev0.txt)。











2026-12-01 絶対値書込み・AR無判定対応を実機COM14へ適用済み。測定・照会の符号は保持し、書込み直前だけ絶対値化する。書込み許可範囲と診断個体条件は維持。ARの一致判定はATEで行う。 [反映結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Absolute_Write_Readback_Rev0/Result_Rev0.txt)。











2026-12-01 ユーザー確定：全校正書込み入口で送信前に実測値を絶対値化し、その値へ既存の範囲保護を適用する。取得・照会・DMM原文の符号は保持。AR_READは値を返すだけで、書込み値との一致・丸め・PASS判定をしない。判定はATE。 [絶対値書込み・読戻し仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Absolute_Write_Readback_Rev0/Implementation_Spec_Rev0.txt)。











2026-12-01 現在の親実機COM14（2d35a1e11ac125e3）の校正診断設定を有効化済み。CAL_WRITE／AR_READのDISABLED入口は解除され、既存の試行・対象個体・INFO・照会済み・範囲条件は維持する。有効化後の実AR応答は別途確認。 [設定有効化記録](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Calibration_Enable_Rev0/Result_Rev0.txt)。











2026-12-01 親Pico 2d35a1e11ac125e3（COM14）へHOST復旧＋数値単独測定応答の3ファイルを配置。実機設定を保持した641件回帰成功、再起動後37ファイル照合・実MicroPython整形確認・常駐再開完了。実ATE／実DMM縦通しは未実施。 [配置結果](DMM_MD_Format_Check_20261201_Rev0/Deployment_20261201_Rev0/Result_Rev0.txt)。











2026-12-01 ユーザー確定：CAL_MEASURE取得完了／CAL_MEASUREMENT照会の正常応答を、指数・単位・ID・OK接頭辞等のない小数点付き十進数値だけへ変更。例-0.8033。小数桁の丸めなし、通信終端は既存設定。詳細は内部Cache／ログ専用。 [現行数値応答仕様](DMM_MD_Format_Check_20261201_Rev0/FW_Decimal_Response_Preparation_Rev0/Implementation_Spec_Rev0.txt)。











2026-12-01 ユーザー指示によるHOST復旧改修：親fault時は次の明示EXT/CAL要求の総期限内でHOST再起動を一度だけ行い、新nonce・READY・通常HELLO確認後に新要求だけを送る。旧Qは自動再送しない。手動RESET後も新nonceのREADY確認で親faultを解除する。配置・実機受入は未実施。 [取り込み仕様](DMM_MD_Format_Check_20261201_Rev0/FW_Recovery_Preparation_Rev0/Implementation_Spec_Rev0.txt)。











2026-11-28 校正読戻し方針：Pico内のVERIFY比較機能を停止し、一致・不一致はATEだけで判定する。書込み後の明示`AR_READ_<回路> <A/B>`は選択点のADC十進値とREF8原文を返すだけで、Picoは書込み値との比較・補正・PASS判定をしない。旧`AD_VERIFY`／`AD_VERIFY_<回路>`は`ERR:VERIFY_DISABLED`で無送信拒否する。詳細は[コマンド一覧Rev.6](ATE_Command_List_for_Test_Program_Rev6_20261128.md)。







2026-11-28 RTCログ改修を親Picoへ配置。変更4件の読戻しとアプリ対象37件のSHA-256一致、実SDの仮ID保存・S/N付加・CONT分割・busy延期、ハードリセット後の最大47→48採番を確認。常駐処理再開・COM6解放済み。[配置・実SD結果](RTC_Fallback_Log_Deployment_20261128_Rev0/Result.md)。実電源OFF/ON、物理RTC未接続、途中電源断・量産Timingは未検証。以下のPico未配置の記載はソース実装時点の履歴。











2026-11-28 RTC異常時ログ改善をソース実装。RTCなし／取得失敗／無効日時はNO_RTC_T番号.csvまたはNO_RTC_C番号.csvとし、S/N付加後もIDを保持。両BANKの確認済み番号最大値＋1を共用し、確認失敗時は採番・保存を行わない。全596件Host/Mock成功。Pico未配置・実カード電源断未検証。[実装・検証記録](RTC_Fallback_Log_Implementation_20261128_Rev0/Result.md)を参照。











2026-11-27 校正改版を実装：校正点はA/B、Cache書込みは回路＋点の一重指定、直接ADもA/B指定へ切替。必須3回路×A/Bの上下限をルートcalibration_limits.pyで管理し、送信直前に共通検証する。旧形式は拒否。現行契約は[校正実装仕様Rev.0](Calibration_AB_Implementation_20261127_Rev0.md)を優先する。以下の過去日付の旧点表記・実装許可待ちは履歴であり現行書式ではない。サンプル個体限定・AR小数保持等のOpen Issueは維持。2026-11-27に親Picoへ配置し、36件読戻し一致・起動・保護処理を確認。[親Pico配置結果Rev.1](Calibration_AB_Pico_Deployment_20261127_Rev1/Result.md)参照。実測校正は未実施。







2026-11-26 山田承認: ARのT2は同等の保存情報読出し（D5／EL／OL）に合わせ、有効ACK受信後100msに確定。src/config.pyのT2_AR_MS=100を校正用AR読戻しへ適用する。従来のVERIFYコマンドに関する表記は承認時点の履歴。AD書込みの診断用T2=1000ms、ARのCommand Retryなし・AR Cache非採用も維持する。OI-12の待ち時間の決定事項は山田承認により解決。製品側の実応答時間の実機検証、REF表現・小数保持・ATEへの返却仕様（OI-04）、長さ・順序の正式確認（OI-20）は別管理とする。AR_REFRESH／AR Cache Queryは追加しない。











2026-11-26 ユーザー確定（OI-23の書込み範囲と温度取得の分離）: 従来の SERIAL_<ITEM>_<VALUE> に関する書込み方式・対象欄の課題は、実装済みの QR_WRITE <取得ID> でUNIT_REV／UNIT_LOT（LOT）／UNIT_SERIAL（SERIAL）の3欄を書き込む方式として確定。汎用SERIAL入口やADU／BBU製造情報6欄への書込み追加を、本工程の残実装として要求しない。QRのREV3文字＋空白→UNIT_REV4文字、YYWW→UNIT_LOT、号機→UNIT_SERIALという承認済み対応を使用し、他の製造情報欄は変更なし指定とする。







ADU／BBUの温度取得は ADU_TEMP?／BBU_TEMP? として既に実装済みの別機能であり、QR_WRITEの書込み対象・未確定事項に含めない。明示 DATA_REFRESH で取得したDATA Cacheを照会し、個別Queryから自動Refreshしない。SS／D5のADU_REV・ADU_LOT・ADU_SERIAL／BBU_REV・BBU_LOT・BBU_SERIALは製造情報であり、温度項目とは別である。今回確定した書込み方式・3欄の範囲は再確認待ちに戻さない。旧QR遅着、電源再投入保持、実SD・量産ATE統合等の残確認とFW_REV照合条件は分けて管理し、OI-23全体を一括Closeしない。下記の過去記載にある9欄書込み要求・ADU／BBU書込値の確認待ちは、現在の3欄工程には適用しない。











2026-11-26 ユーザー確定: 人が測定器を読み、`AD_<TYPE>_<POINT>_<VALUE>`をATEへ直接記載してNF55Gへ送る方式を採用。例`AD_4_A_1.85`、VALUEはA／Vの10進値で、測定器接続・測定Cacheは不要。既存サンプル診断条件を維持して通常ATE経路に実装し、書込み後のAR読戻しは別指令とする。現行は`AR_READ_<回路> <A/B>`でraw値を返し、照合はATE側だけで行う。CAL_WRITE方式も併用。製品側正式T2・REF表現・量産受入は継続。[現行コマンドと手順](ATE_Command_List_for_Test_Program_Rev6_20261128.md)。







2026-11-25 7355の現行USB CDC運用はADCコマンドを採用。ATEは200 mVを `R3`、20 Vを `R5` で設定し、`R?` で指定値を確認する。回路別 `CAL_MEASURE_<回路> <A|B> <期限ms> MD?` は連続・即時DCVの測定完了を確認して値を取得する。[採用決定・設定と取得手順](ADC_Decimal_Hardware_Test_20261125/run_02/ADCMT_ADC_Command_Compatibility_Rev1.md)







2026-11-25 校正コマンド簡略化: 回路名付きの測定・最新Cache照会・明示書込み・明示読戻しを追加。ATEから取得IDの返送は不要。測定値の採否・読戻し照合はATEで扱う。 [コマンドと応答](ADC_Decimal_Hardware_Test_20261125/run_02/Cache_Write_HIL_Rev1.md)







2026-11-23 QR→SS実装: `QR_SCAN <100..60000ms>`で現試行の取得IDを発行、`QR_GET? <ID>`で原文、`QR_DATA? <ID>`でSS DATA50文字のHEXを照会する。照会済み同一IDの`QR_WRITE <ID>`だけがSSを送信し、完了後はIDを消費。`QR_CANCEL`は無送信で失効。SS後の`INFO_REFRESH`は別指令。承認済み対応はREV3＋空白→UNIT_REV4、YYWW→UNIT_LOT、号機→UNIT_SERIAL、FW／ADU／BBU／予約は変更なし指定。従前のQR/SS未実装記述は更新前の履歴。[応答・制約](QR_Hardware_Integration_20261123_01/SS_Workflow_Spec_20261123_Rev0.md)／[実機結果](QR_Hardware_Integration_20261123_01/SS_Write_Readback_Result_20261123_Rev0.md)。







2026-11-25 校正実機診断: 対象サンプルで明示有効化した場合、`CAL_WRITE <取得ID> P1` と `AD_VERIFY BATT_CHG P1` を受け付ける。S1.14B・UNIT 000001の同一試行のD5照合と、BATT_CHG AのCache照会が前提。 [実機コマンドと手順](ADC_Decimal_Hardware_Test_20261125/run_02/Cache_Write_HIL_Rev0.md)







2026-11-23 ユーザー採用・ADC取得/照会: `CAL_MEASURE <DISCHG_I|BATT_CHG|BATT_V> <A|B> <期限ms> :READ?`と`CAL_MEASUREMENT? <取得ID>`を追加。現TEST試行に限定し、DCV確認→READを単一総期限で処理、電流はV→mV→Aの厳密換算。照会はCacheのみ、AD/AR/SS/FU送信なし。全497回帰成功、実機確認を継続。[応答・失敗・失効仕様](ADC_Acquisition_20261123_01/ADC_Acquisition_Spec_Rev0.md)。







2026-11-23 RST追加修正・実機確認: RST受理後は新boot確認まで通常要求を拒否し、管理INFOから通常sessionをbindしない。次の明示要求でH/hを照合する。HOST .23.2はwatchdog設定一回のみとし、実ATEのINFO→RST→INFOで新nonce確認成功。USB NOT_READY条件の限定結果であり、機器通信再開未確認。[記録](USB_Host_Reset_Study_20261121/Debug_20261123_01/Result_Rev0.md)。







2026-11-23 開発用測定器HOST管理入口: `HOST_INFO? METER`で対象ID/FW/boot nonce/状態を照会し、`HOST_RESET METER`でHOST通常RSTを要求する仕様を追加。RST受理ACKと新nonce確認は別段階で、確認用INFOを再実行する。管理要求は通常EXT_QUERY/Qとは独立し、NF55G/7355へ転送しない。応答・X1管理kind・BUSY/期限/結果不明の詳細は[HOST管理RST仕様](USB_Host_Reset_Study_20261121/Host_Reset_Management_Spec_20261123_Rev0.md)を参照。PC/native検証とSDK 2.2.0 ARM build成功、実機未確認。







2026-11-20 ユーザー補足による解釈訂正: 「試験者設定のレンジ」はATE側のコマンドで決定/設定する意味。前面手動設定を前提にせず、ATEが固定レンジ値またはAUTO条件を指定→Queryで設定確認→測定要求を送る。Pico/Hostは本文を中継し、指定値の独自置換/自動最適化を行わない。次の安定性試験もこの順序で実施する計画。今回は記録訂正のみ、実機送信/コード/Flash変更なし。 [現行方針Rev.1](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Hardware_Deployment_Rev0/Runtime_01/Host_CDC_Buffer_Fix_01/Next_Steps_After_ATE_Range_Decision_Rev1.md)。







2026-11-20 親配置完了: COM6/unique_id 69f7d45962cfdfadの既存26ファイルを退避・SHA照合後、配置対象30ファイルを実機SHA照合（追加/更新8）。実機RAM検証と配置後import成功。通常起動せずREPL停止、PIO4/5はinactive。Host/親の配置は完了したが、配線と実機中継受入は未実施。[親配置結果](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Hardware_Deployment_Rev0/Parent_Deployment_01/Result_Rev0.md)。以下の親未配置記述は配置前の状態として保持。







2026-11-20 後続配置: Host BFCF2EDB84B0B37Fへmeter-host-relay-20261120.1を書込み、Flash verifyと書込み後版照合に成功。旧.5全Flash退避・照合済み。BOOTSELのままrebootせず、親Picoは未配置・実機中継未試験。[Host配置結果](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Hardware_Deployment_Rev0/Host_Deployment_01/Result_Rev0.md)。以下のHost未配置記述は配置前の状態として保持。







2026-11-20 中継リンク実装: EXT_QUERY/EXT_SENDを本文保持でparserへ登録し、FixtureAppから非同期受付・応答返却を接続した。外部待ち中もATE入力/NF55G idleを処理し、次要求は先行応答を追い越さない。無効時はERR:EXT_DISABLED:AMBIGUOUS=0。ソース既定は無効、実機確認用パッケージだけ有効。Host UF2/親コードは未配置で、実機から利用可能になったという意味ではない。 [リンク実装記録](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/Result_Rev0.md)。







2026-11-20 ユーザー確定: 開発用の外部測定器中継コマンドをEXT_QUERY <timeout_ms> <本文>、EXT_SEND <timeout_ms> <本文>とする。timeout=1～10000ms、本文/応答各192byte。Query応答はOK:EXT_RX:<byte数>:<大文字HEX>、送信のみ完了はOK:EXT_TX、失敗はERR:EXT_<理由>:AMBIGUOUS=0/1。本文と応答原文を保持し、終端・期限と機器の実行成否を区別する。src/external_instrument_contract.pyに受付/応答形式を実装したが、本番parser/FixtureAppへの登録は未実装で、現行配置FWからはまだ利用できない。 [確定仕様 Rev.1](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Interface_Spec_Rev1.md)。







2026-11-20 中継開発着手: 外部測定器の内部要求管理コアを先行実装。正式ATEコマンドは今回追加しない。EXT_QUERY/EXT_SEND等は別紙の人間確認用候補であり、現parserでは使用できない。 [実装記録](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Result_Rev0.md)。







2026-11-19 ADC校正治具の開発継続: 新製品FWへの追従変更保留と、ADC校正機能の開発を区別する。必須対象はDISCHG_I/BATT_CHG/BATT_VのA/B各2点。測定Cacheの内部基盤とTEST_START/TEST_END連動を追加したが、正式ATE取得/照会/Cache利用AD書込みコマンドは未追加。以下の未実装記述は中継・正式入口について引き続き有効。[確定事項・実装境界・残事項](ADC_Calibration_Development_20261119.md)。







2026-11-16 DMMのASCII制御担当（未実装）: ユーザー方針により7355のSCPI文字列・設定/測定手順はATE側が担当し、親PicoはDMM宛て中継要求の本文をHostへ渡して応答をATEへ返す。治具自身/NF55G/DMMの宛先、応答有無・終端・timeout・取得相関を明示する正式フレームは今後定義する。親/Hostがレンジ・測定コマンドを自動追加しない。生応答と校正用Cache採用は区別し、明示測定取得→Cache→ATE確認→別書込みを維持。[責任分担とデバッグ計画](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/DMM_ATE_ASCII_Control_Debug_Plan_20261116_Rev0.md)。







2026-11-14取得Cacheの破棄条件（未実装）: DMM/QRとも書込み完了時に使用Cacheを破棄し、TEST_END時に当該試行の全取得Cache・未完了要求を失効させる。終了後の遅着で復活させず、破棄後の再書込みには再取得とATE確認を必要とする。成否不明はHard Rule 15に従いINVALID。ログ履歴は保持。完了単位等の残事項は[取得値書込み要件](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Acquired_Value_Write_Requirement_Rev0.md)を参照。







2026-11-14追加要件（未実装）: DMM/QRは読取り指令→取得Cache保存・ATE返却→ATE確認→別の明示書込み指令でCache値をNF55Gへ付加する。数値直接指定の既存方式も維持する。取得だけの自動書込みと、Cache利用書込み時の再取得は行わない。対象・試行・取得との対応がないINVALID CacheではNF55Gへ送信せずエラーとする。正式なコマンド名/引数/IDは未確定。[確定フローと残事項](USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Acquired_Value_Write_Requirement_Rev0.md)。以下の既存コマンドが実装変更済みという意味ではない。







通信仕様基準: `reference/RW11用電源通信仕様書r1.pdf`（GVT-284454-001-00、初版 2026/9/4）。基準切替日: 2026-09-07。D6は過去比較用。未確定事項・暫定値は引き続きOpen Issuesに従う。 ただしD0のT2のみ、2026-11-11ユーザー指定により通信r2事前確認版p.17／28の300msを採用。r2の他項目は一括採用しない。



Revision: Rev.0







## 1. 共通原則



- 物理通信条件: ATE UART0はGP0=TX／GP1=RX、57600bps、8N1。NF55G UART1の38400bps／8E1とは独立設定する。ATE側のUARTも同一条件に合わせる。



- ATE UARTの要求終端はCR、LF、CRLFをすべて受理する（2026-11-10ユーザー指示により変更）。CRまたはLFで直ちに行を確定し、空のCR／LFは応答せず無視する。分割CRLFでも二重実行しない。応答終端は`src/config.py`の`ATE_RESPONSE_TERMINATOR`で`"CR"`／`"LF"`／`"CRLF"`から選択する。初期値は`"CR"`（2026-11-13ユーザー指定、PIA5100の終端CRに合わせる）。変更後はPicoを再起動する。EOIはGPIB側の信号であり本UART設定の選択肢に含めない。PIA5100／ATE側のEOI条件は別途照合する。



  ホストは応答完了後に次コマンドを送る。開発受信上限は512文字、保留8コマンド。



- ATE 応答は半角 ASCII 英数字、および 10 進数値（小数点・符号可）。



- HEX/BIN 取得値は必要に応じ 10 進表記へ変換。



- FD は例外で 32 byte を 64 ASCII HEX のまま返す。



- 個別 Query は Cache のみ参照し NF55G 通信を行わない。



- Control command の `OK` は Protocol Transaction 成功のみを意味する。



- 製品動作成立確認は ATE が `STATUS_REFRESH` + 外部測定で行う。







## 2. Refresh / Read



| ATE | NF CMD | T2 | Cache | 備考 |



|---|---|---:|---|---|



| DATA_REFRESH | D0 | 300ms | DATA | D0 327 chars、2026-11-11ユーザー指定によりr2を部分採用 |



| STATUS_REFRESH | D1 | 100ms | STATUS | Status 15 chars |



| INFO_REFRESH | D5 | 100ms | INFO | MFG50 + PARAM50 |



| D2_REFRESH | D2 | 100ms | D2 | 量産原則未使用 |



| D3_REFRESH | D3 | 200ms | D3 | LIFE_CALC clear 副作用 |



| D4_MAINT_READ | D4 | 100ms | D4 | 量産では使用しない（2026-11-09ユーザー指定）。AC_FAIL_COUNT clear 副作用 |



| AR_REFRESH（未実装） | AR | 100ms（有効ACK受信後） | AR（未実装） | OI-12は2026-11-26承認で解決済み。AR_REFRESH／AR Cache Queryの未実装とは別管理 |



| FD_READ_xxxxxx | FD | 100ms | FD | 6 hex address |



| EL_REFRESH_01/09/17/25 | EL | 100ms | EL block | 8 records/block |



| OL_REFRESH_01/09/17/25/33/41/49/57 | OL | 100ms | OL block | 8 records/block |







### D0/D1/D5 Host実装状況（2026-11-07）







- `DATA_REFRESH`（D0）、`STATUS_REFRESH`（D1）、`INFO_REFRESH`（D5）と、第4節～第6節の個別Queryを共通Command Coreに実装済み。



- D0はNF CMD `D0`、DATAなし、T2=300ms（2026-11-11改訂）、応答DATA 327文字。完全Decode後にDATA CacheのみをVALIDにする。



  D0内STATUSはraw保持、Manufacturing/Parameterもraw保持とし、STATUS/INFO Cacheへ昇格しない。



- D0の各DATA QueryはDATA Cacheのみ参照し、自動Refreshしない。未取得・INVALID時は`ERR:CACHE_INVALID`。



- OI-03は未解決。PicoはD0後のCHARGE_END等の製品側副作用を推測・抑止・補正しない。ATE/設計側がr1/final FWとの整合を確認する。



- 引数なし。余分な引数・`=`指定は `ERR:UNEXPECTED_PAYLOAD`（Cache変更・送信なし）。



- Refreshは対象Cacheを先にINVALIDにし、D0=327文字/T2=300ms、D1=15文字/T2=100ms、D5=100文字/T2=100msで通信する。



  完全Decode後のみ対象CacheをVALIDにし `OK` を返す。失敗時に旧値は復元しない。



- 個別QueryはCacheのみ参照。INVALID時は `ERR:CACHE_INVALID`。



  STATUSは `0`/`1`、INFOの数値は10進数、製造ASCII textは先頭ゼロを保持する。



- 通信未接続は `ERR:NF55G_NOT_CONNECTED`、Decode失敗は `ERR:DECODE`。



  NF55Gエラー/timeout等は `ERR:<transaction.error>`。HWE時はDATA/STATUSもINVALID。



- ATE受信ループ、Pico時計、EB、実SD統合コードはHost/Mockで検証済み。



  最終firmware経由の実機検証は別途必要。実機送信Gateは変更しない。







### D2_REFRESH Host実装状況（2026-11-07）







- `D2_REFRESH` は引数なしでNF CMD `D2`、T2=100ms、応答DATA 30文字として実装。



- 開始時にD2 CacheをINVALIDにし、完全なOFF_PERIOD Decode成功後だけD2 CacheをVALIDにする。



  D2のProtocol SUCCESS時はCache Masterに従いDATA CacheをINVALIDにする。ambiguous failure時もD2/DATAをINVALIDにする。



- `decode_d2` はr1 §13.5.1(1)のPS_OFF期間更新条件をそのまま適用し、値の補完・更新推測をしない。



- D2個別QueryのATE名・応答契約は本Masterで未定義。既存DATA QueryをD2 Cache参照へ流用せず、正式名が決まるまで追加しない。



- Host/Mock検証はD2フレーム、DATA長、T2、Cache invalidation、Decode/ambiguous failureを対象とする。実機HILはコード同期・配置後に別途行い、結果値による製品PASS/FAIL判定はしない。







### D3_REFRESH / D4_MAINT_READ Host実装状況（2026-11-07）







- `D3_REFRESH` はNF CMD `D3`、T2=200ms、応答DATA 21文字、`D4_MAINT_READ` はNF CMD `D4`、T2=100ms、応答DATA 212文字として共通Dispatcherへ実装。



- Refresh開始時に各対象CacheをINVALIDにし、完全Decode成功後のみD3/D4 CacheをVALIDにする。D3/D4のSUCCESSまたはambiguous failureでは仕様表どおりDATA CacheをINVALIDにする。



- D3/D4専用のATE個別Query名・応答契約は未定義のため追加しない。D3のLIFE_CALC clear、D4のAC_FAIL_COUNT clear副作用を前提に、必要時のみ明示Refreshする。



- Host/MockでATE入口、NF CMD、T2、応答長、Decode、Cache invalidation、Decode/ambiguous failureを検証。Pico配置および実機HILは未実施。







## 3. Control / Set



| ATE | NF CMD | NF DATA | T2 | Success invalidation | Post check |



|---|---|---|---:|---|---|



| PARAM_<ITEM>_<VALUE> | SP | 50 chars | 100 | DATA/STATUS/INFO | INFO_REFRESH |



| PARAM_RESET | RP | none | 100 | DATA/STATUS/INFO | INFO_REFRESH |



| ERP_SET_1_0 | SE | 1000 (BURST=1, PS_OFF_CHARGE=0, reserve=00) | 100 | DATA/STATUS | STATUS_REFRESH + 外部測定 |



| ERP_SET_0_0 | SE | 0000 (BURST=0, PS_OFF_CHARGE=0, reserve=00) | 100 | DATA/STATUS | STATUS_REFRESH + 外部測定 |



| ERP_SET_0_1 | SE | 0100 (BURST=0, PS_OFF_CHARGE=1, reserve=00) | 100 | DATA/STATUS | STATUS_REFRESH + 外部測定 |



| ERP_SET_1_1 | SE | 1100 (BURST=1, PS_OFF_CHARGE=1, reserve=00) | 100 | DATA/STATUS | STATUS_REFRESH + 外部測定 |



| CLOCK_SYNC | SC | YYMMDDHHMMSS | 100 | DATA/STATUS | DATA_REFRESH |



| QR_WRITE <取得ID> | SS | 50 chars（UNIT_REV／UNIT_LOT／UNIT_SERIALの3欄更新） | 100 | DATA/INFO | INFO_REFRESH |



| LIFE_SET_<VALUE> | SL | 3 chars + reserve | 100 | DATA | DATA_REFRESH |



| BATT_CHECK_START | BC | 1 | 6000 | DATA/STATUS, BC refreshed | BC queries |



| BATT_CHECK_STOP | BC | 0 | 6000 | BC/DATA/STATUS | STATUS_REFRESH |



| CHARGE_ON | CN | 1 | 100 | DATA/STATUS | STATUS_REFRESH + ext current |



| CHARGE_ON_STOP | CN | 0 | 100 | DATA/STATUS | STATUS_REFRESH + ext current |



| CHARGE_OFF | CF | 1 | 100 | DATA/STATUS | STATUS_REFRESH + ext current |



| CHARGE_OFF_CLEAR | CF | 0 | 100 | DATA/STATUS | STATUS_REFRESH + ext current |



| BACKUP_ENABLE | BE | none | 100 | DATA/STATUS | STATUS_REFRESH + ext 12V |



| BACKUP_OFF | BF | none | 100 | DATA/STATUS | STATUS_REFRESH + ext 12V |



| OUTPUT_RESTART | OR | none | 100 | DATA/STATUS | STATUS_REFRESH + ext 12V |



| CLEAR_ALL | CD | 0 | 500 | DATA/STATUS/BC | DATA+STATUS_REFRESH |



| CLEAR_POWER | CD | 1 | 500 | DATA/STATUS/BC | DATA+STATUS_REFRESH |



| CLEAR_BATT | CD | 2 | 500 | DATA/STATUS/BC | DATA+STATUS_REFRESH |



| CLEAR_LOG | CL | none | 1000 | all EL/OL | EL/OL refresh |



| AD_<TYPE>_<POINT>_<VALUE> | AD | 10 chars | Open Issue | DATA/AR | AR_REFRESH |



| FW_UPDATE | FU | BLOCKED | - | none | ERR:FU_DISABLED |







### CLOCK_SYNC Host実装（2026-11-07）







- `CLOCK_SYNC YYMMDDHHMMSS`（または `CLOCK_SYNC=YYMMDDHHMMSS`）はATEが明示する10進日時を使用する。PicoのRTCを変更・自動参照しない。



- 年・月・日・時・分・秒の各10進値を2桁ASCII HEXへ変換し、SC DATAに格納する。例: `260102030405` -> `1A0102030405`。正常応答DATAは0文字、T2=100ms。



- 日時の構文と暦を検証する。成功時または成否不明時はDATA/STATUSをINVALIDにし、Control応答をCacheへ昇格しない。自動Refreshは行わない。



- SCは時刻のずれをAC OFF時間として計算する。過去時刻は製品側でパラメータエラーとなる仕様のため、実機送信時刻と影響を担当者が確認する。



- Host/Mock検証対象。Picoへの配置およびSC実機送信は未実施。







## 4. DATA Cache Query



- NF55_DATE?



- NF55_TIME?



- NF55_DATETIME?



- VOUT12?



- IOUT12?



- BATT_VOLT?



- CHG_VOLT?



- CHG_CURR?



- BATT_CURR?



- BATT_SOC_WH?



- BATT_SOC_MAH?



- BATT_TEMP?



- ADU_TEMP?



- BBU_TEMP?



- FAN_RPM?



- FAN_LEVEL?



- AC_OFF_HOUR?



- PS_OFF_HOUR?



- AVE_OFF_TEMP?



- OFF_CHARGE_HOUR?



- AVE_CHARGE_TEMP?



- OFF_CHARGE?



- OFF_BATT_DEG?



- CHARGE_DATA?



- CHARGE_END?



- LIFE_BATT_CHARGE?



- LIFE_BATT_TEMP?



- LIFE_BATT_DEG?



- TOTAL_ADU_TEMP?



- TOTAL_ADU_HOUR?



- AC_FAIL_COUNT?



- AC_LOW_COUNT?



- BACKUP_COUNT?



- BATT_DEG_TOTAL?



- TOTAL_BATT_HOUR?



- BATT_DISCHARGE_COUNT?



- BATT_CHARGE_COUNT?



- BATT_TTL_DISCHARGE?



- BATT_TTL_CHARGE?



- TOTAL_BATT_TEMP?



- BATT_TEMP_AVE?



- BATT_TEMP_MAX?



- BATT_TEMP_MIN?







## 5. STATUS Cache Query



- PS_ON?



- BURST_ON?



- BURST?



- PS_OFF_CHARGE?



- RESTART_READY?



- BACKUP_READY?



- CHARGE_READY?



- BATT_CHECK_RUN?



- CHARGE_OFF_STATUS?



- CHARGE_ON_STATUS?



- BATT_ON?



- BATT_LOW?



- S_CHARGE_ON?



- CHARGE_OK?



- CHARGER_ON?



- FAN_WNG?



- ADU_TEMP_WNG?



- OC_OFF_H?



- PFC_OV?



- FAN_FAIL?



- BBU_TEMP_WNG?



- BBU_FAIL?



- CHG_LV?



- CHG_OV?



- CHG_OC?



- BATT_TEMP_WNG?



- BATT_TEMP_ALM?



- BATT_LV?



- BATT_OV?



- BATT_LIFE?



- BATT_MCN?



- BATT_P_FAIL?



- BATT_DCN?



- 12V_OV?



- 12V_LV?



- 12V_OC?



- 12V_OC_OFF_L?







## 6. INFO Cache Query



- FW_REV?



- UNIT_REV?



- UNIT_LOT?



- UNIT_SERIAL?



- ADU_REV?



- ADU_LOT?



- ADU_SERIAL?



- BBU_REV?



- BBU_LOT?



- BBU_SERIAL?



- PS_ON_BACKUP?



- AC_LINK?



- AUTO_CHARGE?



- EVENT_ENABLE?



- MAX_BACKUP_TIME?



- MIN_BACKUP_TIME?



- RESTART_TIME?



- BATT_LOW_THD?



- BATT_CAP_MAH?



- BATT_CAP_WH?



- CHG_IR_THD?



- BATT_WNG_THD?



- BATT_ALM_THD?



- ADU_TEMP_THD?



- BBU_TEMP_THD?



- FAN_WNG_THD?







## 7. BC Cache Query



BC_MODE?, BC_V1?, BC_V2?, BC_I1?, BC_I2?, BC_TEMP?, BC_SOC?, BC_IR?







## 8. AR Cache Query



- AR_DISCHG_I_A_ADC?/REF?, B_ADC?/REF?



- AR_BATT_V_A_ADC?/REF?, B_ADC?/REF?



- AR_ACDC12V_V_A_ADC?/REF?, B_ADC?/REF?



- AR_BATT_CHG_A_ADC?/REF?, B_ADC?/REF?



- AR_12VOUT_V_A_ADC?/REF?, B_ADC?/REF?







## 9. EL/OL Query



Pattern:



- EL_<NN>_DATEHOUR? / EL_<NN>_ID?, NN=01..32



- OL_<NN>_DATEHOUR? / OL_<NN>_ID?, NN=01..64







No log:



- DATEHOUR -> 00000000



- ID -> 255







## 10. RTC / Diagnostic / Logger



RTC_DATE?, RTC_TIME?, RTC_DATETIME?, RTC_SET_YYYYMMDD_HHMMSS, RTC_CHECK?



*IDN?, PICO_SELF_CHECK?, NF_COMM_CHECK?, COMM_STATUS?, RETRY_COUNT?



TEST_START, TEST_END, LOG_CONT_START, LOG_CONT_STOP







### 2026-11-11 TEST_START再受付による試行分離







- 試験中のTEST_STARTは、通信待機時に前試行のQueueを排出・flush・close・命名して新試行を開始する。前試行の終了区分はNEXT_TEST_STARTとし、製品FAILや実際の停止理由を推定しない。



- 受付ごとにT000001等の試行IDを付け、1試行1CSVとする。引数なしSTARTの再送も新たに受付すれば別試行。通信busy、保存中の通信検出、連続ログ中はERR:BUSY。拒否時は新試行を開始しない。



- 新試行ではQR受信状態・ログ用S/N・全製品Cacheを失効する。自動Refresh・SSは行わない。QR再取得は当該試行で実施する。



- OKは試行受付を示し、保存成功を保証しない。SD異常時も試行IDは分けるがCSV作成は保証できない。再START途中の自動SD再認識は行わない。



- 直前完了試行のTEST_LOGGER／TEST_LOG_DROPは新STARTでも保持し、次の試行完了時に更新する。logger.last_test_idとRAM履歴で試行を対応付ける。



- Host／Mock284件成功。修正版のPico配置・実機Timingは未確認。[実装記録](Test_Interruption_20261111/Implementation_20261111.md)。SS開発は保留。



SD_STATUS?, SD_USAGE?, LOG_DROP_COUNT?, SD_REINIT







## QR読取の追加要件（2026-09-18、未実装）



- ATEが発行する読取開始はPico専用コマンドとする。正式コマンド名・引数・応答・待ち時間はOI-23で管理する。



- 開始指示後、QRリーダ → かんたんUSBホスト HIDキーボード用 → Picoの経路で読み取り、PicoにCacheする。



- 読取完了からNF55G書込みを自動起動しない。後続のATE指示でCacheをNF55Gへの書込みに利用する。



- QR情報の書込みはNF55GのSSコマンドに紐付ける（ユーザー指定）。保存Cache名は後日決定し、SS DATAへの詳細対応を具体化する。ATEの明示書込み指示を必要とし、FU禁止は継続する。



- 詳細: [QR読取要件](QR_Reader_Requirements.md)。







### 工程分離と異常返却（2026-09-18追加、未実装）



コマンド案は QR_SCAN → QR_GET → QR_PARSE → QR_DATA → 既存NF55G WRITE → 必要時に既存NF55G READ → QR_VERIFYまたはATE照合。



QR_PARSEでフィールド分解と桁数・文字種・範囲検証を行い、QR_DATAでATEが内容を確認した後、ATEの明示指示で変換・書込みを実行する。



QR_GET/QR_DATAは保持情報を返し、自動読取・自動Refreshを行わない。QR_VERIFYを採用する場合も明示読出し済みの値と比較する。



各工程の異常はATEへエラーコードを返す。正式名称、応答形式、エラーコード表と照合担当はOI-23で確定する。







### SET_SERIAL画面による過去のSS書込み対象記録（現行は冒頭の3欄確定を適用）



生産LOT・生産年月・S/N情報の書込み範囲は画面のUNIT_REVからBBU_SRLまで。SS対象はUNIT_REV/UNIT_LOT/UNIT_SERIAL、ADU_REV/ADU_LOT/ADU_SERIAL、BBU_REV/BBU_LOT/BBU_SERIALの9項目。画面のSRL表記は既存SERIAL項目に対応する。FW_REVISIONはFW書き込み仕様書のREVSIONとの一致照合のみとし、書込み対象に含めない。ATEが明示INFO_REFRESHを実行した後、FW_REV?で読出し値を取得する。比較元の仕様書・期待値・比較規則・照合担当はOI-23で確定する。



QR値からの変換、各値の取得元、SS DATA詳細は[QR読取要件](QR_Reader_Requirements.md)とOI-23で管理する。







QRのREVは製品REVで、SSのUNIT_REVに対応する。FW_REVISIONとの照合値には使用しない。QRの3桁からUNIT_REVの4桁への格納規則はOI-23で確定する。







## 2026-09-26 QR単独受信試験（正式APIとは別）



今回の試験ではQR_SCANでPico受信を開始し、35文字+LF/CRLFを受信後に自動分割して試作用RAM CacheとREPLへ出力する。以前のQR_PARSE工程分離案の本番採否は保留。



試作用コマンド: QR_SCAN、QR_STATUS?、QR_GET、QR_DATA、QR_CANCEL。ATE終端はCRLF。詳細は[試験手順](QR_Receive_Test.md)。本番dispatcherには未登録。NF55Gコマンド送信機能なし。







## SD復帰の試験期間制約（2026-11-09）







TEST_START～TEST_END（ログ開始失敗時を含む）および連続記録中のSD_REINITはERR:BUSYを返す。TEST_END／LOG_CONT_STOP後の自動再認識は、ATE応答・待ち要求の処理後に連続250 msの通信待機を確認して1回だけ行う。2026-11-09②③要求によりTEST_START／TEST_ENDはSD異常でも試験受付・終了のOKを返す。保存異常はTEST_END最終段のSelf CheckとPICO_SELF_CHECK?で報告し、NF55G通信は継続可能。復帰結果はSD_STATUS?で確認する。フォーマットは実行しない。詳細は[Logger / SD仕様](Logger_SD_Spec.md)を参照。







## 試験終了時の装置自己診断（2026-11-09）







TEST_START後にQRを読み、試験終了のTEST_ENDで最終Self Checkを実行する。PICO_SELF_CHECK?には既存のATE_UART／NF55_UART／RTC／LOGGERに加え、試験終了後はTEST_LOGGER（その試験のSD保存状態）、TEST_LOG_DROP（OKまたは破棄件数）を含める。NGは装置異常であり製品FAILではない。復帰後および次のTEST_STARTでも直前完了試行の異常を保持し、次の試行完了時に更新する（2026-11-11変更）。TEST_START／TEST_ENDのOKはログ保存成功や製品PASSの意味ではない。







ログ名は日時を基本とし、試験中に取得したQRの末尾6桁の数字S/Nを終了時に付加する。正式QR取得コマンド・物理入力はOI-23で引き続き管理し、今回新設しない。







## 2026-11-09 D4運用とCLEAR試験







D4は副作用のため量産では使用しない。D4-TIM-01は未解決のまま保守課題として保持し、CLEAR試験を優先する。CLEAR_ALL／POWER／BATTはCDのDATA0／1／2、T2=500ms。CLEAR_LOGはCLのDATAなし、T2=1000ms。r1 p.35に従い正常応答はどちらもDATA0文字。成功と成否不明時は既存Cache規則に従い無効化し、応答から昇格しない。CDで満充電情報等が初期化され初期充電が動作し得るため、今回ユーザー確認済みのバッテリ未接続条件で通信試験する。







2026-11-09 CLEAR実機結果: POWER／BATT／ALL／LOGの4種がOK、19／19／20／19ms、再送0、BCC一致。CD後のDATA／STATUS無効化、CL後の全EL／OL無効化と96件の空ログ表現を確認。CLEAR_ALLは先行個別消去後の0維持を確認したもので、単独非ゼロ値消去は未検証。Host／Mock全203件合格。詳細・制限はReal_Hardware_Test_Log.md。







2026-11-09 PARAM_SET実機前準備: r1 p.19のSP正常応答DATA0文字をDispatcherで厳密検証する。非空応答のplain NAK・最終FRAME異常、SQE、ACK_TIMEOUTとDATA/STATUS/INFOの無効化／保持をHost試験へ追加。今回の試験はD5の現行設定RAW50文字を同値で書き戻す。RPは別段階。







2026-11-09 PARAM_SET同値書戻し実機結果: 現行D5の設定RAW50文字をreserve込みで退避・同値送信し、SP正常応答DATA0文字、72ms、BCC一致、再送0を確認。INFO/STATUS無効化と再取得後の設定・製造情報の完全一致を確認。ユーザー報告は出力変化・瞬断・再起動なし（電圧数値未提示）。ログ3本をtemp直下へ順次コピー。Host／Mock全206件成功。設定の実変更・保持・RPは未確認。詳細はReal_Hardware_Test_Log.md。







2026-11-09 PARAM_RESET準備: r1 p.21に従いRP正常応答DATA0文字をDispatcherで厳密検証。空応答・T2=100ms、非空応答plain NAK、SQE、ACK_TIMEOUTとCache規則を回帰試験に追加。現在のD5 RAW50文字を退避→RP初期値読出し→元RAWをSPで復元→完全一致確認の順で実機試験する。RESETは全項目を数値0にする意味ではなく、電源初期値へ戻す。







## 2026-11-09 SET ERP Host実装







- r1 p.21のSET ERPに基づき、ATE入口は `ERP_SET_0_0`／`ERP_SET_1_0`／`ERP_SET_0_1`／`ERP_SET_1_1` の全4種を実装。いずれも引数なし。前の数字がBURST、後ろの数字がPS_OFF_CHARGEで、毎回両設定を指定する。



- NF CMDはSE、DATAはASCII 4文字の0000／1000／0100／1100、T2=100ms。正常応答DATAは状態情報15文字として厳密に長さを確認する。



- 正常終了またはambiguous時はDATA／STATUSだけをINVALIDにする。SE応答の状態情報をSTATUSへ昇格せず、自動Refreshしない。SQE／PMEでは既存Cacheを保持する。



- OKはProtocol Transaction成功のみ。設定確認は明示STATUS_REFRESH後のBURST?／PS_OFF_CHARGE?で行う。BURST_ON?はBURST入力信号の受信状態で、実際のバースト有無に依存しない（r1 p.30）。実動作成立は外部測定で確認し、製品PASS／FAILはATE側で判断する。



- Host／Mock専用試験はtests/test_erp_commands.py。Picoへの配置およびSample併用の実機試験は未実施。







### ERP DATA各桁と追加条件の原典照合（2026-11-09）







確認事実（r1 p.5、§8.3 p.21）:







| 左からの位置 | 項目 | 意味 |



|---|---|---|



| 1文字目 | BURST | 0=バースト動作無効、1=有効 |



| 2文字目 | PS_OFF_CHARGE | 0=PS_OFF時の充電無効、1=有効 |



| 3～4文字目 | RESERVE | 00を送る。動作設定項目ではない |







- 4文字はASCII（ルール①）。1000は31h 30h 30h 30h、0000は30h 30h 30h 30h。整数の桁・上位下位や、1バイトの4ビットを表す0000とは異なる。配列は仕様表の順序に従う。予約領域へデータがあっても製品は無視する仕様だが、治具は規定どおり00を送る。



- 1000はBURST=1・PS_OFF_CHARGE=0であり、p.21の低消費電力設定条件を同時に指定する。0000は両方を無効にし、PS_OFF充電を有効へ戻す操作ではない。



- 仕様上の組合せは0000／0100／1000／1100。p.21の初期値欄はBURST=1、PS_OFF_CHARGE=1（組合せ1100）。現在の実値を初期値と推定してはならない。ユーザーの追加実装指示により、ATE実装は0000／1000／0100／1100の全4組合せに対応。







追加設定・動作確認（確認事実）:







- r1 p.21は低消費電力状態にする設定としてBURST有効・PS_OFF_CHARGE無効を指定。p.43（RW11動作概要・参考）にも、DeepsleepをEnableとして消費電流を抑える場合はPS_OFF_CHARGE無効とする記載がある。2文字目は今回の1000へ既に含まれるため、これを別のSPコマンドで設定する必要を示す記載はない。



- p.17のSEはPS_OFF受付可、バックアップ中受付不可、T2=100ms。p.18ではバックアップ中のSQEと設定値のPMEを規定。SEの前にSC／RP／CN／CFを必須送信する記載は確認できない。p.17のSC完了待ち注記はD2の条件であり、SEへ流用しない。



- p.29～30ではBURSTは有効設定、PS_OFF_CHARGEは有効設定、BURST_ONは外部BURST信号の受信状態。BURST_ON=1だけで実際のバースト動作成立と判定しない。







推測・未確認:







- 低消費の実動作には外部信号・PS_ON／PS_OFF・負荷などの条件が関係し得るが、今回確認した通信仕様ではBURST入力の必要論理・極性、負荷しきい値、遷移時間、消費電力の合否値を確定できない。最終NF55G製品仕様とSampleの試験条件を設計側に確認する（ERP-CONDITION-01）。



- 元設定のPS_OFF_CHARGE=1を復元する場合や充電許可の比較にはERP_SET_0_1／ERP_SET_1_1を使用できる。充電許可は実際の充電開始を保証せず、CHARGE_OFFの解除にもならない。復元は保存したBURST／PS_OFF_CHARGEに対応するコマンドをATEが明示実行する。実機送信は未実施。



- ソフトウェアの1000／0000／0100／1100配置は原典と一致する。実機低消費動作・設定保持・Sample比較は未確認。







## 2026-11-09 EL／OL／FD Host実装と実機デバッグ予定







ユーザー指示により読出しを優先実装。Pico配置と実機デバッグは後日ERP全4種とまとめて実施する。今回はHost／Mockのみで、製品への送信は行っていない。







- EL_REFRESH_01／09／17／25、OL_REFRESH_01／09／17／25／33／41／49／57を正式ATE入口へ実装。引数なし。ATE名の開始番号は10進（17）で、NF DATAはルール②のASCII HEX（11）に変換。T2=100ms、応答82文字、START_NO一致を検証する。



- EL_01～32／OL_01～64のDATEHOUR?／ID?は対応する8件ブロックCacheだけを参照。日時は各欄のHEXを10進YYMMDDHHへ変換し、IDは10進。空履歴は00000000／255。別ブロックを自動取得しない。製品の閏日記録や時刻誤差をPicoが補正しない。



- FD_READ_xxxxxxは6桁ASCII HEXアドレスをそのままFDへ送信。T2=100ms、応答64文字を全桁HEX検証。FD_DATA?はFD Cacheの64文字を大文字小文字・先頭ゼロを含め保持して返す。FD Cacheは最新の1回分で、開始時に旧値をINVALIDにする。



- FD_DATA?を正式Queryとして本Masterへ追記。FUへの連携、アドレス丸め・範囲外のFF補完・自動Refreshは行わない。FDの範囲外挙動はOI-10継続。原典のFD／F0表記不一致はREAD-FD-01へ記録し、設計確認前の実機送信を保留する。



- Refresh開始時に対象のみINVALID。完全Decode後のみ対象をVALIDにし、失敗時は旧値を戻さない。HWEではDATA／STATUSもINVALID。CLの成功／ambiguousでは全EL／OL CacheをINVALIDにする既存処理を共用する。



- AR_REFRESH／AR Cache QueryはOI-04／20等の仕様確定待ちで未実装。OI-12（AR T2）は2026-11-26承認で有効ACK受信後100msに解決済みであり、未確定理由には含めない。現行の明示AR_READもこの100msを使用し、AR Cacheへ昇格しない。D2／D3／D4専用Queryは未定義のまま追加しない。



- Host／Mock全233件合格。詳細: tests/test_log_fd_read_commands.py、temp/read_commands_host_mock_20261109_run01.log。実機結果とは区別する。







## 2026-11-09 項目別PARAM設定のHost実装







形式: PARAM_<ITEM>_<VALUE>。VALUEは符号なしASCII 10進整数で、コマンド名内に指定する。追加引数・=指定・小数・符号・HEX表記は拒否する。先頭ゼロは許容する。







| ITEM | VALUEの範囲（10進整数） | 意味・単位 |



|---|---|---|



| `PS_ON_BACKUP` | 0～1 | 0=無効、1=有効 |



| `AC_LINK` | 0～1 | 0=無効、1=有効 |



| `AUTO_CHARGE` | 0～3 | 0=無効、1～3=有効レベル |



| `EVENT_ENABLE` | 0～1 | 0=無効、1=有効。原典EVENTのATE名 |



| `MAX_BACKUP_TIME` | 0～14 | 分。0=無制限 |



| `MIN_BACKUP_TIME` | 0～254 | 秒 |



| `RESTART_TIME` | 0～254 | 秒 |



| `BATT_LOW_THD` | 0～100 | ％。0=電源初期値 |



| `BATT_CAP_MAH` | 0～65534 | mAh。0=電源初期値 |



| `BATT_CAP_WH` | 0～254 | Wh。0=電源初期値 |







- 例: PARAM_AUTO_CHARGE_2、PARAM_MIN_BACKUP_TIME_15、PARAM_BATT_CAP_MAH_4900。原典EVENTは既存INFO Query名と同じEVENT_ENABLEを使用し、PARAM_EVENT_1という別名は追加しない。



- r1 p.19に基づき、指定項目だけを規定幅のASCII HEXへ変換し、未指定16項目領域を各欄最大値F～FFFF（変更なし）、予約18文字を0として合計50文字のSP DATAを作る。現在値を読み出して再構成せず、Cache未取得でも実行可能。自動D5は送らない。



- T2=100ms、正常応答DATA0文字、成功／ambiguous時にDATA／STATUS／INFOをINVALID化。明示INFO_REFRESH後、<ITEM>?で設定値を確認する。INFOの再取得だけではDATA／STATUSを更新しない。



- 仕様上の保護設定BATT_WNG_THD／BATT_ALM_THD／ADU_TEMP_THD／BBU_TEMP_THD／FAN_WNG_THDは項目別入口でERR:PARAMETER_PROTECTEDとして無送信拒否。CHG_IR_THDはPARAM-IR-01確認待ちでERR:PARAMETER_UNCONFIRMED。通常10項目以外は追加しない。



- 範囲外はERR:PARAMETER_RANGE、整数形式不正はERR:PARAMETER_VALUE、未知項目はERR:PARAMETER_UNKNOWN_ITEM、項目形式不正はERR:PARAMETER_FORMAT、余分な引数はERR:UNEXPECTED_PAYLOAD。いずれもCache変更・送信なし。



- 原典0の特別意味を別値へ置換せずそのまま送る。例えばBATT_LOW_THD=0を50へ自動変換しない。保護・充電・バックアップの製品動作成立をPicoで判定しない。



- 既存PARAM_SETの50文字一括方式とPARAM_RESETの契約は変更しない。項目別設定のHost／Mockを確認済み、Pico配置・実機送信は未実施。







2026-11-10実機結果追記: 通常10項目について各1代表値への変更→明示D5読戻し→元値復元を確認。設定試験の実行日時は11月9日18:08～18:09 JST、翌日の継続作業でログ解析・現在値再照合まで完了。対象欄以外のRAWを維持し、各復元後D5全100文字が一致。SP20件・D5 21件は正常、再送0、ログ破棄0。ATE最短間隔101.0453ms。上記「実機送信未実施」は実装時点の履歴であり、本追記で代表値試験まで確認済み。全境界値、実動作、電源切入保持は未確認。[項目別PARAM実機記録](Parameter_Item_Hardware_Test_20261110.md)。







## 2026-11-09 バッテリ診断BC Host実装







- r1 p.26の評価用コマンド。BATT_CHECK_STARTはBC DATA1、BATT_CHECK_STOPはBC DATA0。両方T2=6000ms、正常応答DATA30文字を検証する。STOPの空応答を受理する暫定FW吸収は行わない（OI-06継続）。



- STARTは送信前・未接続エラー前に旧BCをINVALIDにし、失敗しても戻さない。正常Transaction後にDATA／STATUSをINVALID、全30文字HEX検証と8結果項目のDecode完了後のみBCをVALIDとする。Decode失敗でもDATA／STATUSはINVALIDを保持。



- STOP成功／ambiguousはBC／DATA／STATUSをINVALID。STOP応答の診断データは完全性を検証するがBC CacheをVALIDにしない。SQE／PME／CME等の明確な拒否では、STARTのBC以外のCacheを保持し、STOPは従前Cacheを保持する。



- BC_MODE?／BC_V1?／BC_V2?／BC_I1?／BC_I2?／BC_TEMP?／BC_SOC?／BC_IR?はBC Cacheのみ参照し、自動Refreshも自動STARTも行わない。D0の寿命診断欄をBC Cacheへ昇格しない。



- MODEは受信1桁HEXを10進へ変換。0=データなし、1／2=充電測定、3=BC測定、11／12／13=各取得エラー（r1 p.40）。MODE13の詳細はOI-07継続。PicoはMODEで製品PASS／FAILを判定せず、受信した非ゼロ値を0へ補正しない。MODE取得エラーでもProtocol成功ならOKを返す。



- V1／V2はV、I1／I2はA（各RAW整数を1000で除算）、TEMPはsigned ℃、SOCはsigned ％、IRはmΩ。値や範囲をPicoで合否判定しない。



- 放電中・充電中等の受付条件はr1 p.17／18／26で規定。PicoでCacheから製品受付可否を推測せず、NF55GのSQE／PMEを返す。AUTO_CHARGE無効でもBCは実行される仕様なので、事前設定変更やCN／CFの自動送信をしない。



- Transactionは常に1件。STOPは処理中のSTARTへ割り込む緊急停止機能ではなく、通信完了後の別要求として扱う。ATEは応答完了後に次を送信し、6秒T2と規定再送を考慮したATE側timeoutを設定する。



- 全256件Host／Mock成功。Pico配置・実機送信・バッテリ接続評価は未実施。実機前の条件確認とOI-06／07の設計確認を残す。







## 2026-11-09 寿命情報設定SLの正式実装







2026-11-10実機確認: LIFE_SET_123による12.3％設定と、LIFE_SET_RAW=00000000による元値0.0％復元を、新規D0積算RAW000→07B→000で確認。SL正常応答DATA0文字、各46ms、cmd/rsp retry0、DATA無効化、STATUS／INFO維持、CSVのSD/PC SHA-256一致を確認。OFF期間欄はSLで変化し、寿命値の復元後も元に戻らない。通常値1点の確認であり、範囲外・不正RAW・4095・電源保持・製品動作は未確認。OI-08はOpen継続。[実機結果](Life_Set_Hardware_Test_20261110.md)。以降の未配置・未送信表記は実装時点の履歴。







- LIFE_SET_<VALUE>: 符号付き10進整数（0.1％単位）→最小3桁大文字HEX＋予約00000。0～4095検査・4095禁止・丸め・切捨てなし。123→07B00000、4095→FFF00000、4096→100000000（9文字）、-1→-0100000。不正数値書式と余分な引数は拒否する。



- LIFE_SET_RAW=<ASCII>: DATAを直接指定し、値・HEX・長さ・予約を検査しない。明示=の空DATAも送る。制御文字／非ASCIIはATE行・NFフレーム区切り維持のため拒否。共通ATE行長上限と行前後のstripは既存のまま。RAW内部空白は=形式で保持する。試験ロック・量産使用モード制限なし。



- 両入口ともSL、T2=100ms、正常応答DATA0文字。成功／ambiguousは既定どおりDATAだけINVALID、PME／SQE／CMEはCache維持。自動Refresh・値のCache反映・製品PASS／FAIL判定を行わない。



- r1 p.41の積算BATT_DEGを明示DATA_REFRESH→BATT_DEG_TOTAL?で確認。表示はRAW整数÷10、FFFは409.5。受理・PMEのどちらでも新規D0を読戻しに使う。設定値の根拠はD0積算欄で、LIFE_BATT_DEG?とは区別する。



- r1 p.23／32／39のOFF期間クリア条件を実機手順へ記載。元寿命値を戻してもOFF期間データは復元されない。試験準備でSC／D2／D3／D4を自動送信しない。



- OI-08継続、量産使用未確定。今回Pico追加配置・実製品送信なし。[実機試験手順](Life_Set_Hardware_Test_Procedure_20261109.md)を参照。











## 統合動作テストV2：20セット・全ATE 0.1秒・セット間10秒







- 最終ユーザー指定に合わせた別入口scripts/run_integration_sequence_v2.pyを追加。D0/D5全Query、全制御と履歴を継承し、RAM限定疑似QR→通常QR_WRITE→D5照合→元UNIT3欄SS復元→D5生100バイト一致を追加。保存済みFW・設定・通信deadlineは変更しない。



- 全ATE送信開始を最低0.1秒間隔とし、長い応答は完了を待つ。セット間10秒、指定20セット。試験異常で停止し、Issueを自動Closeしない。



- 新規V2 5件＋先行24件、Host/Mock29件成功。実施結果は[シーケンスV2](Integration_Sequence/V2/Sequence_V2.md)配下runsへ別保存。











## 2026-11-30 QRのID省略・直前情報方式







ユーザー指示によりQR_GET?／QR_DATA?／QR_WRITEはIDなしで現試行・直前QR_SCANの取得を処理する。ATEは取得IDの抽出・照合・返送不要。新形式の応答はOK:QR_GET:<原文>／OK:QR_DATA:<100桁HEX>／OK:QR_WRITE。既存ID付き形式は互換用に維持。QR_DATA?照会済み、取消/期限切れ/終了の失効、実行後消費、内部HOST遅着排除を維持。親Pico2台への反映を準備する。







[改良仕様・固定指令手順](QR_Latest_ATE_20261130_Rev0/Specification.md)、[全Host/Mockログ](QR_Latest_ATE_20261130_Rev0/Host_Mock_Tests.log)。











## 2026-11-30 DMM電源投入時の初回接続対策







EXT_QUERY/EXT_SENDの初回session未確立時だけH識別待ちを要求期限内で再照会する。Qは1回、ATE期限は延長しない。未送信期限はAMBIGUOUS=0で後続明示要求を許可。HOST FAULTやQ送信後の成否不明保持は維持。 [仕様・検証状況](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0/Report.md)。











## 2026-11-30 DMM起動待ち対策・全体電源投入3回確認







親COM14/2d35a1e11ac125e3とHOST BFCF2EDB84B0B37Fで全体OFF/ON3回、各回新nonce/READY・7355識別・F01成功。2回目初回2500msは未送信LINK_NOT_READYを観測、追加リセットなしで次の明示要求が成功。3回目初回10000msで初回成功。量産開始時の初回DMM識別はEXT_QUERY 10000 *IDN?、通常照会2500ms。全620回帰成功。機器コマンドの再送や曖昧FAULT解除は追加なし。COM7解放。実機の変更前全体電源症状との単一原因の断定や、別治具/片側起動の保証はしない。[受入結果](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0/Cold_Power_Acceptance_Rev1.md)。



