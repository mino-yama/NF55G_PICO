# NF55G試験治具 FW版数管理表

2026-12-02 AD_READ追加版 NF55G_Pico_20261202_AD_read_Rev0 を親Pico COM14へ3件配置。変更前53件退避、配置後/再起動後全53件SHA一致、個体設定保持。Host/Mock723件成功、実MicroPython隔離Mockで全10点の小数/CR・無通信・欠落時エラーを確認。実アプリAD_READ受理確認（現在試行外）。製品コマンド送信なし、SD OK/drop0、通常アプリ再開・ポート解放。実製品成功AD後の値取得/ATE実線受入は未確認。[配置結果](AD_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。


2026-12-02 AD_READ_<回路> <A/B>を追加。同一試行/製品/点の直近正常AD応答calcを、丸めず単位なし小数文字列で返す。製品へのAD送信・再書込み・AR代用なし。保存値なしはERR:AD_CALC_UNAVAILABLE、試行外はERR:CAL_NO_ACTIVE_TRIAL。AR_READ実AR読出しは維持。関連IssueはOpen継続。[仕様](AD_Read_20261202_Rev0/Implementation_Rev0.md)。



2026-12-02 AR実読出し改版 NF55G_Pico_20261202_AR_NF_read_Rev0 を親Pico COM14へ1件配置。変更前52件退避・配置後/再起動後全52件SHA一致、個体設定保持。実MicroPython隔離Mockで全10点の小数点付き数値/CRと無丸めを確認。製品コマンド送信なし。再起動後SD OK/drop0、通常アプリ再開・ポート解放。配布時の未配置記載は履歴となる。ATE実線受入・AR内部小数保持等のIssueは継続。[配置結果](AR_NF_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。





2026-12-02 ユーザー指示：`AR_READ_<回路> <A/B>`を直近AD参考表示から実NF55G AR読出しへ変更。選択点の整数HEX REF8を丸めず単位なし小数点付き十進数（例1.0）で返す。ARにない小数桁の復元やAD calcによる代用は行わない。既存AR_NF_READ整数診断、試行/個体保護、ACK後T2=100msを維持。配布準備のみ・実機未配置。関連IssueはOpen継続。[仕様・検証](AR_NF_Read_20261202_Rev0/Implementation_Rev0.md)。





2026-12-02 AR参考表示改版 `NF55G_Pico_20261202_AR_calc_reference_Rev0` を親COM14へ3件配置。再起動後全51件SHA一致・個体設定保持、実MicroPythonで直近AD calcの参考表示・無通信・失効・数値/CRを確認。AR_READはLAST_AD_RESPONSE参考表示、実AR診断はAR_NF_READへ分離。再起動後SD CMD0失敗は電源再投入でOK/READY/drop0へ復帰（原因未解決）。新試行T001572のBATT_CHG B参考値804.11181640625を読取り確認し、試行を終了せず常駐復帰・ポート開放。[配置結果](AR_AD_Calc_Reference_20261202_Rev0/Deployment_Rev1/Deployment_Result_Rev1.txt)。





2026-12-02 ユーザーの参考確認用途によりAR_READを直近正常AD応答calcの小数参考表示へ変更。試行/製品/回路/点を限定し、NF55GへのAR送信なし。無効時ERR:AR_CALC_UNAVAILABLE、失敗・試行終了等で旧値を返さない。ログにLAST_AD_RESPONSE/NF55G_TX=0を明記。実NF55G AR診断はAR_NF_READへ分離して保持。Host/Mock707件成功、実CSV28コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AR_calc_reference_Rev0`、実機未配置。[新仕様・検証](AR_AD_Calc_Reference_20261202_Rev0/Implementation_Rev0.md)。





2026-12-02 AD calc数値単独返却改版 `NF55G_Pico_20261202_AD_calc_numeric_Rev0` を親COM14／UID 2d35a1e11ac125e3へ1件実配置。変更前51件退避・再起動後全51件SHA一致、個体設定保持。実MicroPython RAMで5数値＋負ゼロの数値単独/CR出力、NaN/Inf/不正HEXの曖昧エラーを確認。製品AD/AR送信なし、通常常駐再開・ポート開放。書込み前SD MOUNT_ERR/drop563、再起動後SD OK/drop0。過去の欠落回復・原因解消とは扱わない。[配置結果](AD_Calc_Numeric_Response_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.txt)。





2026-12-02 ユーザー指示でAD成功応答をcalc_valueの数値単独へ変更。CAL_WRITE全入口・直接ADで受信float32を追加換算せず正確な固定小数点十進数へ展開。ADC/HEX/原文はログ保持。不正calc/NaN/Infは応答異常・ambiguous=True、既存範囲・Cache失効・AR整数/T2は維持。Host/Mock696件成功、実CSV6点の26コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AD_calc_numeric_Rev0`、親Pico実機未配置。[改修仕様・検証](AD_Calc_Numeric_Response_20261202_Rev0/Implementation_Rev0.md)。







2026-12-02 ユーザー指示でADの1000倍変換を取り消し、今朝の変更前バックアップへソース・親COM14の2ファイルを復元。再起動後の全51件SHAが変更前と完全一致。従来のA/V float32送信、ATE値維持、SD OK/drop0、通常常駐再開・ポート開放を確認。Host/Mock685件成功。NF55G保存校正値は今回戻しておらず、停止原因・製品精度は未確認。先の1000倍採用・配置記載は履歴として扱い、現行仕様には適用しない。[復元結果](AD_Scale_Rollback_20261202_Rev0/Rollback_Result_Rev0.txt)。











2026-12-02 親Pico COM14／UID 2d35a1e11ac125e3へAD mA/mV改版 `NF55G_Pico_20261202_AD_milli_Rev0` の2ファイルを実配置。変更前51件退避、再起動後全51件SHA一致・個体設定保持。実機RAMでAD用1000倍とATE値維持・厳密境界を確認。校正有効・号機照合OFF、SD OK/drop0、通常常駐再開・ポート開放。試行T001559は正常終了。製品AD/AR送信なし、製品精度等の既存Issueは継続。[配置結果](AD_Milli_Write_20261202_Rev0/Deployment_Rev2/Deployment_Result_Rev0.txt)。











2026-12-02 ユーザー指定：AD書込みのみA/V絶対値を1000倍し、mA/mVのfloat32 HEX8で送信する。ATEのDMM取得・照会値と範囲設定のA/V単位は維持。直接・Cache・旧ID経路を更新、AR整数返却は維持。開発配布ID `NF55G_Pico_20261202_AD_milli_Rev0`、実機未配置・製品精度未確認、既存Issueは継続。[仕様・配布・検証](AD_Milli_Write_20261202_Rev0/Implementation_Rev0.md)。











2026-12-01 追記：上限変更設定`20261201-Rev0`を親UID `2d35a1e11ac125e3`（COM14）へ配置・再起動済み。直前開発候補から`/calibration_limits.py`のみ変更、全37件SHA一致。Host/Mock649件成功、実行中BATT_CHG B点0.4～0.9 A確認。D5既存課題により最新版確定は継続保留。旧候補ZIPは当時の設定のまま保持。[配置記録・新旧manifest](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Charge_B_Limit_20261201_Rev0/Deployment_Result_Rev0.json)、[結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Charge_B_Limit_20261201_Rev0/Result_Rev0.txt)。







文書版: Rev.0  



作成日: 2026-11-11  



状態: 管理表の初版。量産リリース実績は未登録。







現在のFWはユーザー指定により開発版として扱う。量産リリース時には、FW版数と、実際に配布・配置したファイル、ハードウェア構成、対応仕様、試験結果、承認記録を対応付ける。



本書の文書版とFW版数は別に管理する。今回、FWへの版数埋込み、実機読出し、書込み、量産承認、Gitタグ作成は行っていない。







## 1. FW版数一覧







量産版は1リリースにつき1行を追加する。関連する詳細はリリース記録IDで下表と結び付ける。







| リリース記録ID | FW版数 | 区分・状態 | 対象 | 変更概要 | ソース・配布物の識別 | 検証・承認 | リリース日 |



|---|---|---|---|---|---|---|---|



| 開発状況メモ 2026-11-11 | 未採番 | 開発版／量産未承認 | 治具Pico 2。USBサブMCUは別対象として管理予定 | 開発・実機確認継続中 | 当日の作業ツリーには未コミット変更あり。Git HEADだけでは配置FWを識別できない | 既存の個別試験記録あり。量産版全体の検証・承認を表さない | ― |



| 未登録 | 未採番 | 量産版登録用の空欄 | 未確定 | 未記入 | 詳細台帳・manifestを登録 | 未登録／未承認 | 未定 |







「開発状況メモ」は特定の配布物を固定したリリース記録ではない。現在実機に配置されている全ファイルの版は、リリース準備時に実機読出しと照合で確定する。







## 2. 版数の付け方の案







採番方式は以下を案とし、正式運用前に人間確認で確定する。表中の番号は例であり、現行版や量産初版への割当てではない。







| 区分 | 表記例 | 扱い |



|---|---|---|



| 開発版 | `v0.1.0-dev.20261111.1` | 開発・評価用。量産承認を意味しない |



| リリース候補 | `v1.0.0-rc.1` | 固定した候補で受入試験を行う。変更時は候補を再識別する |



| 量産初版 | `v1.0.0` | 必要な確認・承認が揃った版に割り当てる候補 |



| 修正版 | `v1.0.1` | 既存インターフェースの互換性を維持する修正の例 |



| 機能追加版 | `v1.1.0` | 既存のATEプログラムとの互換性を維持する機能追加の例 |



| 互換性変更版 | `v2.0.0` | コマンド・応答・試験シーケンス等の互換性を変更する場合の例 |







機能・不具合修正の大小だけでなく、ATEコマンド、Cache、CSV、設定、サブMCU通信、回路構成への影響を確認して採番する。公開済みの版番号に内容の異なる配布物を割り当てず、差替え・再リリースは別版として記録する。外部FW・ライブラリの版番号は提供元の表記を保持する。







## 3. リリースごとの詳細管理表







量産リリース時に以下の項目をリリース記録IDごとに記入し、証跡を参照する。空欄や未確認を承認済みとして扱わない。







| 管理項目 | 記録内容 | 現時点 |



|---|---|---|



| リリース識別 | 記録ID、FW版数、区分、作成日、公開日、作成者、確認・承認者と記録 | 未登録 |



| 対象範囲 | 治具型式・識別番号、適用工程、対象製品と対応製品FW | 最終範囲未確定 |



| ハード構成 | 回路・配線図の版、Pico・サブMCU基板版、RTC、SD、QR、7355、必要な設定・改造 | 最終構成との照合待ち |



| ソース | Gitの完全commit ID、タグ、ソース保管先、必要なサブモジュール・依存版 | リリース対象版未固定 |



| 実行環境 | MicroPython／SDK／コンパイラ等の版、ビルド条件、外部ライブラリ、起動入口と配置先 | 最終版を記録予定 |



| 配布物 | 配布一式の保存先・ファイル名・SHA-256、配置ファイルmanifest | 未作成 |



| ファイルmanifest | 配置先パス、ファイル名、サイズ、SHA-256。設定・起動ファイルも含む | リリース単位で作成予定 |



| 関連FW | 治具Pico 2とUSBサブMCUそれぞれの版・hash、対応する組合せ | サブMCUの採用実装確定後に登録 |



| 対応資料 | 要件、引用原典、ATEコマンド表、Decode、Cache、Logger、回路図、操作・保守手順の版 | 最終配布版未固定 |



| 変更と互換性 | 旧版との差分、変更理由、Issue ID、ATE／CSV／設定／サブMCU通信への影響と移行方法 | リリースごとに記録 |



| 検証 | 同じリリース対象物に対するHost／Mock／実機結果、試験条件・日時・報告書・原本証跡 | 既存個別試験から対象版を整理予定 |



| 制限と残課題 | 未確認項目、回避策、使用条件、Open Issue、残リスクの扱いと人間確認 | Open Issuesを維持 |



| 更新・復旧 | 配置手順、旧版退避、設定・ログの扱い、旧版へ戻す際の互換性・動作確認 | 最終手順未確定 |



| 配布状態 | 候補／承認済／配布済／使用停止、配布先、停止理由、後継版 | 量産版未配布 |







MicroPythonの複数ファイル配置では、配布一式のhashに加え、ファイル別manifestと実機配置後の照合結果を残す。製品NF55GのFWは互換性確認の対象として記録し、治具FWと区別する。NF55GへのFU送信禁止は維持する。







## 4. 治具ごとの配置履歴表







量産版の承認と各治具への実配置は別に管理する。配置・復旧・使用停止のたびに履歴を追加し、過去の行は残す。







| 配置記録ID | 日時 JST | 治具識別番号・個体ID | 回路版 | 変更前→変更後FW | サブMCU版 | リリース記録ID・manifest | 配置後照合・確認結果 | 実施者・使用状態 |



|---|---|---|---|---|---|---|---|---|



| 未登録 | ― | ― | ― | ― | ― | ― | ― | ― |







配置後には、対象ファイルと設定の照合、FW識別方法、起動・診断・関連動作の結果を登録する。実機からFW版数を取得する方法は、未実装・未確定ならその旨を残し、今後の仕様化で決める。今回、新規コマンドは追加しない。







## 5. 量産リリース時の確認欄







- [ ] 対象HW・FW・ソース・設定・依存物・配布ファイルを固定し、再現できる。



- [ ] 要件・資料の版とリリース対象版が対応している。



- [ ] 互換性と変更影響を確認し、必要なATEプログラム・資料を更新した。



- [ ] 同じ対象版で必要なHost／Mock／実機試験を完了し、証跡を保存した。



- [ ] 使用条件、残課題・未確認範囲、残リスクの扱いを人間が確認した。Open IssueのCloseを自動的な条件・結果にしない。



- [ ] 配布物とmanifest、配置・復旧手順、旧版バックアップを揃えた。



- [ ] 確認・承認者、日付、対象リリースを記録し、量産使用可否を明確にした。



- [ ] 各治具の配置履歴と配置後確認を登録した。







確認欄は管理用案であり、試験条件・受入基準・承認者を新たに確定するものではない。







## 6. 既存記録とのつながり







- [信頼性説明のための記録方針](Reliability_Evidence_Plan_Rev0_20261111.md): 要件・引用元・試験証跡とリリースを対応付ける。



- [再START実機結果](Test_Interruption_20261111/Hardware_Deployment_Result_20261111.md)と[配置台帳](Test_Interruption_20261111/deployment_20261111_094958/deployment.json): 開発時点の配置・照合記録として保持する。量産承認記録へ読み替えない。



- [再START実装記録](Test_Interruption_20261111/Implementation_20261111.md): 作業ツリーと部分コミットの試験対象の違いを記録。量産時は固定した配布物と検証対象の対応を明確にする。



- [Open Issues](Open_Issues.md)、[CHANGELOG](CHANGELOG.md): 未解決事項・変更履歴を参照する。







## 7. 改訂履歴







| 文書版 | 日付 | 変更内容 |



|---|---|---|



| Rev.0 | 2026-11-11 | ユーザー指示により量産リリース時の版数管理表を追加。現行FWを開発版として記載し、量産版は未採番・未承認とした |







## 2026-11-11 追加サブMCU確認用開発物の識別記録







量産版一覧への登録ではなく、USBサブMCUの単体確認用開発物として識別する。正式な全体FW採番方式・量産承認・既存治具FW版は変更しない。







| 対象 | 開発物の識別 | 実配置と検証 | 配布物・原典証跡 |



|---|---|---|---|



| Waveshare RP2350-USB-C、A06FEA01012EC137 | dev-20261111.1、BUILD 583b3b6ba99e14bf、USB CDC単体確認専用 | COM21、元Flash全2MB退避とverify後にUF2配置・verify。USB123チェックを再起動前後各1回成功。量産未承認 | [manifest](../firmware/usb_submcu_acceptance/releases/dev-20261111.1/manifest.json)、[受入・復旧記録](USB_SubMCU_FW_Acceptance_20261111/Result.md) |







UF2 SHA-256: a95639a6062cd69ca670741bbd34a15e3465a7f75da2bd3dd0f993281c668c37。全体構成・QR／DMM／治具UARTは未実装／未受入。詳細なソースsnapshotと依存版はmanifestと対応付ける。







## 2026-11-11 QR単体Host調査用・未配置の開発成果物







- FW: usb_submcu_qr_host_probe／qr-probe-20261111.1、RAMログ版、RP2350 ARM Secure／SDK2.2.0。量産版ではなく未配置。



- UF2: 77312byte、SHA-256 5cc267ff10eea15a6c3507a5a74cf317ec44517e7ff304873f3ef91369da8018。[対象物・ソース・manifest・検証](USB_SubMCU_Host_Preparation_20261111/Result.md)。



- PIO Host Type_C2の列挙・HID原文のみ。Type_C1／正式UART／DMMは無効。任意GP0診断TXは構文検査済み候補で、配布UF2には有効化していない。基板改造・FW書込み・実機受入は未実施。現在配置済みUSB単体診断dev-20261111.1を置換していない。







## 2026-11-11 UART診断版 qr-uart-20261111.1（開発・未配置）







- 名称usb_submcu_qr_uart_probe、SDK2.2.0／RP2350 ARM Secure／専用2MB設定。GP0 UART0 TX、115200／8N1・送信専用、Type_C2 PIO Host。正式親子UARTやDMM対応版ではない。



- UF2は79360byte、SHA-256 31da5f6f743fe6447fa03c56d223ccd6f12ecb074a8cc92374867e1cee754a70。[配布物・manifest・検証](USB_SubMCU_Host_Preparation_20261111/UART_FW_20261111/Result_Rev0.md)。



- ビルド・ファイル解析・Host／Mock301件成功。基板書込み・実UART受信・QRは未実施。既存RAM版と配置済みUSB確認FW、元Flash退避は保持。











## 2026-12-01 開発候補の配置・限定検証追記







記録ID `NF55G_Pico_20261201_Rev1`。正式な版数方式の確定・FW応答への埋込みではない。親UID `2d35a1e11ac125e3`（COM14）へ5件書込み、起動後37件SHA一致。実機設定込みHost/Mock648件成功、DMM絶対値応答・HOST復旧・SD正常を確認。D5 ACK_TIMEOUTが残るため最新版確定保留、量産承認なし。診断個体S1.14B/000001制限維持、接続製品000832への実AD/AR未実施。







[書込み・検証報告](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Latest_FW_20261201_Rev0/Result_Rev0.txt)、[最終配置manifest](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Latest_FW_20261201_Rev0/Final_Status_Rev0.json)。











## 2026-12-01 校正号機照合の暫定OFF配置







開発配置記録ID `NF55G_Pico_20261201_SerialGateOff_Rev0`。親UID `2d35a1e11ac125e3`へ2件配置、全37件SHA一致。正式版採番・最新版承認は行わず、暫定号機照合Falseとして記録。実機設定込み656件成功。実製品AD/ARは自動送信なし。[配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Serial_Gate_Temporary_Off_Rev0/Result_Rev0.txt)。











## 2026-12-01 整数返却2件の配置







管理記録ID `NF55G_Pico_20261201_IntegerReadback_Rev0`。親UID `2d35a1e11ac125e3`（COM14）へcalibration_write.py／nf55_decode.pyを配置。全37件SHA一致、全672件／実機設定込み関連62件成功。SD OK/drop0、通常常駐復帰。実ATE通し・既存製品通信課題は継続し、最新版・量産承認なし。ADU/BBU別案件変更は未配置。[配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Integer_Readback_Rev0/Deployment_Result_Rev0.txt)。











## 2026-12-01 AR整数単独返却の確定再配置







管理記録ID `NF55G_Pico_20261201_AR_Integer_Confirmed_Rev1`。親UID `2d35a1e11ac125e3`、COM14、1ファイル再配置・起動後全37件SHA一致。0有効の整数REF返却をRAM Mockで確認、関連37件成功。監視停止・ポート開放。量産承認なし。[配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Integer_Confirmed_Deployment_Rev1/Result_Rev1.txt)。











## 2026-12-01 AR整形FW再配置 Rev.2







管理記録ID `NF55G_Pico_20261201_AR_Integer_Confirmed_Rev2`。親COM14 UID `2d35a1e11ac125e3`へ1ファイル再書込み・再起動、全37件SHA一致。承認済み同一FWの関連37件・UART通し2件成功を参照。実RAM上AR経路の整数単独返却を確認、ポート開放。量産承認なし。[配置結果](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Integer_Confirmed_Deployment_Rev2/Result_Rev2.txt)。











2026-12-01 QR HOST配置記録：A06FEA01012EC137、qr-arm-detail-20261201.1 → qr-arm-revnorm-detail-20261201.1。ユーザー指示により全Flash退避/独立verify後に配置・版確認・通常再起動要求済み。REV英数字保持、半角中点をASCIIピリオド化。実QR受入未確認、量産最新版への昇格は未実施。 [配置結果](QR_HOST_ERROR_20261201_Rev0/REV_Normalization_Deployment_Rev0/Report_Rev0.txt)。











2026-12-01 ユーザーより実機QR読取り良好との報告。詳細な実機結果は2026-12-02に継続し、未取得のHID/SS/D5等を確認済みとは扱わない。QR修正をコミット・プッシュする指示を受領。[ユーザー報告](QR_HOST_ERROR_20261201_Rev0/User_Readback_Report_20261201_Rev0.txt)。



