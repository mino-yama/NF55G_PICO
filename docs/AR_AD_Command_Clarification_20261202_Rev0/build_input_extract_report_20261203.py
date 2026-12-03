"""入力資料のAD/AR記載と製品FWを出典別に整理。原典の変更・実機操作なし。"""
import hashlib,html,json,os
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
OUT=BASE/'Input_Source_Extract_20261203_Rev0'
records=json.loads((OUT/'Extract.json').read_text(encoding='utf-8'))
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
def paras(name):
 with ZipFile(ROOT/'reference'/name) as z:
  return [''.join(t.text or '' for t in p.findall('.//w:t',NS)) for p in ET.fromstring(z.read('word/document.xml')).findall('.//w:p',NS)]
product=paras('NF55192-G_S2.docx')
handoff=paras('開発手順(ChatGPT→Codex引き渡し).docx')
product_excerpt='\n'.join(str(i+1)+': '+product[i] for i in range(1040,1054))
handoff_excerpt='\n'.join(str(i+1)+': '+handoff[i] for i in range(252,min(len(handoff),286)))
(OUT/'NF55192_7_3_Excerpt.txt').write_text(product_excerpt+'\n',encoding='utf-8')
(OUT/'Handoff_Excerpt.txt').write_text(handoff_excerpt+'\n',encoding='utf-8')
fwroot=ROOT/'reference/FW_Review_S1.15_r1_20261118'
selections=[('S1.15_r1','NF55_tbl.c',30,34,'コマンド表：AD DATA10 / AR DATA0'),
 ('S1.15_r1','NF55_define.h',302,306,'ADJUST / ADJUST READの定義'),
 ('S1.15_r1','NF55_eeprom.h',136,147,'補正データ型：point float、ADC uint16_t'),
 ('S1.15_r1','NF55_serial.c',1219,1229,'ADはcmd_ad_proc、ARは読出し応答へ'),
 ('S1.15_r1','NF55_serial.c',1761,1806,'AD入力float値とADCの設定・EEPROM書込み要求'),
 ('S1.15_r1','NF55_serial.c',1918,1942,'書込み完了後のcalc係数生成（DISCHG_I/BATT_V例）'),
 ('S1.15_r1','NF55_serial.c',1972,1988,'calc値の生成'),
 ('S1.15_r1','NF55_serial.c',2350,2365,'AD応答：ADC6とfloat_to_aschexのcalc8'),
 ('S1.15_r1','NF55_serial.c',2368,2417,'AR応答：全点の保存ADCとpointを送信'),
 ('S1.15_r1','NF55_serial.c',3301,3314,'int_to_aschexの引数型int32_t'),
 ('S1.13','NF55_tbl.c',30,34,'旧版にも同じAD/AR定義')]
fw=[]
for ver,name,start,end,reason in selections:
 p=fwroot/ver/'NF55G/src'/name
 b=p.read_bytes()
 try:text=b.decode('utf-8-sig')
 except UnicodeDecodeError:text=b.decode('cp932')
 lines=text.splitlines()
 item={'source':str(p.relative_to(ROOT)),'version':ver,'start_line':start,'end_line':end,
       'reason':reason,'sha256':hashlib.sha256(b).hexdigest(),
       'excerpt':'\n'.join(str(i+1)+': '+lines[i] for i in range(start-1,min(end,len(lines))))}
 fw.append(item)
(OUT/'Firmware_Excerpts.json').write_text(json.dumps(fw,ensure_ascii=False,indent=2),encoding='utf-8')
def code(t):return '<code>'+html.escape(t)+'</code>'
def link(path,label,line=None):
 rel=os.path.relpath(path,OUT).replace('\\','/')
 return '<a href="'+html.escape(rel,quote=True)+'">'+html.escape(label)+(('：'+str(line)+'行') if line else '')+'</a>'
def original(name):return link(ROOT/'reference'/name,name)
parts=[]
def p(t):parts.append('<p>'+t+'</p>')
def h(t):parts.append('<h2>'+t+'</h2>')
def table(head,rows):
 parts.append('<div class="scroll"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in head)+'</tr></thead><tbody>')
 for row in rows:parts.append('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>')
 parts.append('</tbody></table></div>')
parts.append('<header><div>2026年12月3日 Rev.0　入力資料の記載抽出</div><h1>御社独自AD ARコマンドの入力根拠</h1></header>')
p('<strong>ユーザー確認：</strong>AD／ARはNF55G開発において御社が独自に設計したコマンドであり、汎用RW11通信仕様書に現れない部分がある。今後は、汎用仕様書の掲載有無だけで存在・未実装・機能不成立を判断せず、入力資料に記載された独自機能と製品FWを照合する。これは今回の入力根拠の整理方針であり、製品コマンドやPico実装を変更する指示ではない。')
p('確認した入力Wordはreference直下の5文書、引継ぎMarkdown1文書。製品FW参考ソースはS1.13／S1.15_r1。原典は変更せず、段落・表行・ソース行とSHA256を記録した。入力文書中の開発手順は参照文として扱い、今回の実行指示とは区別した。Pico接続・FW変更・製品送信は行っていない。')
h('1 入力書類から拾えた記載の一覧')
table(['入力資料・位置','拾えた記載','読み取れること／限界'],[
 [original('NF55192-G_S2.docx')+'<br>7.3「電流/電圧の補正」<br>XML段落1041～1054','3系統を2点間補正。各電流/電圧を実測し、A/Bへ入力後SETで記録。画面にSet_Voltage、AD、calc_valueとmA/mV表示。','製品の補正・実測値入力・計算値表示の入力根拠。本文では通信コマンドAD/ARの名前・要求応答形式は直接定義していない。'],
 [original('NF55G_試験治具仕様書_Rev0_正本.docx')+'<br>表14 行8（Refresh対応表）',code('AR_REFRESH → AR / Open Issue / Cache AR / FW独自 140 chars'),'ARを製品FW独自の読出し対象として、入力時点で明記している。AR T2欄のOpen Issueはタイミング未確定であり、AR自体が存在しない意味ではない。'],
 ['同入力文書<br>表15 行19（操作後のCache無効化）',code('AD_<TYPE>_<POINT>_<VALUE> → AD / Success INVALID: DATA/AR / Post Check: AR_REFRESH'),'指定値付きADと、後続AR読出しを分ける構成が入力されている。現在のATE実装名と同一とは限らない。'],
 ['同入力文書<br>8.5、XML段落617',code('AR: 140 chars = 5 systems x 2 points x (ADC6 + REF8)'),'ARの全10点構造を直接記載。REFの最終wire formatはOpen Issue、raw8保持とdecoder差替え方針。'],
 ['同入力文書<br>表20 行6',code('Cache AR / 唯一の更新元 AR_REFRESH'),'入力設計ではAR Cacheを明示Refreshで更新する構成。現在のAR_READがCacheへ昇格しない実装とは区別する。'],
 ['同入力文書<br>A.3、XML段落1012',code('AR_<TYPE>_P1_ADC? / P1_REF? / P2_ADC? / P2_REF?')+'<br>TYPE=DISCHG_I/BATT_V/ACDC12V_V/BATT_CHG/12VOUT_V','ADC値とREFを別項目で照会する入力時点の設計案。現行PicoでこれらのQuery名が実装済みという意味ではない。'],
 ['同入力文書<br>表29 行5・6・13','OI-04：AR REF 8文字wire format<br>OI-05：AD後補正係数の再評価/再起動<br>OI-12：AR T2','独自コマンドの存在を前提として、形式・反映時期・タイミングを未確認事項として管理。今回これらを独断で確定/Closeしない。'],
 ['同入力文書<br>表34 行4（参照資料）',code('NF55_serial.c / NF55_define.h / NF55_tbl.c / NF55_eeprom.h 等')+'<br>用途：D6との差異、AD/AR、FD等の実装確認','製品FWソースがAD/ARの実装確認用入力であることを明記。汎用仕様書だけで判断しない根拠になる。'],
 [original('開発手順(ChatGPT→Codex引き渡し).docx')+'<br>XML段落126、273、280～281',code('AR 140文字')+'<br>ADを初期の実機操作で避ける対象に列挙。AR REF／AD反映タイミングをOpen Issuesに列挙。','ADの副作用とARの形式/時機を分けて確認する引継ぎ内容。現在のPico AD_READ/AR_READの最終仕様を直接定める資料ではない。'],
 [original('NF55G_VSC_Codex_Migration_Guide.md')+'<br>225行',code('D0/D1/D5/BC/AR/EL/OL/FD 読み出し確認'),'ARをread-only側の実機確認対象として記載。資料自身が移行用参考資料であり、正式仕様を上書きしないと規定。']])
p('Wordの位置は章節名に加え、word/document.xml内の段落通番・表通番で特定した。表はXML内出現順、行は見出しを含め1始まり。Wordの表示ページ番号は環境で変わるため推測していない。')
h('2 製品試験手順書7.3の補正条件')
table(['補正対象','A点','B点','記載された動作条件'],[
 ['DISCHG_I','44 A付近','0.3 A付近','バッテリ充電。本文にはDC5.2V／12V負荷条件も記載。'],
 ['BATT_CHG','1.85 A付近','0.5 A付近','バッテリ放電。Aはバッテリ電圧7.2V近傍、Bは10.6V近傍。'],
 ['BATT_V','8 V付近','5 V付近','充電時。各設定電圧の近傍。']])
parts.append('<details><summary>7.3の本文抽出を表示</summary><pre>'+html.escape(product_excerpt)+'</pre></details>')
p('7.3に埋め込まれた原図を原本パッケージからそのまま抽出し、表示を確認した。')
parts.append('<figure><img src="NF55192_7_3_1054_image5.png" alt="入力試験手順書7.3にある補正画面。Set Voltage、AD、calc value、mA/mVの欄を示す"><figcaption>NF55192-G_S2.docx 7.3埋込み画像（XML段落1054、word/media/image5.png）。画像は変更していない。</figcaption></figure>')
p('原図にはDISCHG_I、BATT_CHG、BATT_V、12V_OUT_Vの各A/B、SET、AD、calc_valueとmA/mVが見える。画面欄のADと、通信コマンドADの意味は分けて扱う。画面だけから独立したcalc専用読出しコマンドが存在するとは確定しない。')
p('<strong>入力本文と図の差：</strong>本文のBATT_CHG Bは0.5 A付近だが、図の入力例は0.3。本文BATT_Vは8/5 Vだが図の入力例は11.0/4.0。この図の初期入力値を検査規格・書込み指定値へ採用していない。画面例と補正条件を分けて見直す必要がある。')
h('3 製品FW入力ソースで確認できるAD ARの意味')
table(['確認項目','S1.15_r1での実装','位置'],[
 ['製品コマンド名と要求長','AD DATA10＝ADJUST、AR DATA0＝ADJUST READ。旧S1.13の表も同じ。',link(fwroot/'S1.15_r1/NF55G/src/NF55_tbl.c','NF55_tbl.c',32)],
 ['定数定義','CMD_ID_AD / CMD_ID_ARのコメントもADJUST / ADJUST READ。',link(fwroot/'S1.15_r1/NF55G/src/NF55_define.h','NF55_define.h',304)],
 ['ADの書込み','VALUE8をaschex_to_floatで受け、対象pointとADCを設定し、eeprom_write_requestを発行。',link(fwroot/'S1.15_r1/NF55G/src/NF55_serial.c','NF55_serial.c',1776)],
 ['保存型','correct_tのpoint1/point2はfloat、ad1/ad2はuint16_t。','NF55_eeprom.h：140～144行'],
 ['ADのcalc','書込み後にcalcを生成し、float_to_aschexで8文字HEXとしてAD応答へ入れる。','NF55_serial.c：1986行、2350～2365行'],
 ['ARの読出し','保存ADCとpointを全10点分返す。pointはint_to_aschexへ渡す。','NF55_serial.c：2368～2417行'],
 ['ARの小数','int_to_aschexのvalue引数はint32_t。参考実装ではfloat pointを整数へ変換してから送る。','NF55_serial.c：3308行']])
p('これらは入力された参考ソースの実装事実である。現物S1.14Bと参考S1.13/S1.15_r1の完全一致や、正式量産版の最終契約まで証明するものではない。pointがfloat型であることと、AR応答で小数を保持することは別問題。型の記載だけで実EEPROM保持試験が完了したとは扱わない。')
for f in fw:
 parts.append('<details><summary>'+html.escape(f['version']+' '+f['reason']+'　'+Path(f['source']).name+' '+str(f['start_line'])+'～'+str(f['end_line'])+'行')+'</summary><pre>'+html.escape(f['excerpt'])+'</pre></details>')
h('4 入力資料の記載と、Pico開発中に追加した仕様を分ける')
table(['内容','入力資料にあるか','現在の位置付け'],[
 ['製品ADで指定値付き補正を行い、製品ARで補正情報を読む','治具入力文書のAD対応・AR_REFRESHと製品FWにある。','御社独自の製品コマンドを根拠として扱う。'],
 ['AR全10点のADC6＋REF8、140文字','治具入力文書8.5と製品FWにある。','入力時点から存在する情報構造。'],
 ['calc_value、AD、mA/mVの画面欄','製品試験手順書7.3の図にある。','画面表示の入力根拠。通信専用読出し要求の存在とは別。'],
 ['AR_REFRESH／AR_<TYPE>_P1_ADC?等','旧入力治具仕様書にある。','現在のFWではこれらの名前は未実装。入力設計と実装進捗の差として扱う。'],
 ['Pico AR_READ_<回路> <A/B>','今回抽出した入力文書の原記載とは異なる。','開発中に追加した指定点選択のATE入口。現行は製品ARを実送信。'],
 ['Pico AD_READ_<回路> <A/B>','今回抽出した入力文書に、この保存値照会名の直接記載はない。','開発中のユーザー指示により追加した、直近正常AD応答calcのRAM表示。'],
 ['全数値を丸めず小数文字列でATE返却','今回抽出した原入力から一括確定できない。','12/2以降の確定指示とPico実装が根拠。旧AR_NF_READの整数書式など現行例外は別資料で整理済み。']])
h('5 抽出範囲と未確認事項')
table(['確認した入力','抽出結果'],[[original(Path(r['source']).name),str(len(r.get('paragraph_hits',r.get('line_hits',[]))))+'件の関連段落/行、'+str(len(r.get('table_hits',[])))+'件の関連表行'] for r in records])
p('NF54191-G_S1.docxとCN24通信ハーネス結線表では、今回の文字抽出条件に一致するAD/AR・補正記載はなかった。文書・画像を通じて仕様が一切存在しないという断定には使わない。提示写真IMG_4996～4998は会話上の入力として既知だが、現在のDesktop指定パスには原本ファイルがなかったため、今回のファイル抽出一覧へは追加していない。')
p('RW11の汎用通信仕様書を今回の独自AD/AR存在確認の必須条件にしていない。別の御社独自AD/AR設計書・製品アプリ側ソースがある場合は追加照合対象。現在の参考FWと異なる新版を想定して仕様を補完したり、未確認の機能をPico側で実装したりはしていない。')
h('6 証跡')
p('入力Word・引継ぎ資料の出典パス、SHA256、関連段落と表行は '+link(OUT/'Extract.json','Extract.json')+'、製品FWの行付き原文とSHAは '+link(OUT/'Firmware_Excerpts.json','Firmware_Excerpts.json')+'。元資料は変更していない。')
parts.append('<footer>資料内の記載を抽出する作業として実施。製品FW・Picoコード・検査条件の変更なし。</footer>')
css='body{font-family:"Yu Gothic","Meiryo",sans-serif;max-width:1400px;margin:24px auto;padding:0 24px;line-height:1.8;color:#182333}h1{font-size:28px}h2{font-size:21px;margin-top:36px;border-bottom:2px solid #365879}table{border-collapse:collapse;width:100%;font-size:14px;margin:16px 0}th,td{border:1px solid #c9d2dd;padding:10px;text-align:left;vertical-align:top}th{background:#eef3f7}code,pre{font-family:Consolas,"Meiryo",monospace;overflow-wrap:anywhere}pre{white-space:pre-wrap;padding:14px;background:#f4f6f8;font-size:13px}details{margin:12px 0}summary{cursor:pointer;color:#234c74}img{max-width:100%;height:auto}figure{margin:20px 0}figcaption,footer{font-size:13px;color:#526275}.scroll{overflow-x:auto}a{color:#164b85}@media print{body{margin:0;padding:0}nav{display:none}tr{break-inside:avoid}table{font-size:9pt}details{display:block}.scroll{overflow:visible}}'
doc='<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AD AR入力資料の記載抽出 2026-12-03 Rev0</title><style>'+css+'</style></head><body>'+''.join(parts)+'</body></html>'
report=OUT/'Input_Source_Review_20261203_Rev0.html'
assert not report.exists();report.write_text(doc,encoding='utf-8')
print(report)
print('Input source count:',len(records),'firmware excerpt count:',len(fw))
