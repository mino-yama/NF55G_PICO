# QR_HOST_ERROR対処完了・REV正規化

## 現在の状態

QR_HOST_ERRORの原因となったREV欄の半角中点入力Alt+165（3桁）を、該当するREV欄位置に限ってASCIIピリオドへ正規化する読取処理で対処済み。Unicode Alt65381（5桁）も同じREV欄限定で正規化し、英数字は保持する。その他の桁不足・曖昧値・REV欄外の入力は拒否する。

ユーザーから実機QR読取り良好の報告を受領し、この読取エラーの対処を完了扱いとした。以下の診断・配置ログは当時の記録として保持する。製品へのSS書込み／D5読戻しと量産統合の受入はOI-23で別途管理する。

- [原因診断](Report_Rev0.txt)：修正前に捕捉したAlt数字桁数エラーの記録。
- [修正後の実機読取り報告](User_Readback_Report_20261201_Rev0.txt)。
- [配置結果](REV_Normalization_Deployment_Rev0/Report_Rev0.txt)：QR HOST UID A06FEA01012EC137へqr-arm-revnorm-detail-20261201.1を配置・照合。
- [処理条件](REV_Normalization_Proposal_Rev0.txt)、[156組合せ検証](REV_Combinations_Rev0.txt)。
- [実機入力の詳細](Input_Detail_Capture_Rev1/Interpretation_Rev0.txt)：25文字目Alt165/3桁を捕捉。
- [配置FW・ソースハッシュ](REV_Normalization_Candidate_Rev0/Candidate_Rev0.json)。

各Rev0/Rev1のログ・JSONは当時の状態を保持する。verify_alt_ascii.pyとObserved_Input_Replay_Rev0.jsonは修正前の拒否動作を検証した履歴であり、現行動作の期待値はtests/test_usb_submcu_qr_alt_decoder.pyを参照する。

全684件の記録は別案件の未コミット変更を含む作業ツリー上での結果。QR変更だけを取り出したコミット対象の検証はCommit_Scope_Tests_Rev0.logに別記する。
