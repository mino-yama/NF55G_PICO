# QR／DMM HOST コンパイルエラー調査・修正 Rev0

2026-12-24。作業・証跡保存先はユーザー指定のNF55G_Picoルート配下。

## 確認できた原因と修正

1. 日本語パス配下のTCCが自身のinstall/include/libパスを自動検出すると文字が破損し、存在するstdbool.hを見つけられない。probe.cで再現し、同一ソースへ-BでTCC配置先を明示すると成功した。baseline.logとexplicit_B.log参照。
2. DMM CDC FIFO／受信試験の一時生成ヘッダーへUTF-8の日本語絶対includeを埋め込むと、Windows TCCが異なる文字コードとして解釈しtusb_config.hを見つけられない。正規設定をバイト同一で一時フォルダへコピーし、ASCII名の相対includeに変更した。
3. コンパイラ診断の文字コードエラーが本来のエラーを隠すため、該当2試験の診断decodeはerrors=replaceとした。試験結果・コンパイル失敗判定を緩和する変更ではない。

tests/native_build.pyを追加し、Windows TCCのみ-Bを返す共通処理をnativeビルド7モジュールで使用。cc/gccの設定は変更しない。FW Cソース、TinyUSB、製品制御ロジック、試験期待値は変更していない。

## 検証

- 最小プログラム: 無指定でstdbool.h not found、-B指定で成功。
- 一次修正: 720件実行・errors=2。残るDMM2試験で上記絶対includeの問題を特定（full_tests_after.log）。
- 最終修正: python -m unittest discover -s tests -v、729件すべて成功（full_tests_fixed.log）。QR Cデコーダ、QR詳細エラー、DMM中継・起動復帰・SCPI・CDC FIFO・受信のnative C試験も実行した。Skipで回避していない。

## 実機用ARMビルド

native試験とは別にverify_arm.pyでQR ARM/detail構成とDMM relay構成を確認する。最初のQR構成はC compiler ABI検出で進まず、深い日本語パスでobject path長の警告を確認した。今回起動したプロセスツリーだけを記録・停止した（stalled_processes.json）。短い一時buildパス・CMake本体で再確認し、結果はarm_results.jsonおよび各configure/buildログへ保存する。短いパスによって原因が解消したと未確認のまま断定しない。

## 残事項

実機への配置・QR読取り・DMM実測は今回行っていない。既存Open IssueはCloseしない。2台目Pico配置の証跡と今回のビルド修正は別フォルダで保持する。


### ARM再確認の確定結果

QR／DMMとも短いASCII一時ビルド先とCMake本体を用いて再確認したが、C compiler ABI infoで60秒タイムアウトした（arm_results.json、qr_configure_short.log、dmm_configure_short.log）。今回起動した子プロセスを停止済み。短いパスでも発生するため、最初のパス長警告だけを原因とは断定しない。ARM GCC 14.3.0のversion取得およびprobe.cのCortex-M33向け直接コンパイルは成功（gcc_version.log、gcc_compile.log、probe_arm.o）。NinjaのABIターゲット実行は10秒で進まず停止した。CMake／Ninja経由のABI確認停滞の原因は未確定で、ARMリンク・UF2生成成功は未確認としてHOST-BUILD-20261224に残す。コンパイラ検査を強制成功扱いにする設定は追加していない。

今回の既知nativeコンパイルエラー9件は、最終729件成功により解消を確認した。ARM FW CソースとPicoアプリは変更していない。
