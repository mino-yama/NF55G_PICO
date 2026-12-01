親Pico HOST復旧パッチ 20261201 Rev.0
準備済み・実機未配置

配置対象
src/main.py
src/external_instrument_link.py
config_addition.txtは設定の追加例であり、Python起動ファイルとして配置しない。
親Picoの既存src/config.pyは個体別のピン・有効フラグ・個体IDを保全する。
新mainはEXTERNAL_AUTO_RECOVERYが未定義でもTrueを既定として動作する。
無効化する場合だけ既存configへEXTERNAL_AUTO_RECOVERY=Falseを設定する。
リポジトリsrc/config.pyには明示Trueを追加済み。

実機取り込み手順（まだ実行していない）
1. 試験終了・SD保存完了を確認し、アプリを停止する。
2. 親実機の/src/main.py、/src/external_instrument_link.py、/src/config.pyを退避する。
   本案件beforeは作業前のリポジトリ原文であり、実機の退避の代わりではない。
3. 上記2ファイルを親の/src/へ同名配置し、読戻しSHA-256をManifest_Rev0.jsonと照合する。
4. 既存のルート/main.py起動入口と他のsrcモジュール、機器有効設定を維持して再起動する。
5. HOST_INFO? METER、正常EXT_QUERY、CAL取得・照会を確認する。
6. 管理された試験条件で異常要求がエラーを返すことを確認後、
   次のEXT_QUERY 10000 R?等の明示要求で復旧→新起動READY→新指令を確認する。
   実際のUSB起動所要時間は未確認のため、最初の復旧確認は十分な期限を指定する。
7. HOST/RECOVERYログ、旧Qが再送されないこと、測定Cache失効・SD/drop状態を照合する。
   CAL取得4000ms等の量産期限での成立確認は別途行う。

復旧の振る舞い
失敗要求にはエラーを返す。次のATE要求を受けてHOSTを一度だけ復旧し、
新nonce・READY・通常HELLOを確認して、その新しい要求だけを機器へ送る。
ACK損失時は追加RESETを送らず新起動を照会する。
自動復旧失敗時はRECOVERY_TIMEOUT／RECOVERY_FAILEDを返して停止状態を保持し、
同一故障で自動RESETを繰り返さない。明示管理復旧・配線確認等へ進む。
CRC・個体ID・要求番号の照合は維持する。
手動RESETでも、新起動READY確認後に親faultを解除できる。

ロールバック
試験を止めSD保存完了後、手順2で退避した実機の2ファイルと必要な設定を復元して再起動する。

対象外と残確認
HOST側UF2の変更・再ビルド・書込みなし。実機配置・受入未実施。
DMM応答の数値単独化は本パッチに含まない。CAL_MEASUREMENTは従来形式。
初回fault発生原因、実機の復旧時間、USB再接続・遅着データ隔離・量産複合TimingはOpen。
検証は親Python＋実HOST Cエンジンを含む636件、すべて成功。
