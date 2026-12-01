# QR_HOST_ERROR調査・REV正規化

REV欄の半角中点はUnicode Alt65381（5桁）と実機で観測したAlt165（3桁）だけをASCIIピリオドへ正規化する。英数字は保持し、A5A/A5B/A5./A5･を扱う。

- [配置結果](REV_Normalization_Deployment_Rev0/Report_Rev0.txt)：QR HOST UID A06FEA01012EC137へqr-arm-revnorm-detail-20261201.1を配置・照合。
- [ユーザーの実機読取り良好報告](User_Readback_Report_20261201_Rev0.txt)：詳細な実機結果は2026-12-02へ継続。
- [処理条件](REV_Normalization_Proposal_Rev0.txt)、[156組合せ検証](REV_Combinations_Rev0.txt)。
- [実機異常入力の詳細](Input_Detail_Capture_Rev1/Interpretation_Rev0.txt)：25文字目Alt165/3桁を捕捉。
- [配置FW・ソースハッシュ](REV_Normalization_Candidate_Rev0/Candidate_Rev0.json)。

各Rev0/Rev1のログ・JSONは当時の状態を保持する。古い「未適用」「未確認」記録は、その後の配置とユーザー報告で進展している。verify_alt_ascii.pyとObserved_Input_Replay_Rev0.jsonは修正前の拒否動作を検証した履歴であり、現行動作の期待値はtests/test_usb_submcu_qr_alt_decoder.pyを参照する。

全684件の記録は別案件の未コミット変更を含む作業ツリー上での結果。QR変更だけを取り出したコミット対象の検証はCommit_Scope_Tests_Rev0.logに別記する。
