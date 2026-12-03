# ADU／BBU 製造情報の書込みパラメータ（2026-12-01 / Rev.0）
# Picoの /manufacturing_parameters.py へ配置して再起動すると読み込まれる。
# 値は必ず引用符付き文字列で記入する。先頭ゼロ・末尾空白もそのまま送信する。
# REVとLOTは各4文字のASCII、SRLは000000～999999の6桁数字。
# REVが3文字の場合は、例 "A03 " のように末尾へ空白を1文字明記する。
# "FFFF" は製品側の変更なし指定なので、REV／LOTの設定値には使用できない。
# 取得時に全6項目を検証し、QR_DATA?で提示した内容をQR_WRITEで送信する。
# 読取だけでは書き込まない。製品本体UNITの3項目は従来どおりQRから取得する。
# 初期値はユーザー提示値。実際の製造情報を記入し、変更時はSETTINGS_REVも更新する。

SETTINGS_REV = "20261201-Rev0"

# ① ADU
ADU_REV = "0000"       # 基板REV：4文字
ADU_LOT = "0000"       # 製造LOT：4文字
ADU_SRL = "000000"     # 製造号機：6桁。通信項目名はADU_SERIAL

# ② BBU
BBU_REV = "0000"       # 基板REV：4文字
BBU_LOT = "0000"       # 製造LOT：4文字
BBU_SRL = "000000"     # 製造号機：6桁。通信項目名はBBU_SERIAL
