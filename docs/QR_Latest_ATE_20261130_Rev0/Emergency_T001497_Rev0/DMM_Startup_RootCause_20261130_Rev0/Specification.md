# DMM起動時接続待ち対策仕様 Rev.0

2026-11-30ユーザー指示「検証をはじめて、対策まで」に基づく限定修正。対象は親src/external_instrument_link.py。HOST UF2、機器コマンド形式、ATE指令形式、NF55G通信、QR ID不要仕様は変更しない。

## 初回接続の扱い

通常session未確立の明示EXT要求で、元の要求期限を保持したままH（識別）だけを100ms以上間隔で再送する。初回H未応答、または照合済みhのNOT_READY/BUSYを対象とする。機器要求Qを作成する前だけに限定。ID/FW/親nonce/正しいh書式を照合し、READYを確認してからQを一度だけ送る。

Hの送信断片完了から100ms以上待つ。再照会で元のATE期限を延ばさない。h READY時点の残り時間だけをQへ渡す。Q生成後はH再送を止め、機器コマンドは自動再送しない。

期限までHを得られなければERR:EXT_TIMEOUT:AMBIGUOUS=0。照合済みNOT_READY/BUSYを得たまま期限ならERR:EXT_LINK_NOT_READY:AMBIGUOUS=0。どちらもQ未生成・未送信であり、親FAULTは新たに保持せず、次の明示要求で再照合できる。

HOST自身のFAULT、ID/FW/状態不一致、UART異常、Q送信後のtimeout・成否不明は既存の停止条件を維持。既存の親FAULTを管理RST/INFOだけで解除しない。HOSTを自動リセットしない。生のUSB遅着応答を新要求へ付け替えない。

## MicroPython互換性

HOST管理エラーの理由文字列検査でstr.isalnumを使わず、ASCII大文字・数字・アンダースコアを明示検査する。実機で見つかったAttributeErrorによる管理エラー応答処理の中断を防ぐ。エラーの意味、ID照合、RST認可条件は維持。

## 検証

修正前：初回H timeout後のFAULT保持、期限内にHOSTが出現しても再Hなし、NOT_READYを即時終了する挙動を実HOST Cエンジンで再現。管理エラーのMicroPython未対応APIも再現。

修正後：新規11試験で上記復帰、期限維持、Hのみの間隔制御、Q1回、部分H、遅着h、ID不一致、成否不明停止を確認。既存native61件と合わせ72件成功。全Host/Mock620件成功。

実機では元のadapterのみ差し替え、個体configのSHA完全一致を確認。初期import中断を避け再起動から12秒間保守接続しない。親/実HOST IDを照合してから通電順序別に試験。全体電源投入の現物再現・対策受入が完了するまでは根本対策完了としない。
