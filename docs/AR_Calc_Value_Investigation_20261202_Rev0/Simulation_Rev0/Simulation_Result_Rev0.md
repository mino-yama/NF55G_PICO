# 校正6点 DMM仮想入力・ATE一連処理シミュレーション Rev.0

2026-12-02。本案件の続きとして、今朝の状態へ復元済みの現行Picoソースを使用。FW変更・実機接続・物理UART/USB/SD操作なし。

## 実行範囲と仮定

疑似ATE（BytePort、1バイト分割出力）→FixtureApp／ATE parser・dispatcher／7355 MD?取得処理→疑似DMM（ScriptedLink）→校正Cache／範囲ガード／AD符号化→Mock NF55G／実プロトコル処理→ARデコード→疑似ATE受信バイト列までを実行した。実ATEアプリやPCテストプログラム自体を起動した試験ではない。

各コマンドへ期待文字列を直接返す独立の机上表ではなく、現行Picoの共通処理が作った返却文字列を採取した。DMM値をCacheへ直接注入せず、F?→INIC?→TRS?→RN?→MSR?（旧完了を消費）→MSR?（未完了）→MSR?（新完了）→MD?の実取得処理を通した。

1000倍なしはAD送信前の追加倍率を入れない意味。既定の50A/50mVシャント換算（DMMのV原文→mV→同数値のA候補）は維持している。電圧はVのまま扱う。

2条件を実行：

1. reference_model：必須3回路×A/B全6点。NF55Gの初期point・ADCを明示的に仮定し、AD calcは参考S1.15_r1式を各演算float32として生成。ARは保存pointを整数化して返す参考実装を模擬する。初期値はreference_model.jsonのinitial_memory_assumptionに記載し、現品から読み取った値とは扱わない。
2. photo_replay：提示画像／表のBATT_CHG A/B・BATT_V A/BのAD4応答を固定再生。DMM入力は同じ値、ARは上記の保存値整数化仮定。AD応答とAR応答が同じ実機試行で採取されたという意味ではない。

したがってPicoの返却経路は実行結果であり、NF55Gの実物が今回これらの応答を返すことの保証ではない。calcの実測値・精度を予測する試験ではない。

## 全6点の結果

以下のATE応答はすべて終端CRが付き、単位・取得ID等は取得／照会数値に付かない。

| 校正点 | 疑似DMMのV原文（終端CRLF省略） | CAL_MEASUREのATE返却 | CAL_MEASUREMENTのATE返却 | AR_READのATE返却 |
|---|---|---:|---:|---:|
| DISCHG_I A | `+044.2500E-03` | `44.2500` | `44.2500` | `44` |
| DISCHG_I B | `+000.3000E-03` | `0.3000` | `0.3000` | `0` |
| BATT_CHG A | `+001.8894E-03` | `1.8894` | `1.8894` | `1` |
| BATT_CHG B | `+000.8050E-03` | `0.8050` | `0.8050` | `0` |
| BATT_V A | `+07.94000E+00` | `7.94000` | `7.94000` | `7` |
| BATT_V B | `+04.95000E+00` | `4.95000` | `4.95000` | `4` |

AR値は、参考NF55G実装の「float保存point→整数化」の条件で生成したもの。Picoは受信整数を十進数にしており、取得した0.3000や0.8050をPicoが丸めた結果ではない。

## ATEの実行順

TEST_START→INFO_REFRESH（疑似S1.14B/000001）→各点でCAL_MEASURE、CAL_MEASUREMENT照会、CAL_WRITE、AR_READ、書込み後Cache照会→最後に全点AR_READ→TEST_END→全点Cache失効照会。

全6点では45コマンド、提示応答4点再生では31コマンドを実行し、計76応答を取得。未読応答を残さず、毎回CRまで消費して次のコマンドへ進む。

各点の書込み後照会はすべて `ERR:CAL_MEASUREMENT_INVALID<CR>`。終了後の照会も同じ失効応答。CAL_MEASUREMENT照会に伴うDMM要求・NF55G要求は0件だった。

## 提示AD応答を再生した場合のCAL_WRITE返却

### BATT_CHG A

取得・照会：`1.8894<CR>`

AD応答calc HEX：`44EC3B84`、float32値：1889.85986328125

ATEへ返る書込み応答：

```text
OK:CAL_WRITE:3FF1D7DC:2290:3434454333423834<CR>
```

AR読戻し（保存値を整数化する条件）：`1<CR>`

### BATT_CHG B

取得・照会：`0.8050<CR>`

AD応答calc HEX：`4449766E`、float32値：805.8504638671875

ATEへ返る書込み応答：

```text
OK:CAL_WRITE:3F4E147B:976:3434343937363645<CR>
```

AR読戻し（保存値を整数化する条件）：`0<CR>`

### BATT_V A

取得・照会：`7.94000<CR>`

AD応答calc HEX：`45F7E6EB`、float32値：7932.86474609375

ATEへ返る書込み応答：

```text
OK:CAL_WRITE:40FE147B:2649:3435463745364542<CR>
```

AR読戻し（保存値を整数化する条件）：`7<CR>`

### BATT_V B

取得・照会：`4.95000<CR>`

AD応答calc HEX：`459B527F`、float32値：4970.31201171875

ATEへ返る書込み応答：

```text
OK:CAL_WRITE:409E6666:1654:3435394235323746<CR>
```

AR読戻し（保存値を整数化する条件）：`4<CR>`

特にBATT_CHG B：

```text
ATE -> CAL_MEASURE_BATT_CHG B 4000 MD?<CR>
Pico -> 0.8050<CR>
ATE -> CAL_MEASUREMENT_BATT_CHG? B<CR>
Pico -> 0.8050<CR>
ATE -> CAL_WRITE_BATT_CHG B<CR>
Pico -> OK:CAL_WRITE:3F4E147B:976:3434343937363645<CR>
ATE -> AR_READ_BATT_CHG B<CR>
Pico -> 0<CR>
```

書込み応答の末尾3434343937363645は、ASCII文字列4449766EをさらにHEX化したもの。float32としてデコードすると805.8504638671875。この数値が現行FWで805.8505等の十進数単独へ変換されて返るわけではない。先頭の3F4E147Bは書込み指定値0.805のfloat32であり、末尾のcalcとは区別する。

## 全6点の参考式モデルで生成された書込み応答

次は仮定した初期値・ADCから生成した応答。実機の予測結果や精度判定として使用しない。特に低電流B点など、参考式のオフセット扱いを含む製品補正の適否をこの試験で確定しない。

- DISCHG_I A：`OK:CAL_WRITE:42310000:1820:3437333141323233<CR>`（仮想calc=45474.13671875）
- DISCHG_I B：`OK:CAL_WRITE:3E99999A:61:3434424538343432<CR>`（仮想calc=1524.133056640625）
- BATT_CHG A：`OK:CAL_WRITE:3FF1D7DC:2290:3435313735363742<CR>`（仮想calc=2421.405029296875）
- BATT_CHG B：`OK:CAL_WRITE:3F4E147B:976:3434343935443646<CR>`（仮想calc=805.4598999023438）
- BATT_V A：`OK:CAL_WRITE:40FE147B:2649:3435463431424635<CR>`（仮想calc=7811.49462890625）
- BATT_V B：`OK:CAL_WRITE:409E6666:1654:3435394235323746<CR>`（仮想calc=4970.31201171875）

提示再生とモデル計算でcalcが異なる箇所は、仮定した初期point・ADC・書込み順が異なるため。同一実機状態の再現とは扱わない。ATEの返却形式・小数精度・失効の確認に使用する。

## 検証結果

6チェックすべて成功（Simulation_Checks.log）。全6点の完走、取得/照会の桁保持、AD追加倍率なし、calc原文保持、参考AR整数化、提示BATT_CHG Bの完全一致返却、照会無通信、全応答CR終端を確認。Mock NF55G処理は6点条件19件、4点条件13件。FUなし。実機通信なし。

## 成果物

- [全6点の全45コマンド・戻り値](reference_model_ATE_Transcript.txt)
- [提示AD応答4点を再生した全31コマンド・戻り値](photo_replay_ATE_Transcript.txt)
- reference_model.json / photo_replay.json：ATE応答実HEX、DMM要求、NF55Gフレーム、値の前提を全件保存。
- simulate.py：再実行用スクリプト。既存testsのScriptedLink／BytePortと標準ライブラリを利用。実機接続処理はない。
- Simulation_Checks.log：検証結果。Source_Hashes.json：今回使用した主要PicoソースのSHA-256。

## 未確認事項

実ATEの受信・数値変換、実DMMの応答、現品NF55Gの保存・AR実装・calc精度・再投入保持・停止原因は今回未検証。NF55Gの返却を生成するモデルと現品の実装を同一と見なさない。現在のFWとOpen Issueの状態を変更しない。
