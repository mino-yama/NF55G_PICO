# DMM HOST FW版照合 / 2026-12-25 Rev0

親Pico COM6／69f7d45962cfdfadが試験なし・通信idleであることを確認し、既存ExternalInstrumentLinkの読出し専用INFOで現在のDMM HOST情報を取得した。FW変更・HOST reset・DMMコマンド・NF55Gコマンドは送信していない。

- 実HOST ID: 73AD3A60D10514E9（親設定と一致）
- 実FW報告版: meter-host-relay-20261125.2
- 管理応答: OK:HOST_INFO:73AD3A60D10514E9:meter-host-relay-20261125.2:09AFBCA22F5E587E:NOT_READY
- 応答時間: 94 ms
- 正規最新通常版: firmware/usb_submcu_external_meter_host/CMakeLists.txtのrelayターゲットHOST_FW_VERSION／pico_set_program_versionともmeter-host-relay-20261125.2。2026-12-05の同個体確認記録も同版。

結論: 実行中FWの報告版は最新の通常版と一致する。今回は管理応答による版・個体照合であり、実機Flash全域と配布UF2のバイト一致検証ではない。

状態NOT_READYはFW版一致とは別であり、DMM USB通信の準備完了は確認できていない。接続・給電・USB認識などの原因は今回未調査で断定しない。

初回の状態確認コードで実機APIにないpending属性を参照してAttributeErrorとなったが、INFO送信前でありアプリを再開・ポートを閉じた。busy属性に訂正し、2回目で上記INFOを取得。最終的に通常app.run()再開・Tracebackなし・COM6解放を確認。証跡: operations.jsonl、Host_Info.json、Session_Closed.json。
