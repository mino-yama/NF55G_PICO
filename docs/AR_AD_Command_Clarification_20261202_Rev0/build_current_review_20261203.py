"""現行コードと配置記録を根拠にAD/ARと関連コマンドの読取り専用レビュー資料を作る。"""
import hashlib,html,json,sys
from html.parser import HTMLParser
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
sys.path.insert(0,str(ROOT))
from src.command_parser import parse_ate_command,ParseError
from src.calibration_write import ad_calculated_reply
REV='Current_Command_Review_20261203_Rev0'
verification=json.loads((ROOT/'docs/AD_Read_20261202_Rev0/Deployment_Rev0/Verification.json').read_text(encoding='utf-8'))
sources=['src/command_parser.py','src/main.py','src/calibration_write.py','src/calibration_acquisition.py',
 'src/calibration_measurement.py','src/calibration_guard.py','src/numeric_response.py',
 'src/nf55_command.py','src/nf55_decode.py','src/command_dispatcher.py','src/config.py',
 'calibration_limits.py','src/external_instrument_contract.py','src/external_instrument_link.py',
 'docs/AD_Read_20261202_Rev0/Deployment_Rev0/Verification.json',
 'docs/AD_Read_20261202_Rev0/AR_Read_All_20261202_185351/Final_Result.json','docs/AR_AD_Command_Clarification_20261202_Rev0/Decision_Rev1.md']
hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in sources}
checks={n:{'current':hashes[n],'deployment_record':verification['hashes'].get('/'+n),
 'matches':hashes[n]==verification['hashes'].get('/'+n)} for n in sources if '/'+n in verification['hashes']}
assert all(v['matches'] for n,v in checks.items() if n!='src/config.py')
deployed_config=ROOT/'docs/AD_Read_20261202_Rev0/Deployment_Rev0/backup/src/config.py'
assert hashlib.sha256(deployed_config.read_bytes()).hexdigest()==verification['hashes']['/src/config.py']
circuits=[('1','DISCHG_I','バッテリ放電電流'),('2','BATT_V','バッテリ電圧'),('3','ACDC12V_V','AC/DC 12V電圧'),('4','BATT_CHG','バッテリ充電電流'),('5','12VOUT_V','12V出力電圧')]
samples=[]
def check(command,expected=None):
 try:
  p=parse_ate_command(command);value={'command':command,'name':p.name,'category':p.category}
  if expected:assert p.name==expected,(command,p.name,expected)
 except ParseError as e:
  value={'command':command,'error':str(e)}
 samples.append(value)
 return value
for _,target,_ in circuits:
 for point in ('A','B'):
  for prefix,name in [('AR_READ_','AR_READ'),('AD_READ_','AD_READ'),('AR_NF_READ_','AR_NF_READ')]:
   check(prefix+target+' '+point,name)
for target in ('DISCHG_I','BATT_CHG','BATT_V'):
 for point in ('A','B'):
  check('CAL_MEASURE_'+target+' '+point+' 4000 MD?')
  check('CAL_MEASUREMENT_'+target+'? '+point)
  check('CAL_WRITE_'+target+' '+point,'CAL_WRITE_LATEST')
for command in ('CAL_MEASURE BATT_CHG B 4000 MD?','CAL_MEASUREMENT? 00000001-00000001-BATT_CHG-A',
 'CAL_WRITE 00000001-00000001-BATT_CHG-A','AD_4_B_0.805','AD_BATT_CHG_B_0.805',
 'AD_VERIFY','AD_VERIFY_BATT_CHG A','AR_REFRESH','AR_BATT_CHG_P1_REF?','AD','AR','AD_READ','AR_READ',
 'EXT_QUERY 2500 MD?','EXT_QUERY_VALUE 2500 MD?','EXT_SEND 2500 R3',
 'HOST_INFO? METER','HOST_RESET METER','TEST_START','TEST_END','INFO_REFRESH','FW_REV?','UNIT_SERIAL?',
 'DATA_REFRESH','BATT_VOLT?','CHG_CURR?','BATT_CURR?','VOUT12?',
 'SD_STATUS?','SD_USAGE?','LOG_DROP_COUNT?','SD_REINIT','COMM_STATUS?','RETRY_COUNT?','PICO_SELF_CHECK?','NF_COMM_CHECK?'):
 check(command)
for target in ('DISCHG_I','BATT_CHG','BATT_V'):
 pass
facts={'review_date':'2026-12-03','basis':'current source + 2026-12-02 deployment records; no live device access',
 'release':verification['release'],'source_hashes':hashes,'deployment_hash_checks':checks,
 'deployed_config_backup_sha256':verification['hashes']['/src/config.py'],
 'parser_checks':samples,'parser_check_count':len(samples),
 'firmware_changed':False,'product_commands_sent':False}
(BASE/(REV+'_Evidence.json')).write_text(json.dumps(facts,ensure_ascii=False,indent=2),encoding='utf-8')

parts=[]
def p(text):parts.append('<p>'+text+'</p>')
def h(n,title):parts.append('<h2 id="s'+str(n)+'">'+str(n)+'. '+title+'</h2>')
def table(headers,rows):
 parts.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in headers)+'</tr></thead><tbody>')
 for row in rows:parts.append('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>')
 parts.append('</tbody></table></div>')
def code(s):return '<code>'+html.escape(s)+'</code>'
def pre(s):parts.append('<pre>'+html.escape(s)+'</pre>')
def link(relative,label):return '<a href="'+relative+'">'+label+'</a>'
parts.append('<header><div class="date">2026年12月3日　Rev.0　現状整理・見直し用</div><h1>AD ARおよび附属コマンドの機能整理</h1></header>')
p('主な区別は、<strong>ADは校正値の書込み、ARは製品に保存された補正情報の読出し、AD_READはPicoに保存した直近AD応答の表示</strong>です。DMMの測定値、AD応答のcalc_value、AR応答のREF、通常運転データは別の値として扱います。')
p('本資料は実装済みの状態を整理したもので、新しい仕様の承認・変更ではありません。2026年12月2日の最終配置版 '+code(verification['release'])+' と現行コードを照合しました。今回Picoには接続せず、FW変更・再配置・校正書込みを行っていません。最終の実機配置確認は12月2日です。')
parts.append('<nav>'+''.join('<a href="#s'+str(i)+'">'+x+'</a>' for i,x in [(1,'製品コマンド'),(2,'主要ATE一覧'),(3,'全ポイント'),(4,'戻り値'),(5,'条件・失効'),(6,'設定・範囲'),(7,'附属コマンド'),(8,'実行手順'),(9,'異常'),(10,'履歴'),(11,'検証段階'),(12,'見直し項目'),(13,'根拠')])+'</nav>')
h(1,'NF55Gの製品コマンドとデータの区別')
table(['対象','役割・データ','通信時の形式','書込み・取得時点'],[
 ['NF55G AD（ADJUST）','指定校正点へ実測基準値を設定し、応答でADCとcalc_valueを返す','要求DATA：TYPE1＋POINT1＋VALUE8＝10文字。VALUE8はfloat32のASCII HEX。応答DATA：TYPE1＋POINT1＋ADC6＋calc8＝16文字、フレーム22 bytes。','EEPROM書込みを伴う。calcはこのAD処理時に取得する。単独の読出し用途でADを再送しない。'],
 ['NF55G AR（ADJUST READ）','製品に保存された5回路×2点の補正情報を一括取得','要求DATAなし。応答DATA：10組×（ADC6＋REF8）＝140文字、フレーム146 bytes。','校正値を書き換えない。各点の保存ADCとREF。AD応答calc_valueとは別欄。'],
 ['DMM取得値','校正に使用する外部実測値。電流はシャントDC電圧から換算','ATEへは校正候補A/Vの数値。元のDMM原文・符号・単位はログ保持。','取得時の実測。まだNF55Gへ書かれていない。'],
 ['AD応答calc_value','NF55GがAD応答に載せた補正後計算値','IEEE754 float32ビット列を正確な固定小数点10進文字列へ展開。','書込み指定値そのものでも、現在時刻の連続測定値でもない。'],
 ['AR応答REF','保存補正点の参照値。参考製品FWは保存pointを整数化して送信','現行PicoはREF8を非負HEX整数として変換。','AR取得時の保存情報だが、応答に小数情報がなければPicoで復元できない。'],
 ['通常運転データ（D0）','運転中の電圧・電流等','DATA_REFRESHで取得し個別QueryでCacheを読む。','AD応答calcやAR補正点の代替とせず、別検査項目として扱う。']])
p('原典照合：参考製品FW S1.13／S1.15_r1のコマンド表・AD処理は上記対応。実機AR応答も整数HEXでした。接続製品S1.14Bと参考ソースの完全一致、製品内部の小数保持・正式REF単位は未確定です。')

h(2,'PicoにATEから送る主要コマンド一覧')
table(['ATEコマンド書式','機能と対象','通信・校正書込み','成功時のATE戻り値','条件・注意'],[
 [code('CAL_MEASURE_<回路> <A|B> <timeout_ms> <測定命令>'),'DMMから新規取得。3回路6点。','DMM通信あり／NF55Gなし／校正書込みなし。','校正候補の絶対値10進数（AまたはV）。','timeoutは1～10000ms。MD?／READ?／:READ?のみ。非同期完了応答を待つ。'],
 [code('CAL_MEASURE <回路> <A|B> <timeout_ms> <測定命令>'),'上と同じ取得機能の汎用書式。','上と同じ。','上と同じ。','回路を引数として指定する別名。'],
 [code('CAL_MEASUREMENT_<回路>? <A|B>'),'最新のDMM測定Cacheを照会し、書込み候補を確認済みにする。3回路6点。','追加通信なし／書込みなし。','絶対値の校正候補数値。','取得成功だけでは照会済みにならない。Cache方式CAL_WRITEの前に実行。'],
 [code('CAL_MEASUREMENT? <取得ID>'),'取得ID指定でCache照会し、その取得値を確認済みにする。','追加通信なし／書込みなし。','最新書式では数値単独。旧詳細付きOK応答ではない。','既存ID互換入口。IDはログ等の取得tokenから識別。現在の通常取得応答は数値のみで、IDを返さない。'],
 [code('CAL_WRITE_<回路> <A|B>'),'指定点の照会済みDMM Cache値を校正書込み。3回路6点。','NF55G ADを1件送信／EEPROM書込みあり。','AD応答calc_valueの小数付き数値。DMM値やOKではない。','同点最新値・照会済み・試行/個体・範囲を確認。再測定はしない。'],
 [code('CAL_WRITE <取得ID>'),'取得IDを使う旧書込み入口。','NF55G AD／EEPROM書込みあり。','AD応答calc_valueの小数付き数値。','現行実装ではBATT_CHG Aのみに限定。全回路共通入口ではない。'],
 [code('AD_<TYPE>_<A|B>_<値>'),'ATEに書いた実測値を直接採用。TYPEは1～5。','NF55G AD／EEPROM書込みあり。','AD応答calc_valueの小数付き数値。','値はA/V。DMM取得・Cache照会は不要。試行・個体・範囲条件は維持。負数は絶対値採用。'],
 [code('AD_<回路>_<A|B>_<値>'),'上記直接指定の回路名書式。','上と同じ。','上と同じ。','例：AD_BATT_CHG_B_0.805。空白引数を付けず、全体を1コマンド名にする。'],
 [code('AD_READ_<回路> <A|B>'),'指定点の直近正常AD応答calcをPicoのRAMから表示。5回路10点。','NF55G・DMM通信なし／校正書込みなし。','保存したAD calcと同じ数値。','同一試行・同一製品限定。未取得・失効はAD_CALC_UNAVAILABLE。現在値の再計算・新規読出しではない。'],
 [code('AR_READ_<回路> <A|B>'),'NF55GへARを送り、指定点のREFだけを選択。5回路10点。','実NF55G AR通信あり／校正書込みなし。','選択REFを小数点付き10進数へ変換。例43.0。','毎回全10点AR応答を取得する。直前ADの成功やRAM calc保存は不要。試行・INFO確認は必要。'],
 [code('AR_NF_READ_<回路> <A|B>'),'実AR読出しの旧診断互換入口。5回路10点。','実NF55G AR通信あり／校正書込みなし。','REFの整数文字列。例43。','AR_READと同じデータ出所だが書式は異なる。小数点付き返却の例外として要確認。'],
 [code('AD_VERIFY')+'／'+code('AD_VERIFY_<回路>'),'旧比較・照合コマンド。','無送信で拒否。',code('ERR:VERIFY_DISABLED'),'Picoで書込み値と読戻し値の一致判定、製品PASS/FAIL判定をしない。']])
p('例の「&lt;回路&gt;」などは書式の説明であり、山括弧ごと送信しません。コマンド名・回路名・A/Bは大文字で指定します。')

h(3,'回路・ポイントと具体的コマンドを全列挙')
table(['TYPE','回路','名称','DMM取得・Cache書込み','直接AD／AR_READ／AD_READ'],[[t,code(c),n,'対応（A/B）' if c in ('DISCHG_I','BATT_CHG','BATT_V') else '未対応','対応（A/B）'] for t,c,n in circuits])
rows=[]
for t,c,_ in circuits:
 for point in ('A','B'):
  rows.append([t,point,code('AR_READ_'+c+' '+point),code('AD_READ_'+c+' '+point),code('AR_NF_READ_'+c+' '+point),code('AD_'+t+'_'+point+'_値')])
table(['TYPE','点','実AR読出し','AD calc保存値照会','旧AR診断','直接書込み書式（値を実測値へ置換）'],rows)
table(['対象点','新規測定','DMM Cache照会','Cache値書込み'],[[code(c+' '+pt),code('CAL_MEASURE_'+c+' '+pt+' 4000 MD?'),code('CAL_MEASUREMENT_'+c+'? '+pt),code('CAL_WRITE_'+c+' '+pt)] for c in ('DISCHG_I','BATT_CHG','BATT_V') for pt in ('A','B')])
p('A→製品POINT1、B→POINT2。TYPE番号とADC生値を混同しないでください。TYPE3/5の直接書込みは存在しますが、必須校正工程の3回路を増やす仕様決定ではありません。')

h(4,'ATEへの戻り値と単位・小数桁の扱い')
calc=ad_calculated_reply(b'4449766E')
table(['処理','ATE返却の例','実装上の意味'],[
 ['DMM取得・DMM Cache照会',code('0.8050'),'校正候補A/Vの絶対値。入力の有効桁を保ち、指数表記を固定小数点へ展開。'],
 ['AD書込み応答／AD_READ',code(calc),'仮にAD応答calcが4449766Eならこの値。実機が常にこの値を返すという期待値ではない。float32の値を正確に10進展開。'],
 ['AR_READ',code('43.0'),'REF8=0000002Bを10進数化し.0を付加。製品から43.xを受け取ったという意味ではない。'],
 ['AR_NF_READ（互換診断）',code('43'),'整数REFの旧書式。現在の実装では.0を付けない。'],
 ['通信・Cache・条件異常',code('ERR:AD_CALC_UNAVAILABLE')+'など','数値の0や以前の値へ置換しない。ATEは数値の前にエラー文字列を識別する。'],
 ['成功したTEST_START/INFO_REFRESH/TEST_END等',code('OK'),'補助制御の返却。全コマンドが数値単独ではない。']])
p('ATEの応答終端はCR（0x0D）。数値応答に単位やOK接頭辞は付けません。<strong>「丸めなし」は受信calcを返す処理の仕様</strong>です。AD入力を製品形式のfloat32にする際の表現誤差までなくす意味ではありません。NaN/Infや不正HEXは成功数値にしません。calcの0.0／-0.0は有効値です。')
p('AD入力は電流A・電圧V。NF55Gのcalc応答は確認ログではmA/mV相当であり、Picoは追加換算せずその数値を返します。例：書込み0.805 Aに対してcalcが約805.85 mAでも、1000倍をPicoで再付加したことにはなりません。AR REFの正式単位・小数表現は別の未確定事項であり、AD calcと同単位と推定しません。')
p('DMM電流取得には<strong>50A/50mVシャントの物理換算</strong>があります。DMMのV応答をmVへ正規化し、そのmVと同じ数値をAとして校正候補にします。これは取消済みの「NF55G送信直前にさらに1000倍する処理」と別です。元の負号は診断ログへ保持し、校正候補と書込み値は絶対値です。BATT_VはVのままです。')

h(5,'実行条件と保存値が消える条件')
table(['条件／操作','DMM Cacheへの影響','AD_READ用calcへの影響','AR_READへの影響'],[
 ['TEST_STARTで新試行成立','取得世代を更新し旧値を破棄。','全点を破棄。','新試行内でINFOを取得し条件を満たせば実AR読出し可能。'],
 ['TEST_END成立／Pico再起動','破棄。','全点を破棄。','製品保存補正値を消す操作ではない。ただしPicoの試行外ガードにより拒否。'],
 ['同点DMM新規取得開始','同点旧測定値を先に破棄。取得失敗でも旧値へ戻さない。','DMM取得だけでは新しいAD calcに更新されない。','新しいDMM値の存在を条件にしない。'],
 ['対象点の有効な書込み処理へ入る','範囲拒否ではDMM Cacheを保持。成功/成否不明では使用値を失効。','その点の旧calcを先に破棄。範囲拒否・タイムアウト・不正応答後に旧値へ戻さない。','書込み失敗後でも実AR読出し自体は可能。'],
 ['直接ADの成功／成否不明','同じ回路のA/B測定値と照会済み記録を失効。','正常応答時のみその点のcalcを保存。他点は再計算しない。','DATA/AR Cacheを無効化。AR_READは個別に実通信。'],
 ['INFO条件不成立／FW・製品識別不一致','書込み条件を満たさない。','ガード不成立で全calcを破棄。保存時とFW_REV/UNIT_SERIALが違う点も返さない。','対応FW/個体確認を満たすまで拒否。'],
 ['構文不正でパーサが拒否','書込み処理に入らない。','構文拒否は、対象点の書込み処理開始と同義ではない。','無効コマンドとして扱う。']])
p('書込み・AR_READ・AD_READの共通条件：校正診断有効、NF55G接続、有効試行、INFOのFW_REV=S1.14B、6桁数字のUNIT_SERIAL、通信待機。号機限定フラグがTrueのときは000001のみ。配置記録では限定フラグFalseなので000832も受付対象です。INFO_REFRESHとFW_REV?/UNIT_SERIAL?の照会を混同せず、Queryだけで自動取得しません。')
p('AD_READはNF55Gへ送信しませんが、現実装では共通入口のBUSY・試行・個体ガードを受けます。製品のEEPROM値が残っていることと、PicoのRAM calcが残っていることは別です。')

h(6,'配置設定と校正書込み許可範囲')
table(['設定','PCの標準src/config.py','12/2の配置済み記録','意味'],[
 ['CALIBRATION_SAMPLE_ENABLED','False','True','標準ソースでは無効。Picoの個体設定で診断書込み/読出し機能を有効化。'],
 ['CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED','False','False','000001限定を停止。ただし対応FW・6桁号機確認は維持。'],
 ['EXTERNAL_INSTRUMENT_ENABLED','標準設定と個体設定を区別','True','DMM HOST経路を使用可能にする。接続成立・DMM機能設定の保証ではない。'],
 ['ATE_RESPONSE_TERMINATOR','CR','CR','ATE返却終端。'],
 ['T2_AR_MS','100','100','ARのACK後応答期限。'],
 ['calibration_limits.py','20261201-Rev0','SHA一致','必須6点の書込み許可範囲。製品PASS/FAIL規格とは別。']])
table(['対象','A点下限～上限','B点下限～上限','単位'],[
 ['DISCHG_I','35.2～52.8','0.24～0.36','A'],['BATT_CHG','1.48～2.22','0.4～0.9','A'],['BATT_V','6.4～9.6','4.0～6.0','V'],
 ['ACDC12V_V／12VOUT_V','Picoにこの範囲設定なし','Picoにこの範囲設定なし','直接ADの有限float32形式・試行/個体条件は適用']])
p('境界を含めて許可。3回路6点の設定に欠落・不正があれば、この6点の書込みを無送信で拒否します。範囲外を丸めて範囲へ入れたり、目標値へ置換したりしません。例えばDISCHG_I Bの0.4254 Aは上限0.36 Aを超え、CAL_WRITE_RANGE／AD_WRITE_RANGEになります。TYPE3/5に未指定の範囲を推定追加していません。')

h(7,'附属コマンドと通常データ読出し')
table(['コマンド','機能・通信','返却／注意'],[
 [code('TEST_START')+'／'+code('TEST_END'),'試行・ログ・RAM保存値の開始/終了。これ自体は校正値を書かない。','終了成立で測定Cacheとcalcを消す。通信BUSY中にTEST_ENDが拒否/延期される場合は、終了成立を確認する。'],
 [code('INFO_REFRESH'),'NF55G D5でFW・号機情報を明示取得しINFO Cacheを更新。','成功OK。書込み/読出しの製品識別根拠。'],
 [code('FW_REV?')+'／'+code('UNIT_SERIAL?'),'INFO Cache照会のみ。','文字列。INFO未取得ならCACHE_INVALID。製品への自動通信なし。'],
 [code('EXT_QUERY <ms> <本文>'),'外部測定器へ送信し原文応答を取得。',code('OK:EXT_RX:<長さ>:<HEX>')+'。数値単独ではない。DMM校正Cacheは作らない。'],
 [code('EXT_QUERY_VALUE <ms> <本文>'),'外部測定器へ送信し単一数値応答を10進数へ展開。','符号を含む数値単独。CAL_MEASUREの絶対値返却とは違う。OL/NaN/Inf等を拒否。校正Cacheは作らない。'],
 [code('EXT_SEND <ms> <本文>'),'外部測定器への送信のみ。','OK:EXT_TX。本文次第で測定器設定が変わる。NF55G校正書込みとは別。'],
 [code('HOST_INFO? METER')+'／'+code('HOST_RESET METER'),'測定器HOSTの情報照会／HOST再初期化。','DMM接続確認用。RESETは状態を変える操作で、単なる照会ではない。'],
 [code('DATA_REFRESH'),'NF55G D0で通常運転データを明示取得しDATA Cache更新。','成功OK。T2は300ms。AD応答calcやAR保存補正点とは別データ。'],
 [code('BATT_VOLT?')+'／'+code('CHG_VOLT?')+'／'+code('VOUT12?'),'DATA Cacheの通常電圧を照会。','V単位の固定小数点文字列。更新はDATA_REFRESHで行う。'],
 [code('BATT_CURR?')+'／'+code('CHG_CURR?')+'／'+code('IOUT12?'),'DATA Cacheの通常電流を照会。','現在はmA整数文字列。AD calcの無丸めfloat32表示とは別。'],
 [code('SD_STATUS?')+'／'+code('SD_USAGE?')+'／'+code('LOG_DROP_COUNT?'),'ログ状態・使用状況・欠落数の照会。','数値/状態文字列等。通信成功とログ保存成功は別に確認する。'],
 [code('COMM_STATUS?')+'／'+code('RETRY_COUNT?')+'／'+code('PICO_SELF_CHECK?'),'通信状態・直近再送回数・治具自己診断。','製品精度/製品PASSを示すものではない。'],
 [code('SD_REINIT'),'SD再認識操作。','状態を変える保守操作。通常のAR/AD_READ前に自動実行する操作ではない。']])
p('附属コマンドはAD/AR工程に直接関係するものを対象としています。電源制御、設定変更、QR書込み、RTC、履歴全項目等の全ATEコマンド一覧ではありません。')

h(8,'実機再試験の実行順序')
p('<strong>DMM Cache方式（必須3回路6点）</strong>。以下はBATT_CHG Bの書式例です。電源・負荷条件の設定と値の妥当性確認はATE側で行います。')
pre('TEST_START\nINFO_REFRESH\nFW_REV?\nUNIT_SERIAL?\n\nCAL_MEASURE_BATT_CHG B 4000 MD?\nCAL_MEASUREMENT_BATT_CHG? B\nCAL_WRITE_BATT_CHG B\nAD_READ_BATT_CHG B\nAR_READ_BATT_CHG B\n\n# 他の必要点も取得→照会→書込み→確認の順で実行\nTEST_END')
p('CAL_WRITEの成功数値と、その直後の同点AD_READ数値は同じAD応答に由来するため一致する仕様です。独立したEEPROM読戻し照合ではありません。AR_READは別のREFなので、このcalcと同値であることを期待しません。各応答を待ち、ERR時に後続書込みへ自動継続しません。#行は手順説明であり、ATEへ送信しません。')
p('<strong>直接指定方式</strong>：DMMから別途確認した実測値が0.805 Aの場合の書式例。校正値を書き換えるので、検査条件を成立させて実測値を指定します。')
pre('TEST_START\nINFO_REFRESH\nAD_4_B_0.805\nAD_READ_BATT_CHG B\nAR_READ_BATT_CHG B\nTEST_END')
p('<strong>保存補正情報だけを読む場合</strong>：ADやCAL_WRITEは不要。TEST_START→INFO_REFRESH→AR_READ対象点→TEST_ENDの順で可能です。全10点へAR_READを出すと、Picoは10回ARを送り、毎回全点応答から1点を選びます。1回で全10点をATEへ返すAR_READ_ALL等は現行未実装です。')

h(9,'代表的なエラーと通信条件')
table(['返却／条件','意味・扱い'],[
 [code('ERR:CAL_WRITE_DISABLED')+'／'+code('ERR:CAL_READBACK_DISABLED'),'診断機能が無効、または対応オブジェクトがない。標準PC設定Falseと配置設定Trueの差に注意。'],
 [code('ERR:CAL_NO_ACTIVE_TRIAL'),'試行外。EEPROM校正値が消えた意味ではない。'],
 [code('ERR:CAL_SAMPLE_IDENTITY'),'INFO未取得・非対応FW・不正号機・有効な号機制限不一致等。'],
 [code('ERR:CAL_MEASUREMENT_INVALID')+'／'+code('ERR:CAL_WRITE_NOT_QUERIED'),'有効DMM Cacheがない／取得値の照会を実行していない。'],
 [code('ERR:CAL_WRITE_RANGE')+'／'+code('ERR:AD_WRITE_RANGE'),'許可範囲外で書込み前に拒否。設定不良は末尾SETTINGS。'],
 [code('ERR:AD_CALC_UNAVAILABLE'),'同点の有効な正常AD応答calc保存値がない。0では補完しない。'],
 [code('ERR:BUSY')+'／'+code('ERR:CAL_BUSY'),'NF55Gの遅着・未処理受信、別通信、DMM取得など。通信が完了/静穏になってから次の要求を出す。'],
 [code('ERR:AR_READ_TIMEOUT')+'／'+code('ERR:AR_NF_READ_TIMEOUT'),'ACK_TIMEOUTとRESP_TIMEOUTをこのATE名にまとめる。原因の区別はログで確認する。'],
 [code('ERR:CAL_WRITE_<原因>:AMBIGUOUS=1')+'／'+code('ERR:AD_WRITE_<原因>:AMBIGUOUS=1'),'実行成否不明。既に製品へ反映された可能性がある。成功扱いや無条件再書込みをしない。'],
 [code('ERR:AR_READ_RESPONSE')+'／'+code('ERR:AD_WRITE_RESPONSE:AMBIGUOUS=1'),'REF不正、calc不正/NaN/Inf、形式・対象点異常等。旧値で代用しない。']])
p('共通ACK期限T1は200ms（暫定）。ADのACK後T2は1000ms、ARは100ms。AD/ARのCommand Retryは明示的に無効。BCC/フレーム異常時のResponse Retryは別管理で最大1回、製品応答へのNAKはplain 0x15です。通信は常に1件のみ。SD write/flushはNF55G通信中に行わずRAM Queueを使用します。Protocol SUCCESSは製品PASSではありません。')

h(10,'過去仕様と現在の仕様、指示訂正の経緯')
table(['時期・指示','当時の挙動／現在の扱い'],[
 ['12/2の「AR_READ参考表示版」（15時頃と認識されていた版）','AR_READは直近AD応答calcのRAM表示。NF55GへARを送らなかった。小数付き値を表示できたのはこの保存値表示。'],
 ['現在のAR_READ','実ARを毎回送信する補正REF読出し。旧参考表示版とは意味が変わっている。'],
 ['現在のAD_READ','旧AR_READ参考表示に相当する機能を別名へ分離。製品のADを再送しない。'],
 ['1000倍の追加送信指示','12/2に取消し済み。NF55GへはA/V float32値を送信し、追加1000倍はしない。DMMのシャント物理換算とは別。'],
 ['山田による指示訂正','方針決定者・山田は、AR=書込み・AD=計算値専用読出しと取り違えた指示を出したことを明示し、AD=書込み/AR=補正情報読出しへ訂正。本人の指示で記録済み。'],
 ['Code側の説明・実装経緯','Pico側コマンド名と製品コマンド名、保存値と独立読出しの説明が不足して認識確認が往復した経緯も保持。製品不具合の原因を山田の指示と断定しない。']])
p(link('Decision_Rev1.md','確定方針・指示訂正記録')+'を参照。過去資料は当時の経緯として保持し、最新の確定仕様へ読み替えます。')

h(11,'確認済みの開発段階と残る実機確認')
actual=json.loads((ROOT/'docs/AD_Read_20261202_Rev0/AR_Read_All_20261202_185351/Final_Result.json').read_text(encoding='utf-8'))
table(['項目','確認状態'],[
 ['最終配布・配置版',verification['release']+'。12/2に対象3ファイル配置、53ファイルの再起動後SHA一致。個体設定を保持。'],
 ['現行コードとの一致','今回確認した対象コード/範囲設定は配置記録のSHAと一致。src/config.pyの標準Falseと配置済みTrueは意図的差分。現在実機への再接続・再ハッシュ取得はしていない。'],
 ['Host/Mock','配置時の全723件成功。確定方針確認時の関連34件成功。今回は既存結果を根拠とし、実装を変えていないため再実行していない。'],
 ['Pico実MicroPython','隔離MockでAD_READ全10点の正確な小数/CR、無通信、未取得エラーを確認。これらの数値はMock入力で、製品実測値ではない。'],
 ['実NF55G AR_READ','12/2、S1.14B・号機000832、確認試行T001575で全10点取得。初回タイムアウト/BUSY後に未取得4点を再実行し成功。'],
 ['実製品のAD→AD_READ','12/2適用後の実機再試験は未実施。12/3に同一試行でAD成功→AD_READを確認する予定として合意。実施済みとは扱わない。'],
 ['ATE実線','Picoの共通ATE入口の返却と隔離UART出力は確認済み。実ATEアプリの受信・全桁保持・表示/判定は未確認。']])
table(['12/2実AR_READ結果','A点 ATE返却','B点 ATE返却'],[[c,code(actual['results']['AR_READ_'+c+' A']),code(actual['results']['AR_READ_'+c+' B'])] for _,c,_ in circuits])
p('この実ARの表は小数付きcalcの表ではありません。最終確認試行は終了済み、SD OK/drop0・COM14解放の記録があります。以後の装置状態は今回確認していません。')

h(12,'見直し時に山田が判断する項目')
table(['論点','現状','判断時の区別'],[
 ['AR_READとAD_READの意味','AR_READ=実AR、AD_READ=RAM calcで実装・確定。','この名称と意味をATE手順/画面でも統一するか。現在は仕様変更しない。'],
 ['calcの保存期間','同一試行限定、終了/再起動で消える。','試行後も見たい場合は別の履歴表示要件。NF55Gの現在値読出しやEEPROM照合とは分ける。'],
 ['AR_REFの小数','実機ARは整数HEX。Picoは.0を付ける。','書込み小数値の独立読戻しが必要なら製品FWの正式仕様確認が必要。Picoに小数を推定させない。'],
 ['AR_NF_READの整数書式','旧診断名だけ43のように返す。','互換維持/非推奨/小数書式統一のどれを採るかは別途決定。全数値応答が小数付きという理解には例外。'],
 ['直接AD TYPE3/5','存在するがPicoに個別範囲設定なし。','必須工程への追加、限界値の定義・承認とは別。'],
 ['旧CAL_WRITE取得ID入口','BATT_CHG Aのみ。','ATE標準を回路名形式へ統一するか。'],
 ['電流候補の絶対値化とシャント倍率','現行の明示仕様として維持。','AD送信追加1000倍取消しと混同せず、測定器設定/シャント条件と一緒に確認。'],
 ['ARの100ms期限と遅着','実機でタイムアウト後BUSYを観測。','期限変更を独断で行わず、正式製品仕様とログで判断。300ms静穏は前日の保守再試験の待ち方でありFW自動再送仕様ではない。'],
 ['Picoで比較するか','無判定。AD_VERIFYは停止。','calc保存値の一致は同じ応答の再表示。製品精度・独立読戻し・PASS/FAILはATEの別検査。']])

h(13,'根拠ファイルと今回の照合記録')
p('構文は現行parse_ate_commandで'+str(len(samples))+'件照合しました。構文受付は実行条件成立・製品通信成功を意味しません。今回実機へ送信したコマンドはありません。')
special=[]
for cmd in ('AD','AR','AD_READ','AR_READ','AR_REFRESH','AR_BATT_CHG_P1_REF?','AD_VERIFY'):
 r=next(x for x in samples if x['command']==cmd)
 special.append([code(cmd),code(r.get('error',r.get('category',''))),'旧資料の名前や省略名をそのまま現行ATEコマンドとして使用しない。'])
table(['そのまま送ると誤認しやすい名前','現行パーサ上の結果','注意'],special)
p('UNKNOWN分類は最終的にERR:UNKNOWN_CMDとなります。NF55Gの生フレームAD/ARと、PicoのATEコマンド書式は別です。AD_READ/AR_READは本資料中の略称で、実送信には回路とA/Bを指定します。')
table(['根拠','参照目的'],[
 [link('../../../src/calibration_write.py','src/calibration_write.py'),'AD書込み・calc展開・AR_REF変換・保存値・ガード・期限。'],
 [link('../../../src/command_parser.py','src/command_parser.py')+' / '+link('../../../src/main.py','src/main.py'),'受付名・構文・分岐・照会済み・試行失効。'],
 [link('../../../src/calibration_acquisition.py','src/calibration_acquisition.py')+' / '+link('../../../src/calibration_measurement.py','src/calibration_measurement.py'),'DMM取得・7355手順・シャント換算・Cache。'],
 [link('../../../calibration_limits.py','calibration_limits.py')+' / '+link('../../../src/calibration_guard.py','src/calibration_guard.py'),'許可範囲と全6点設定検証。'],
 [link('../AD_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md','AD_READ最終配置結果'),'配置版・実MicroPython試験・実機未確認範囲。'],
 [link('../AD_Read_20261202_Rev0/AR_Read_All_20261202_185351/Final_Result.md','実AR_READ全10点結果'),'12/2の製品応答・初回異常と再実行。'],
 [link('Review_Rev0.md','製品FW原典照合')+' / '+link('Decision_Rev1.md','確定方針と指示訂正'),'名称の経緯・参考FWと現物の限界。'],
 [link(REV+'_Evidence.json','今回の根拠SHAと全構文照合'),'対象ソースSHA、配置記録照合、設定差分、コマンド受付の機械確認。']])
parts.append('<footer>本資料は見直し用の現状記録です。山田の追加決定なしに、保持期間・数値尺度・通信期限・許可範囲・コマンド名を変更していません。</footer>')
style='''body{font-family:"Yu Gothic","Meiryo",sans-serif;max-width:1500px;margin:24px auto;padding:0 24px;color:#182333;line-height:1.75;background:#fff}h1{font-size:28px;line-height:1.4}h2{font-size:21px;margin-top:44px;border-bottom:2px solid #2e557c;padding-bottom:8px}p{max-width:1100px}a{color:#164b85}.date,footer{color:#526275}nav{display:flex;flex-wrap:wrap;gap:10px 20px;padding:16px;background:#eef3f8}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.65;margin:18px 0}th,td{border:1px solid #c9d2dd;padding:10px 12px;text-align:left;vertical-align:top}th{background:#edf2f7}tbody tr:nth-child(even){background:#fafbfd}code,pre{font-family:Consolas,"Meiryo",monospace;font-size:.95em}code{overflow-wrap:anywhere}pre{padding:18px;background:#f1f4f8;white-space:pre-wrap}.table-wrap{overflow-x:auto}footer{border-top:1px solid #ccc;padding-top:20px;margin-top:40px}@media print{body{max-width:none;margin:0;padding:0;font-size:10pt}h2{break-after:avoid}tr{break-inside:avoid}nav{display:none}table{font-size:8pt}a{color:inherit;text-decoration:none}.table-wrap{overflow:visible}}'''
document='<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AD AR附属コマンド 現状整理 2026-12-03 Rev0</title><style>'+style+'</style></head><body>'+''.join(parts).replace('href="../../../src/','href="../../src/').replace('href="../../../calibration_limits.py','href="../../calibration_limits.py')+'</body></html>'
class Validate(HTMLParser):
 def __init__(self):super().__init__();self.tables=0;self.rows=0
 def handle_starttag(self,tag,attrs):
  if tag=='table':self.tables+=1
  if tag=='tr':self.rows+=1
v=Validate();v.feed(document);v.close()
assert v.tables>=12 and v.rows>=100
path=BASE/(REV+'.html');assert not path.exists();path.write_text(document,encoding='utf-8')
print(json.dumps({'file':str(path),'tables':v.tables,'rows':v.rows,'parser_checks':len(samples),'deployment_matches_except_standard_config':all(c['matches'] for n,c in checks.items() if n!='src/config.py'),'calc_example':calc},ensure_ascii=False,indent=2))
