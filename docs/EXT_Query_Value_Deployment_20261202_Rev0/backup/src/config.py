# 通信条件、再送上限、Cache名、操作後の無効化対象を集約する。
# D0のT2はr2に基づき300ms（2026-11-11ユーザー指定）。T1=200msは暫定値。

"""Project-wide constants for the NF55G Pico fixture."""

STX = 0x02
ETX = 0x03
ACK = 0x06
NAK = 0x15

# ATE UART0: GP0/GP1, 8N1.
ATE_BAUDRATE = 57600
ATE_BITS = 8
ATE_PARITY = None
ATE_STOP_BITS = 1

# ATEへの応答終端: "CR" / "LF" / "CRLF"。変更後はPicoを再起動する。
# EOIはPIA5100/GPIB側の信号であり、UARTからは送出できない。
ATE_RESPONSE_TERMINATOR = "CR"

# REPL CSVミラーは量産運用でもTrue。Falseはデバッグ比較用の一時設定。
REPL_LOG_ENABLED = True

NF55_BAUDRATE = 38400
NF55_BITS = 8
NF55_PARITY = "even"
NF55_STOP_BITS = 1

T1_ACK_TIMEOUT_MS = 200
T2_DEFAULT_MS = 100
# ARはD5等の同種読出しと同じ100ms（2026-11-26 山田承認）。
T2_AR_MS = 100
T2_D0_MS = 300
T2_BC_MS = 6000

MAX_COMMAND_RETRY = 1
MAX_RESPONSE_RETRY = 1

NAK_RETRY_REASONS = ("30", "31", "32", "33", "35", "36")
NF55_ERROR_CODES = ("CME", "PME", "SQE", "HWE", "MCM", "FUE")

AMBIGUOUS_ERRORS = (
    "ACK_TIMEOUT",
    "RESP_TIMEOUT",
    "FINAL_BCC_FRAME",
    "UART",
    "COMM",
    "HWE",
)

CACHE_NAMES = (
    "DATA",
    "STATUS",
    "INFO",
    "BC",
    "AR",
    "D2",
    "D3",
    "D4",
    "EL_01",
    "EL_09",
    "EL_17",
    "EL_25",
    "OL_01",
    "OL_09",
    "OL_17",
    "OL_25",
    "OL_33",
    "OL_41",
    "OL_49",
    "OL_57",
    "FD",
)

EL_CACHE_NAMES = ("EL_01", "EL_09", "EL_17", "EL_25")
OL_CACHE_NAMES = (
    "OL_01",
    "OL_09",
    "OL_17",
    "OL_25",
    "OL_33",
    "OL_41",
    "OL_49",
    "OL_57",
)

REFRESH_TARGETS = {
    "DATA_REFRESH": "DATA",
    "STATUS_REFRESH": "STATUS",
    "INFO_REFRESH": "INFO",
    "D2_REFRESH": "D2",
    "D3_REFRESH": "D3",
    "D4_MAINT_READ": "D4",
    "AR_REFRESH": "AR",
}

SUCCESS_INVALIDATION = {
    "SP": ("DATA", "STATUS", "INFO"),
    "RP": ("DATA", "STATUS", "INFO"),
    "SE": ("DATA", "STATUS"),
    "SC": ("DATA", "STATUS"),
    "SS": ("DATA", "INFO"),
    "SL": ("DATA",),
    "BC_START": ("DATA", "STATUS"),
    "BC_STOP": ("BC", "DATA", "STATUS"),
    "CN": ("DATA", "STATUS"),
    "CF": ("DATA", "STATUS"),
    "BE": ("DATA", "STATUS"),
    "BF": ("DATA", "STATUS"),
    "OR": ("DATA", "STATUS"),
    "D2": ("DATA",),
    "D3": ("DATA",),
    "D4": ("DATA",),
    "CD": ("DATA", "STATUS", "BC"),
    "CL": EL_CACHE_NAMES + OL_CACHE_NAMES,
    "AD": ("DATA", "AR"),
}

# 実機配線/PIO受入後に有効化する開発用中継。無効時はPIO1/GP12/13を初期化しない。
EXTERNAL_INSTRUMENT_ENABLED = True
EXTERNAL_HOST_CHIPID = "BFCF2EDB84B0B37F"

# QR HOST診断UARTの実配線済み個体だけで有効化。GP9/PIO0 SM0専用。
QR_HOST_ENABLED = True
# 双方向QR HOST試験版。対応HOSTと組み合わせる場合に有効化する。
QR_HOST_ARM_ENABLED = True

# S1.14B／UNIT 000001専用の校正診断。Cache採用・ATE直接指定のADと別指令ARに共通。
# 直接指定方式の採用と、量産での製品側AD/AR仕様の確定は別に管理する。
CALIBRATION_SAMPLE_ENABLED = True

# 2026-12-01 統合版: 次のATE要求でHOSTを一度だけ自動復旧する。
EXTERNAL_AUTO_RECOVERY = True

# 2026-12-01 ユーザー指定：000001限定の号機照合を暫定停止。FW・INFO・範囲保護は維持。
CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED = False
