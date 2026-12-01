# QR HOST Unicode修正版 配置結果

- 対象UID: `A06FEA01012EC137`
- 新版: `qr-arm-unicode-20261201.1`
- Flash: 2 MiBを退避・独立verify後、修正版をload/verify・独立verify。UIDと新版を読み戻し確認し、通常再起動を要求済み。
- 実QRリーダーによる読取は未実施。
- [配置ログ相当のmanifest](manifest.json)、[退避SHA-256](backup.sha256)、[退避Flash](before_flash_2MB.bin)。

## 表示用テストデータ

ASCIIピリオド版:

```text
US250A-CGXE-009491-101A5.2601000001
```

半角中点 U+FF65 版（HOST出力ではASCIIピリオドへ正規化）:

```text
US250A-CGXE-009491-101A5･2601000001
```

どちらもHOST出力期待値は `US250A-CGXE-009491-101A5.2601000001`、SS候補は `FFFFFFA5. 26010000010000000000000000000000000000FF`（50 ASCII bytes）。

[生成QR画像一覧](../QR_REV_Unicode_Samples_20261201/README.md)
