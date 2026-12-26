# QR HOST FW確認 / 2026-12-25 Rev0

## 確認できた事実

picotool info -a（-fなし、通常起動機の強制resetなし）を実行したが、アクセス可能なBOOTSEL対象なし。見えているのはMicroPython親Picoだけで、QR HOSTの現在FW情報は読めなかった。picotool_info.log参照。

現行QR UARTプロトコルのqr_arm_gate_inputはA＋受付IDのみを扱い、DMMのINFO相当のFW照会機能を持たない。版文字列は起動時kind=1レコードで送信されるが、親QRWriteSessionは常時受信時に版情報として保持しない。今回親経由で現在版を照会できたとは扱わない。

2台目QR HOSTの直近保存記録 docs/Second_Fixture_FW_Update_20261205_Rev0/qr_host/Report.md ではUID=29A3112F4A8B04E3、qr-arm-diag-20261126.1、同候補UF2とのFlash verify成功。これは2026-12-05時点の履歴で現在版の実読結果ではない。

現行正規ソースfirmware/usb_submcu_host_probe/CMakeLists.txtのARM＋ERROR_DETAIL構成はqr-arm-revnorm-detail-20261201.1。別個体A06FEA01012EC137への2026-12-01配置記録は存在するが、これだけで今回2台目が同版とも旧版とも断定しない。量産受入済みかという判定とも分ける。

## 次の確認

QR HOSTだけをBOOTSELでPCへUSB接続して、picotool infoによる現在UID・版読出しを行う。必要に応じ既知UF2とのread-only verifyで比較する。今回FW書込み・QR取得開始・HOST reset・DMM/NF55Gコマンド送信は行っていない。
