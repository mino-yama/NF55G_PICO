# Data Decode Master

2026-12-02 方針決定者・山田の明示確認：先のAR=書込み/AD=計算値専用読出しという指示は、両コマンドの理解違いによる指示誤りとして訂正。製品AD=EEPROM書込み＋calc応答、AR=保存補正情報読出し、Pico AR_READ=実AR指定点REF、AD_READ=同一試行の直近正常AD応答calc保存値照会で確定。ATEは単位なし・丸めなし・小数点付き10進数/CRを維持。現行3ファイルは配置済み改版のSHAと一致、追加FW修正/配置なし。名称認識差は人間確認により解消、他の精度/形式/受入Issueは継続。[方針決定・指示訂正記録](AR_AD_Command_Clarification_20261202_Rev0/Decision_Rev1.md)。


2026-12-02 AD_READ追加版 NF55G_Pico_20261202_AD_read_Rev0 を親Pico COM14へ3件配置。変更前53件退避、配置後/再起動後全53件SHA一致、個体設定保持。Host/Mock723件成功、実MicroPython隔離Mockで全10点の小数/CR・無通信・欠落時エラーを確認。実アプリAD_READ受理確認（現在試行外）。製品コマンド送信なし、SD OK/drop0、通常アプリ再開・ポート解放。実製品成功AD後の値取得/ATE実線受入は未確認。[配置結果](AD_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。


2026-12-02 AD_READ_<回路> <A/B>を追加。同一試行/製品/点の直近正常AD応答calcを、丸めず単位なし小数文字列で返す。製品へのAD送信・再書込み・AR代用なし。保存値なしはERR:AD_CALC_UNAVAILABLE、試行外はERR:CAL_NO_ACTIVE_TRIAL。AR_READ実AR読出しは維持。関連IssueはOpen継続。[仕様](AD_Read_20261202_Rev0/Implementation_Rev0.md)。



2026-12-02 AR実読出し改版 NF55G_Pico_20261202_AR_NF_read_Rev0 を親Pico COM14へ1件配置。変更前52件退避・配置後/再起動後全52件SHA一致、個体設定保持。実MicroPython隔離Mockで全10点の小数点付き数値/CRと無丸めを確認。製品コマンド送信なし。再起動後SD OK/drop0、通常アプリ再開・ポート解放。配布時の未配置記載は履歴となる。ATE実線受入・AR内部小数保持等のIssueは継続。[配置結果](AR_NF_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。





2026-12-02 ユーザー指示：`AR_READ_<回路> <A/B>`を直近AD参考表示から実NF55G AR読出しへ変更。選択点の整数HEX REF8を丸めず単位なし小数点付き十進数（例1.0）で返す。ARにない小数桁の復元やAD calcによる代用は行わない。既存AR_NF_READ整数診断、試行/個体保護、ACK後T2=100msを維持。配布準備のみ・実機未配置。関連IssueはOpen継続。[仕様・検証](AR_NF_Read_20261202_Rev0/Implementation_Rev0.md)。





2026-12-02 ユーザーの参考確認用途によりAR_READを直近正常AD応答calcの小数参考表示へ変更。試行/製品/回路/点を限定し、NF55GへのAR送信なし。無効時ERR:AR_CALC_UNAVAILABLE、失敗・試行終了等で旧値を返さない。ログにLAST_AD_RESPONSE/NF55G_TX=0を明記。実NF55G AR診断はAR_NF_READへ分離して保持。Host/Mock707件成功、実CSV28コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AR_calc_reference_Rev0`、実機未配置。[新仕様・検証](AR_AD_Calc_Reference_20261202_Rev0/Implementation_Rev0.md)。





2026-12-02 ユーザー指示でAD成功応答をcalc_valueの数値単独へ変更。CAL_WRITE全入口・直接ADで受信float32を追加換算せず正確な固定小数点十進数へ展開。ADC/HEX/原文はログ保持。不正calc/NaN/Infは応答異常・ambiguous=True、既存範囲・Cache失効・AR整数/T2は維持。Host/Mock696件成功、実CSV6点の26コマンド再生成功。開発配布ID `NF55G_Pico_20261202_AD_calc_numeric_Rev0`、親Pico実機未配置。[改修仕様・検証](AD_Calc_Numeric_Response_20261202_Rev0/Implementation_Rev0.md)。







2026-12-02 ユーザー指示でADの1000倍変換を取り消し、今朝の変更前バックアップへソース・親COM14の2ファイルを復元。再起動後の全51件SHAが変更前と完全一致。従来のA/V float32送信、ATE値維持、SD OK/drop0、通常常駐再開・ポート開放を確認。Host/Mock685件成功。NF55G保存校正値は今回戻しておらず、停止原因・製品精度は未確認。先の1000倍採用・配置記載は履歴として扱い、現行仕様には適用しない。[復元結果](AD_Scale_Rollback_20261202_Rev0/Rollback_Result_Rev0.txt)。











2026-12-02 ユーザー指定：AD書込みのみA/V絶対値を1000倍し、mA/mVのfloat32 HEX8で送信する。ATEのDMM取得・照会値と範囲設定のA/V単位は維持。直接・Cache・旧ID経路を更新、AR整数返却は維持。開発配布ID `NF55G_Pico_20261202_AD_milli_Rev0`、実機未配置・製品精度未確認、既存Issueは継続。[仕様・配布・検証](AD_Milli_Write_20261202_Rev0/Implementation_Rev0.md)。











2026-12-01 ユーザー指定で13.4.1の電流3欄をmA整数のままCache/ATEへ返却。AR_READの選択点REFは別のHEX8欄として整数単独へ整形し、4桁化・÷1000換算・小数点付加はしない。AR物理単位の既存未確定事項はCloseしない。[仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Integer_Readback_Rev0/Implementation_Rev0.txt)。







2026-12-01 ARの共通decodeは従来どおりADCとREF_RAWを保持。ATE向けAR_READのみ、現行対応FWの選択点REF整数HEX8を小数点付き十進数へ表示変換する。ADC/REF原文はログへ残し、書込み値・小数桁への補完はしない。正式wire定義・内部小数保持の既存IssueはCloseしない。[表示仕様](DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Decimal_Response_Rev0/Implementation_Rev0.txt)。







2026-11-27 校正改版を実装：校正点はA/B、Cache書込みは回路＋点の一重指定、直接ADもA/B指定へ切替。必須3回路×A/Bの上下限をルートcalibration_limits.pyで管理し、送信直前に共通検証する。旧形式は拒否。現行契約は[校正実装仕様Rev.0](Calibration_AB_Implementation_20261127_Rev0.md)を優先する。以下の過去日付の旧点表記・実装許可待ちは履歴であり現行書式ではない。サンプル個体限定・AR小数保持等のOpen Issueは維持。2026-11-27に親Picoへ配置し、36件読戻し一致・起動・保護処理を確認。[親Pico配置結果Rev.1](Calibration_AB_Pico_Deployment_20261127_Rev1/Result.md)参照。実測校正は未実施。







通信仕様基準: `reference/RW11用電源通信仕様書r1.pdf`（GVT-284454-001-00、初版 2026/9/4）。基準切替日: 2026-09-07。D6は過去比較用。未確定事項・暫定値は引き続きOpen Issuesに従う。



Revision: Rev.0







## 1. 共通 Decode Rule



- FLAG_HEX: 1 ASCII HEX nibble -> bit field



- NUM_HEX: ASCII HEX -> integer



- ASCII_TEXT: ASCII string



- Signed 8bit: ASCII HEX -> uint8 -> two's complement -> int8



- Scale は Decode 後に ATE 物理量へ変換する。







## 2. D0 Global Map



| Offset | Len | Category |



|---:|---:|---|



| 0-11 | 12 | TIME |



| 12-61 | 50 | REALTIME |



| 62-91 | 30 | OFF_PERIOD |



| 92-111 | 20 | LIFE_CALC |



| 112-141 | 30 | LIFE_DIAG |



| 142-211 | 70 | ACCUMULATED |



| 212-261 | 50 | MANUFACTURING |



| 262-311 | 50 | PARAMETER |



| 312-326 | 15 | STATUS |







## 3. TIME



YEAR2, MONTH2, DAY2, HOUR2, MIN2, SEC2.



各2文字はルール②のASCII HEX数値。各値を10進2桁へ変換する。



例: `1A0B03100730` -> `20261103_160748`。この表現は取得日時であり、現在時刻とは限らない。



ATE format:



- DATE YYYYMMDD



- TIME HHMMSS



- DATETIME YYYYMMDD_HHMMSS







## 4. REALTIME (local offsets)



| Off | Len | Field | Signed | ATE |



|---:|---:|---|---|---|



|0|4|VOUT12|No|mV /1000 -> V|



|4|4|IOUT12|No|mA integer 0..65535|



|8|4|BATT_VOLT|No|V|



|12|4|CHG_VOLT|No|V|



|16|4|CHG_CURR|No|mA integer 0..65535|



|20|4|BATT_CURR|No|mA integer 0..65535|



|24|2|BATT_SOC_WH|Yes|%|



|26|2|BATT_SOC_MAH|Yes|%|



|28|2|BATT_TEMP|Yes|degC|



|30|2|ADU_TEMP|Yes|degC|



|32|2|BBU_TEMP|Yes|degC|



|34|4|FAN_RPM|No|rpm|



|38|1|FAN_LEVEL|No|step|



|39|11|RESERVED|-|-|







## 5. OFF_PERIOD







r1 §13.5.1(1): 本データはNF55GのPS_OFF期間中に更新される。D2およびD0内OFF_PERIODに適用する。30文字の配置・単位・倍率は変更なし。Pico側で更新値を推測・補完しない。







AC_OFF_HOUR4 x0.1h



PS_OFF_HOUR4 x0.1h



AVE_OFF_TEMP2 signed



OFF_CHARGE_HOUR3 x0.1h



AVE_CHARGE_TEMP2 signed



OFF_CHARGE3 %



BATT_DEG3 x0.1%



Reserve9







## 6. LIFE_CALC



CHARGE_DATA1



CHARGE_END1



BATT_CHARGE2 %



BATT_TEMP2 signed



BATT_DEG3 x0.1%



Reserve11







## 7. LIFE_DIAG / BC



MODE1



V1 4 -> V /1000



V2 4 -> V /1000



I1 4 -> A /1000



I2 4 -> A /1000



TEMP2 signed degC



SOC2 signed %



IR3 mOhm



Reserve6







## 8. ACCUMULATED



TOTAL_ADU_TEMP6



TOTAL_ADU_HOUR4



AC_FAIL_COUNT3



AC_LOW_COUNT3



TOTAL_BACKUP_COUNT4



BATT_DEG3 x0.1%



TOTAL_BATT_HOUR4



BATT_DISCHARGE_COUNT4



BATT_CHARGE_COUNT3



BATT_TTL_DISCHARGE6 mAh



BATT_TTL_CHARGE6 mAh



TOTAL_BATT_TEMP6



BATT_TEMP_AVE2 signed



BATT_TEMP_MAX2 signed



BATT_TEMP_MIN2 signed



Reserve12







## 9. MANUFACTURING



FW_REV6



UNIT_REV4



UNIT_LOT4



UNIT_SERIAL6



ADU_REV4



ADU_LOT4



ADU_SERIAL6



BBU_REV4



BBU_LOT4



BBU_SERIAL6



Reserve2



All ASCII text. Preserve leading zero.







## 10. PARAMETER



PS_ON_BACKUP1



AC_LINK1



AUTO_CHARGE1



EVENT1



MAX_BACKUP_TIME1 min



MIN_BACKUP_TIME2 sec



RESTART_TIME2 sec



BATT_LOW_THD2 %



BATT_CAP_MAH4



BATT_CAP_WH2



CHG_IR_THD3 mOhm



BATT_WNG_THD2 degC



BATT_ALM_THD2 degC



ADU_TEMP_THD2 degC



BBU_TEMP_THD2 degC



FAN_WNG_THD4 rpm



Reserve18







## 11. STATUS



| Off | bit3 | bit2 | bit1 | bit0 |



|---:|---|---|---|---|



|0|R|R|PS_ON|BURST_ON|



|1|BURST|PS_OFF_CHARGE|RESTART_READY|BACKUP_READY|



|2|CHARGE_READY|BATT_CHECK|CHARGE_OFF|CHARGE_ON|



|3|R|R|BATT_ON|BATT_LOW|



|4|R|S_CHARGE_ON|CHARGE_OK|CHARGER_ON|



|5|R|FAN_WNG|ADU_TEMP_WNG|R|



|6|R|12V_OC_OFF_H|PFC_OV|FAN_FAIL|



|7|R|R|R|BBU_TEMP_WNG|



|8|BBU_FAIL|CHG_LV|CHG_OV|CHG_OC|



|9|R|R|R|BATT_TEMP_WNG|



|10|R|BATT_TEMP_ALM|BATT_LV|BATT_OV|



|11|BATT_LIFE|BATT_MCN|BATT_P_FAIL|BATT_DCN|



|12|12V_OV|12V_LV|12V_OC|12V_OC_OFF_L|



|13|R|R|R|R|



|14|R|R|R|R|







## 12. D2/D3/D4/D5



- D2 = OFF_PERIOD 30



- D3 = LIFE_CALC20 + EVENT_LOST1



- D4 = TIME12 + REALTIME50 + LIFE_DIAG30 + ACCUM70 + MFG50 = 212



- D5 = MFG50 + PARAM50 = 100







## 13. EB



20 chars = CURRENT10 + CHANGE10.



CURRENT と CHANGE は別保持。EB で STATUS Cache を更新しない。







## 14. EL/OL



82 chars = START_NO2 + 8 * RECORD10



RECORD = YEAR2 MONTH2 DAY2 HOUR2 ID2



No log = date 0, ID FF -> ATE 255.



Response START_NO must equal requested block start.







## 15. AR



140 chars = 5 systems * 2 points * (ADC6 + REF8)



Order:



DISCHG_I, BATT_V, ACDC12V_V, BATT_CHG, 12VOUT_V.



ADC = integer.



REF = raw8 + decoder-dependent value.



AR REF final wire format is Open Issue.







## 16. FD



Logical 32 bytes -> Wire 64 ASCII HEX.



ATE returns 64 ASCII HEX unchanged.







## 2026-11-09 EL／OL日時のATE表記







r1 p.34のルール②に従い、各日時欄のASCII HEXを10進2桁へ変換してDATEHOURへ格納する。例: RAW 1A0B0910→26110916。DATEHOUR_RAWには元の8文字も保持する。日時の全桁HEX・暦・時を検証し、不正値を含む8件ブロックをVALIDへ採用しない。全ゼロ日時は空履歴表記00000000を保持し、ID FFは255へ変換する。製品仕様の2/29→3/1記録やSC前の時刻誤差は補正しない。FDは64 ASCII HEX全桁検証後、FD_RAWをそのまま返す。







2026-11-09 BC専用Decode: decode_bcは予約6文字を含む全30文字のASCII HEXを検証し、既存LIFE_DIAGの8項目をBC_接頭辞付きで返す。MODEのHEX B／C／Dは10進11／12／13。MODEに基づくゼロ補完やPASS／FAIL判定をしない。予約領域をQueryへ追加せず、受信値の0以外を別FW形式へ置換しない。







## 2026-11-09 SL設定値の読戻し







SLの設定後はD0の積算データBATT_DEGを使用する（r1 p.41: SET LIFEでセットされた値）。現行名BATT_DEG_TOTAL?、D0 DATAの0始まり162～164文字、3桁HEX整数÷10％。FFFは409.5として既存変換のまま返し、保守用電源識別値であることをATEにて区別する。LIFE_BATT_DEG?は別の寿命計算欄であり、SL設定値の主読戻しと混同しない。不正HEX読戻しは既存DECODE失敗とし、旧Cache復活や値補正をしない。Decoder仕様自体は変更なし。







2026-11-27 AR decoderのキーはAR_<回路>_<A/B>_ADCとAR_<回路>_<A/B>_REF_RAW。各回路の先頭レコードがA、次がB。通信長・順序・REF8原文保持は変更しない。



