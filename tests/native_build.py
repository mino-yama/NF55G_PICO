"""日本語パス配下のWindows TCCには、標準ヘッダーとライブラリの基準を明示する。"""
import os
from pathlib import Path


def compiler_support_args(compiler):
    # TCC自身の配置先自動検出は日本語パスを破損させるため-Bで上書きする。
    # cc/gccなど他のコンパイラの探索設定は変更しない。
    path = Path(compiler)
    if os.name == 'nt' and path.name.lower() == 'tcc.exe':
        return ['-B' + str(path.resolve().parent)]
    return []
