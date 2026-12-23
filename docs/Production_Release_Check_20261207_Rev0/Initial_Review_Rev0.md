# 量産リリース初期確認 Rev.0

記録日: 2026-12-07 JST
対象: 両治具（ユーザー指定）。親UID 69f7d45962cfdfad／2d35a1e11ac125e3。
状態: 確認継続。量産リリース可とする根拠は現時点で揃っていない。既存IssueのClose、版数の正式採番、承認は行っていない。

## 確認できた事実

- 今回取得したGit HEADは56c0116a9e83a69b289e87ca3e1f43ffa9225578。既存のステージ済み追加資料あり。ソース・既存資料は変更していない。
- 現行ソースのHost Unit／Mock NF55G試験は724件成功、23.195秒、終了コード0。実行結果転記はHost_Mock_Result.txt。実機や配置payloadの個体設定を使った試験ではない。
- COM6の12月7日保存payload38件は全てmanifestのSHA-256と一致。正本と対応可能な36件は一致。config.pyは機能有効化4項目とDMM Host個体IDが異なり、ATE終端は引用符だけの差。ルートmain.pyは正本ルートに存在せず、保存payloadの起動入口を別途管理する必要がある。
- COM14の12月2日Verification.jsonから抽出した対象38件は、正本35件と一致。差はcalibration_limits.py、config.py、正本ルートにないmain.py。12月3日のユーザー手動設定変更報告があるため、12月2日ハッシュを現在の実機設定として扱わない。
- COM6の配置記録はMicroPython v1.27.0、全38件再起動後SHA一致、RTC OK、通信IDLE、FU_DISABLEDを報告。SDはMOUNT_ERR、製造設定ファイル未配置、DMM HOST_INFO応答未取得。これらは既存記録の確認であり、今回のライブ測定ではない。
- COM6と組み合わせる子機記録: DMM UID 73AD3A60D10514E9、meter-host-relay-20261125.2。QR UID 29A3112F4A8B04E3、qr-arm-diag-20261126.1。12月5日のFlash verifyは成功。起動後の結合機能受入とは区別する。
- 別QR個体A06FEA01012EC137には12月1日にqr-arm-revnorm-detail-20261201.1を適用した記録がある。REV欄のUnicode65381／Alt165正規化を含む。修正後実QRとSS受入は同記録時点で未確認。
- 通しログT001586の精査記録ではAD6点とAD_READ保存値照合成功。一方ERP_SET_0_0のACK_TIMEOUT2件、QR_READING3件があり、当該CSVの最終PASS・QR_WRITE成功・実AR読戻しの照合は未確認。ユーザーの合格報告は保持する。

## 未確認事項と次の確認

|優先|項目|必要な確認|
|---|---|---|
|1|両治具の現在の構成|親・子機UID、接続COM、全配置ファイルと個体設定を読戻し、バックアップとハッシュを採取する。作業前にATE停止・製品接続状態を確認する。|
|1|SD保存|COM6のMOUNT_ERRを切分け、両治具で実保存・close後診断・drop数・原本回収を確認する。初期化やフォーマットは別途内容確認が必要。|
|1|製造設定|製造パラメータ実値と両治具の配置状況を確認する。正本の仮ゼロ値を自動配置しない。|
|1|QR採用版|各子機の版・実ラベル出力との適合を確認し、正規化改版の要否を判断する。版日付だけで自動更新しない。|
|1|DMM結合|両治具でHOST識別・READY・7355識別・通常測定・起動条件を確認する。過去の別個体の成功を転用しない。|
|2|製品・ATE受入|適用製品FW、ATE版と試験手順を固定し、QR完了待ち、曖昧SET後処理、AD成功とAR読戻し、最終PASSと最終ログ健全性を同一試行で対応付ける。|
|2|候補固定|共通ソースと個体別設定、親起動入口、MicroPython、子機UF2のmanifestを揃える。復元調査資料・競合コピー・退避ファイルはpayloadへ含めない。|
|3|承認と復旧|対象物を固定した試験結果、残課題の使用条件、復旧手順、確認者・承認者を記録する。|

## 推測・評価の限界

- config差は記録された個体設定に整合するが、量産条件としての採用承認を示さない。
- SD異常やHOST応答未取得の原因は、この資料照合だけでは特定できない。
- QRの旧版採用は適合確認事項であり、現在の読取失敗を証明するものではない。
- DISCHG_I Bの入力とcalcの参考差は精度不良の断定に使わず、評価条件とATE規格を確認する。
- 過去に未実施と記録された項目は、その記録時点の状態。後日の実施有無は現在の証跡で確認する。

## 成果物

- Source_Payload_Comparison.json: COM6保存payload／manifest／現行正本の比較。
- Config_Differences.json: configの行差分。
- COM14_Historical_Comparison.json: COM14の12月2日記録と正本の比較。
- Evidence_Manifest.json: 初期参照資料のサイズとSHA-256。
- Host_Mock_Result.txt: 今回の試験結果転記。

主要参照: ../Second_Fixture_FW_Update_20261207_Rev0/Report.md、Communication_Route_Check_20261207.md、../Second_Fixture_FW_Update_20261205_Rev0/、../AD_Read_20261202_Rev0/Deployment_Rev0/、../QR_HOST_ERROR_20261201_Rev0/REV_Normalization_Deployment_Rev0/Report_Rev0.txt、../Production_Through_Test_20261203_T001586_Rev0/Review_Rev1.txt、../Open_Issues.md、../FW_Release_Version_Register_Rev0_20261111.md。

今回の変更は本案件フォルダ内の確認資料のみ。実機通信、FW配置、製品書込み、既存Issue変更は行っていない。
