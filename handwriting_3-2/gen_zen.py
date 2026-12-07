#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_zen.py — 《必記必背・全量》数据生成器 v2（干净排版版）
从《期末考试全考点深度解读.md》抽取考点 → data/KAOSHI_ZEN.json
v2 变更：① cn/notes 写详细（词义表 GLOSS、句型详解 ENRICH、助词规则 LABEL_RULE）
        ② 全局清洗：去掉 §章节引用、★星级、1-1 课次编码（改用课名《…》）
        ③ meta: style=clean（无手写抖动、文泉驿微米黑）、suffix=_考点详解
"""
import io, json, re, os

BASE = os.path.dirname(os.path.abspath(__file__))
MD = '/home/user/期末考试全考点深度解读.md'

from fontTools.ttLib import TTFont
_f = TTFont(os.path.join(BASE, 'fonts', 'wqy-microhei.ttf'))   # 干净版渲染字体
CM = set()
for _t in _f['cmap'].tables:
    CM |= set(_t.cmap.keys())
def jp_ok(s):
    s = wfix(s)
    return all((ord(c) in CM or c.isspace()) for c in s)

def wfix(t):
    """渲染字体缺字替换：〜→～、⚠→【注意】"""
    if not t:
        return t
    return (t.replace('〜', '～')
             .replace('⚠️', '【注意】').replace('⚠', '【注意】'))

def jp_clean(t):
    """jp 行清洗：缺字替换＋去 §/课次码/星级"""
    t = wfix(t)
    t = re.sub(r'§\d+(?:\.\d+)*(?:-[A-Za-z0-9]+)?', '', t)
    t = re.sub(r'[1-3]-[1-3]', '', t)
    t = re.sub(r'[★◎△]', '', t)
    return t

FORBIDDEN = ['手抄','日中对译','考点核对','场景（电车）','不文明现象',
             '練1','練2','練3','練4','練5','答案','□','▍','批注覆盖自查']

LESSON_TITLES = {'1-1':'賢明な選択','1-2':'高校の恩師への手紙','1-3':'日本からのメール',
                 '2-1':'衣服と色','2-2':'部屋と色','2-3':'信号と色',
                 '3-1':'習慣とマナー','3-2':'透明な殻'}

# ───────────────────────── 详细描述层 ─────────────────────────
# 1) 118词中文词义
GLOSS = {
'しつけ':'教养、规矩（孩子的行为举止）','ズルズル':'（喝汤声）呼噜呼噜；拖着步子走',
'チャレンジ':'挑战（自サ变动词）','ネオンサイン':'霓虹灯招牌','一段と':'更加、…得多（程度递进）',
'一軒':'一户、一家（量词）','万国共通':'国际通用、举世通用','与謝野晶子':'与谢野晶子（明治歌人）',
'両親':'父母、双亲','乗客':'乘客','修学旅行':'修学旅行（学校集体出游）','先輩':'前辈、学长学姐',
'出身地':'出生地、老家','分野':'领域、方面、学科方向','刑事':'刑警、刑事警察','勉学':'学习、求学',
'卒業':'毕业','卒業式':'毕业典礼','参加':'参加、参与','反応':'反应、反响',
'取り入れる':'吸收、引进、采用（他动一段）','取り分ける':'分菜、分给（他人）',
'同級生':'同班同学','嘆息':'叹息、叹气','四国':'四国（日本地名，中国四地方之一）',
'在日':'在日、旅日（外国人在日本）','基礎':'基础','場所':'场所、地点','夜空':'夜空',
'大学院':'研究生院（硕士·博士）','太陽':'太阳','妙な':'奇怪的、莫名的（微妙的）',
'学生食堂':'学生食堂','学部生':'本科生（学部在读）','実地調査':'实地调查、现场考察',
'家具':'家具','寝室':'卧室、寝室','将来':'将来、未来','居間':'起居室（家人起居的房间）',
'工夫を凝らす':'煞费苦心、精心设计（惯用句）','座席':'座位、席位','建築設計家':'建筑设计师',
'弁当':'盒饭、便当','引っ込む':'内向、退缩；凹进去（自五）','強める':'加强、增强（他动一段）',
'念願の':'盼望已久的、夙愿的','悩む':'烦恼、苦恼（自五）','感謝':'感谢、感激',
'懐かしい':'怀念、思念（事物令人留恋）','指導':'指导、指导者','振り返る':'回顾、回首（自五）',
'振る舞い':'举止、行为；招待（名词）','授業':'课、上课（教学活动）','接触':'接触、打交道',
'携帯':'手机（携帯電話的略语）；携带','故郷':'故乡、老家','日本人':'日本人（じん）——注意连浊读音',
'明るい':'明亮；开朗（性格）','昼前':'中午前、上午十一点左右','時々':'时常、有时（ときどき）',
'更衣室':'更衣室、换衣间','書道部':'书法社团','果敢':'果敢、勇敢（かかん）','標識':'标识、标志牌',
'横行':'横行、肆虐（悪が横行する）','欧米':'欧美（欧洲与美国）','歌詞':'歌词',
'正座':'正跪坐（日本式端坐姿势）','殴る':'打、殴打（他五）','段階':'阶段、步骤（だんかい）',
'注意事項':'注意事项','満ちる':'充满、涨满（自一段；Aに満ちる）','演習':'研讨课、演习（大学课程名）',
'焦げる':'烤焦、糊（自一段）','爽やかな':'清爽、爽朗（天气/感觉）','用途':'用途、用处',
'留学':'留学','発進':'出发、起飞、启动','盛ん':'旺盛、兴盛（盛大に）','目指す':'以…为目标（他五）',
'目標':'目标、指标','真剣':'认真、投入（しんけん）','知り合い':'熟人、认识的人',
'研究者':'研究者、研究人员','積み重ね':'积累、日积月累（名词/动词连用）','突き出す':'突出、顶出；掏出',
'組む':'组成、编组；盘腿（ぐるぐる組む）','経営学':'经营学、工商管理学','経歴':'经历、履历（けいれき）',
'経験':'经验、经历过','絶つ':'断绝、切断（他五）','縮む':'缩小、缩短（自五）','肌色':'肤色、肉色',
'自転車':'自行车','苛立つ':'烦躁、焦躁（いらだつ）','若い層':'年轻人群（年龄段）',
'茶の間':'家庭起居室（日式）','落ち着く':'沉着、稳定；安顿（自五）','蔵書':'藏书（收藏的书）',
'見分ける':'分辨、辨别、区分（自他一段）','親切':'亲切、热心助人','講座':'讲座；教职、讲座职位',
'資金':'资金、经费','賢明':'明智、聪明（けんめい——标题词）','贈る':'赠送、馈赠（のぞく·他五）',
'趣味':'爱好、兴趣','透明な殻':'透明的外壳（3-2标题）','連続':'连续、接连不断（れんぞく）',
'道路':'道路','道順':'路线、顺序（走访顺序）','適する':'适合、适应（する）','選択科目':'选修课',
'錯覚':'错觉（さっかく）','閲覧室':'阅览室','防ぐ':'防止、预防（ふせぐ·他五）',
'障壁':'障碍、隔阂（障壁を乗り越える）','青年期':'青年期、青春期','食器':'餐具、食器',
}
# 2) 句型详解（key=norm(pattern) → (cn覆盖或None, note详解)）
ENRICH = {
'～なければならない': (None, '必须…（外在义务·规定）；与「べき」互斥对比：べき=价值上应当，なければならない=规定强制；否定接续「なければ」勿写成「ない」'),
'～なくてはなりません': (None, '与「なければならない」完全同义互换，Q3常把两者设为互选项；「なくては」＝「なければ」'),
'～たり～たりする': (None, '列举代表性动作；て形/た形+たり，句尾必须接する；与口语「～とか～とか」列举区分'),
'～ことになる': (None, '客观走向、外因决定（大学院に進学することになる）；≠「ことにする」（自己拍板决定）——Q3经典互斥'),
'～てしまう（使役+）': (None, '使役+てしまう＝把某动作彻底做完（変えさせてしまう）；此处不表遗憾，表「完全实现」'),
'～たら（反事实）': (None, '对过去的反事实假设（違っていたら、今日の私はない）；三条件句中只有たら可表反事实'),
'～のです': (None, '解释强调语气；书面「のです」＝口语「んだ」；Q5常译「是因为…的/呢」'),
'～てください': (None, '请求；书信中柔化为「～してくださいませんか」；メール用「～てください」较直截'),
'～と言っています': (None, '转述、引用（と言っています）；与「と言った」（直接引语过去）区分；Q5引用句加引号直译'),
'～かわりに': (None, '代替、反而（Vた/辞书形+かわりに）；与「にかえて」区分：后者=更换对象本身'),
'～てくださる': (None, '尊他：别人为我方做（贈ってくださった）；方向与自谦「ていただく」相反——Q5敬语采分点'),
'～そうです（传闻）': (None, '传闻：简体+そうです（据听说）；样态そうです接形容词干/动词ます形——两种接续互斥常考'),
'～ようです': (None, '比况·推测「好像…」；比「みたい」书面；与「そうです（传闻）」「らしい（推量）」三分＝Q3高频'),
'～ようになりました': (None, '变得…了（自然变化结果）；与「ようにします」（有意识做到）互为易混——见易混组'),
'～というN': (None, '内容说明「叫做…的N」；「という」后必接名词；与「というと」「ということだ」形态区分'),
'～てから': (None, '先后顺序：Vた+てから；与「Vた後で」区别——てから强调前项完成后才做后项'),
'～ようと思っています': (None, '第一人称「打算…」（意志+と）；比「～つもりだ」更委婉、尚在考虑'),
'～の傍ら': (None, '书面「在…的同时」（勉強の傍ら）；N+の傍ら；与「ながら」同义但更书面（N2级）'),
'～ており': (None, 'ている的书面中顿（取っており）；说明文高频；Q5语体判断：译文宜用书面中文'),
'～ほか': (None, '「除了…还有」（資料を調べるほか）；＝「以外に」；后项常与「も」呼应'),
'～たらと思っています': (None, '愿望「要是…就好了」（留学できたら）；＝「～といいな」的礼貌表达'),
'～という（自称）': (None, '自我介绍「名字叫…」（清水和夫といいます）；非敬语，邮件口语自报家门'),
'～た（经历）': (None, '「曾经…过」（た形+ことがある）；与「～たことがある」同义，经验体'),
'～（の）は～ためでしたです': (None, '之所以…是因为…（结果在前、原因在后）；Q4给句型骨架的半命题翻译'),
'～っぽい': (None, '「带有…倾向」接尾词（赤っぽい）；接名词/形容词干；与「～がち」「～らしい」区分'),
'～ように見えるく見える': (None, '看起来…（客观）；N+のように/形容词く/动词て+見える；与「～て見える」视角差异'),
'～から来ている': (None, '来源于…（色はどこから来ている）；「Nから来る」＝起源；Q4句型骨架'),
'～やすいにくい': (None, '容易/难以…（动词ます形去ます+やすい/にくい）；客观属性，非能力'),
'～てくれる': (None, '别人为我（方）做…（尊他方向）；与てもらう同义、てあげる相反——方向三分'),
'～と（恒常）': (None, '恒常条件「一…就…」（春になると…）；与たら（假定）/ば（假定）互斥：と不接意志·否定'),
'～てきますていきます': (None, '由远及近/由近及远的动态与时间趋势（やっていく）；说明文收束句常用'),
'～たいものです': (None, '「真想…啊」感慨；接辞书形；书面感叹，非计划'),
'～によって': (None, '①根据②由…（被动施事）③靠…手段；「～によって違う」＝因…而异'),
'～ようになるようにする': (None, 'ようになる=自然变得会；ようにする=有意识做到——「变化机制」互斥，Q3高频'),
'～にふさわしく': (None, '与…相称、匹配（NにふさわしいN）；书面评价表达'),
'～でしょう': (None, '推量「大概…吧」；礼貌形；与「だろう」语体差、与「はずです」确信度差'),
'～て見えるく見える': (None, '通过某种动作显得…（く見せる的自动对应）；人为操作视角'),
'～ということができる': (None, '「能够做到…」的书面强调形；＝ことができる＋という；Q4可用骨架'),
'～のが適しています': (None, '「最合适的是…」；Nが+适する+て形；选择类说明文句尾'),
'～てはならない': (None, '绝不能…（禁止·强烈义务）；比「てはいけない」书面；接辞书形'),
'～が使われている': (None, '被使用着（被动+ている）；说明文高频；施事用「によって」引出'),
'～といわれています': (None, '一般认为、据说（といわれています）；引用常识的标准句；书面'),
'～場合': (None, '「…的场合」；N+の場合/简体+場合；比「とき」更正式的书面条件'),
'～ばかりでなく': (None, '不仅…也（＝だけでなく）；后项常呼应「も」「まで」加强递进'),
'～とすれば': (None, '「如果要…的话」；N/简体+とすれば；假定前提，后项多推论'),
'～でなければなりません': (None, '必须…（书面强义务）；＝なければならない；「でなければ」是「ければ」的文语形'),
'～し（并列）': (None, '列举原因·并列（万国共通ですし…）；接简体；多个し并列，末项可不加'),
'～でも（甚至）': (None, '连…都（子供でも覚えやすい）；强调极端事例；与「さえ」语感接近'),
'～と（假定）': (None, '假定条件「如果…」；与たら/ば互斥：と不接意志形·否定·请求'),
'～たり': (None, '…啦…啦（列举）；与「～たり～たりする」连用；只列代表性项'),
'～ものだといえます': (None, '可以说是…（谨慎结论）；ものだ+といえます；说明文收束的书面表达'),
'～という点': (None, '「…这一点」；N+という点；论述文中话题限定'),
'～ようだ（比况）': (None, '好像…（比况·推断）；N+のようだ/动词辞书形+ようだ；与「みたい」语体差'),
'～たことがある': (None, '曾经…过（经验）；た形+ことがある；与「～たことある」口语省略区分'),
'～らしい': (None, '①听说（传闻）②好像（样态）③有…风度（大人らしい）——一词三分＝Q3常考'),
'～たまま': (None, '保持…状态不做恢复（開けたまま）；N+のまま/Vたまま；多含负面评价'),
'～ようにして': (None, '设法做到…（ようにしてください）；努力目标；与「ようになる」自然变化互斥'),
'～ために（原因）': (None, '因为…（书面原因）；接完整简体句；与「ので」中性、「から」主观构成语体梯度'),
'～によって違う': (None, '因…而异（时间·场合·条件により違う）；说明文万能句尾'),
'～たいと思っている': (None, '想要…（委婉第一人称）；比「たいです」礼貌，书信常用'),
'～のだのです': (None, '解释·强调（のだ/のです）；口语だ/んだ；Q5按语体选「是因为/呢」'),
'～ものだ（回忆）': (None, '过去常…、真…啊（感慨回忆）；Vたものだ；与经验「ことがある」区分'),
'～たり～ても（假定）': (None, '即使…也…（让步）；たり+ても；与「しても」同义的列举让步'),
'～のだという（传闻）': (None, '据说…（引用传闻+解释）；のだ+という；双重转述语气'),
'～風があった': (None, '有一种…的感觉（～という風があった）；Nの風/よう；描述印象的书面语'),
'～といっても': (None, '虽说…但也（转折让步）；后项常与前项预期相反'),
'～のも事実': (None, '「…也是事实」；N+のも+事実；让步承认后引出主论点'),
'～と錯覚している': (None, '误以为…（と錯覚する）；Q5译「错把…当成了…」'),
'～て（原因）': (None, 'て形表直接原因（困って…）；多接情感·状态动词；与「ので」中性原因区分'),
'～ている（结果）': (None, '结果状态留存（塗ってある/っている）；与自动词てある的存续区分——见易混组'),
}
# 3) 助词·副词规则
LABEL_RULE = {
'に':'提示对象·归着点·时间点；「可能性に満ちる」「分岐点に立つ」等自动词固定用に；与で（动作场所）互斥常考',
'を':'他动词宾语；「を振り返る」「を忍ぶ」等固定搭配；干扰项常误设が',
'で':'动作场所·手段·范围·原因；「資金の関係で不可能」＝原因用で；与に（存在场所）互斥',
'へ':'方向·目的地（目標に向かって）；＝に但动态指向更强、略书面',
'の':'连体修饰（選択することのできる道——形式名词间的の常被挖空）',
'でも':'「连…也」（自分でも気づく）；强调极端事例；比も多一层让步语气',
'など':'列举「等等」（分野など）；＝とか（口语）；后项常接を/が',
'が':'主语提示；「進むべき道はたくさんあります」——は（旧信息）与が（新信息）互斥',
'より':'比较基准「比」（より高い目標）；＝に比べて（书面）；「より」亦可句尾敬语',
'と':'并列·引用·恒常条件；「と錯覚している」；与たら（一次性假定）互斥',
'も':'「也/甚至」（それをも可能にする）；数量+も＝数量惊人（200万冊も）',
'から':'起点·原因；「から来る」＝来源于；口语主观原因与から互斥（见易混组）',
'ほど':'程度「…得」；越…越＝…ほど…ほど',
'だけ':'限定「只」；与しか（必须呼应否定）互斥常考',
'しか':'「只」必须接否定（しか～ない）；与だけ互斥',
'が（前）':'旧信息主语提示；与新信息が的取舍',
'は':'主题提示；「AはBです」框架；与が的前后呼应',
'常に':'「つねに」训读（非じょう）——Q1读音陷阱；副词修饰动词',
'まさに':'「正是·即将」；强调当下时点；与推量副词（たぶん）区分',
'改めて':'「重新·再一次」训读（あらためて）——非かえて；Q1读音陷阱',
'たとえば':'「比如」举例；后项多接「に·は」',
'あるいは':'「或者」（书面）；＝または；列举选择项',
'たくさん':'「很多」；修饰动作量；与「大勢」（人多）搭配区分',
'真剣に':'「认真地」；真剣（しんけん）音读Q1可考',
'果敢に':'「勇敢地」（かかんに）；课文原文副词',
'すでに':'「已经」；＝もう；书面语感',
}

# ───────────────────────── 工具 ─────────────────────────
lines = io.open(MD, encoding='utf-8').read().splitlines()
def sec(a, b): return lines[a-1:b]
def trows(ls): return [l for l in ls if l.startswith('|') and '---' not in l[:6]]
def cells(l): return [c.strip() for c in l.strip().strip('|').split('|')]
def smd(s): return s.replace('**','').strip()
def is_kana(s):
    return bool(s) and all(('぀' <= c <= 'ヿ') or ('ｦ' <= c <= 'ﾟ') or c.isascii() or c in '～〜·・' for c in s)
def norm(t): return re.sub(r'[\s～~、（）()「」＝=/／!！?？…·・→]', '', t)

def clean_text(t):
    """去 §章节引用、★星级、1-1 课次编码；保留课名与题型编号 Qn"""
    if not t:
        return t
    t = wfix(t)
    t = re.sub(r'§\d+(?:\.\d+)*(?:-[A-Za-z0-9]+)?', '', t)
    t = t.replace('★★★','高频').replace('★★','中频').replace('★','高频')
    t = t.replace('◎','次高频').replace('△','可考')
    t = re.sub(r'[1-3]-[1-3]\s*[｜·]?\s*', '', t)
    t = re.sub(r'（＝\s*）|（\s*）', '', t)
    t = re.sub(r'^见[^（]*（([^）]*)）', r'\1', t)
    t = re.sub(r'(见|出自|参考)\s*$', '', t)
    t = t.replace('＝原题','教材原题').replace('选项设计见','选项设计')
    t = re.sub(r'[｜·]\s*[｜·]', '｜', t)
    t = re.sub(r'\s+', ' ', t).strip('｜· 　')
    return t

PAT_TEXT = ['']
def pat_dup(pat):
    k = norm(pat)
    if len(k) < 4:
        return False
    if k in PAT_TEXT[0]:
        return True
    PAT_TEXT[0] += k
    return False

JP_BREAK = set('（）()＝=→/／「」『』…—!?？、。：:；;★◎△％%')
def jp_fallback(text, minlen=2):
    best = cur = ''
    for ch in text:
        if ch.isspace() or ch in JP_BREAK or ord(ch) not in CM:
            if len(cur) > len(best):
                best = cur
            cur = ''
        else:
            cur += ch
    if len(cur) > len(best):
        best = cur
    return best if len(best) >= minlen else None


#薄弱项补强（生成后审计：短cn+模板note）
ENRICH.update({
'～てくださった': ('尊他：别人为我方做…（贈ってくださった）', '「てくださる」的过去形；与自谦「ていただいた」方向相反；Q5书信敬语采分点'),
'～なければなりません': ('必须…（外在义务）', '与「なければならない」同义；「でなければなりません」为文语形；Q3常与べき互斥'),
'～ような／～させる': ('使役：让（别人）产生某种感觉', '「～ような感じさせる」＝使役导致感觉；与可能形/被动的形态区分'),
'～といって（转折）': ('话虽如此、虽说…（转折）', '「～といっても」后项常与预期相反；与「～というと」（顺承）区分'),
'5核心文型': ('にせよ／において／べき／ということだ／における', '1-1五项核心句型＝中译日15句的组成部分——必须全部会写'),
'并列否定 もなければ〜もない': ('既没有…也没有…（并列否定）', '「もなければ～もない」双否定并列；名词+も列举；Q5双重否定两层都要译出'),
'自动词+ている': ('自动词+ている表持续·状态（満ちています・立っている）', '自动词不加を；「に満ちる」「に立つ」固定搭配——Q3助词+活用复合考点'),
'解释强调 のです': ('解释强调（のだ/んです）', '口语だ/んだ＝书面のです；Q5按语体选「是因为/呢」；与「ので」原因区分'),
'比喻体系：道/分岐点/軌跡/太陽': ('全文隐喻链：道·分岐点·軌跡·太陽', '四个比喻词贯穿1-1全文；Q5修辞翻译保持意象一致'),
'存在句 に～がある': ('抽象存在「～にある」（可能性の中にあります）', '抽象场所存在句；与「がいる/ある」的具体存在区分'),
'数量强调 も': ('数量+も＝数量惊人（200万冊も）', '「Nも」强调数量之多，Q5译「足足有…」；与「だけ」限定互斥'),
'ている表结果状态': ('ている表结果状态留存', '「既定のことで、動かすことができません」——动作结果延续至今；与てある的他动存续区分'),
'可能形否定 ことができない': ('可能形否定「ことができない」', '「動かすことができません」＝不能…；官方例句同款句型'),
'ながら/つつ': ('ながら（口语）／つつ（书面）＝同时进行', '「勉強の傍ら」同义；つつ为文语中顿，接同一动词连用形'),
'意向形+とする': ('意向形+とする＝打算尝试做…', '结尾号召句；与「～ようとする」（正要做）区分时态'),
'传闻そうだ': ('传闻「そうだ」＝据说（句尾）', '简体+そうだ；样态そうだ接形容词干——接续互斥，Q3三分辨析'),
'比较': ('比较：～は～より多い（比预期多）', '「蔵書は200万冊もある」＝比较+数量も叠加强调；译「足足有」'),
'たり列举': ('たり列举（不完全列举）', '两项以上+する收尾；与「～とか」口语列举、名词并列「と」区分'),
'に比べて': ('与…相比（比较基准）', '「に比べて」＝比较；与「に対して」（对象）、「とともに」（并行）三分常考'),
'さすが': ('不愧是（评价·感叹）', '「さすが」＝名不虚传；评价性感叹；Nにさすが'),
'出身は～で': ('中顿列举（出身地は四国で、家族は…）', '「で」中顿并列；书信自我介绍套句；与「と」并列区分'),
'～ですが': ('逆接·话题转换「…不过/可是」', '先提背景再转折；邮件推进话题的常用形态'),
'Vに行く': ('移动目的「去做…（而）去」', '「歌いに行きます」＝V連用形+に行く；移动动词专用，与「ために」目的区分'),
'～ではありません/負担ではありません': ('否定「不是…」（丁寧形）', '「ではありません」＝じゃない的礼貌形；体裁判断考点'),
'に発表が回ってくる': ('轮到（自己）做发表', '「発表が回ってくる」惯用搭配；Q5固定译「轮到」'),
'～さ后缀名词化': ('「～さ」性质程度名词化（暑さ・寒さ・明るさ）', '形容词干+さ＝名词；与「み」（重み・味み等固有）辨析'),
'のに（评价基准）': ('「のに」表逆接评价（明明…却…）', '评价性逆接；官方模拟卷同款句型；后项与预期相反'),
'动词被动态': ('动词被动「～れる・られる」', '事物被动高频（区切られている/考えられる）＝2-3说明文文体核心；施事用「によって」'),
'と恒常条件': ('と＝恒常条件「一…就…」', '「春になると」规律性变化；与たら/ば互斥：と不接意志·否定'),
'ので客观原因': ('ので＝客观原因「因为…」', '客观中性；与から（主观）、「ためだ」（书面强调）构成语体梯度'),
'接续词系统': ('接续词链：追加→逆接→例示', 'そこで/しかし/例えば/あるいは——Q3接续词直接素材，按逻辑链记忆'),
'のに（逆接）': ('明明…却…（一般逆接）', '「同じ場所にあるのに」；与「のに（评价）」同形；后项与预期相反'),
})

ENRICH_N = {norm(k): v for k, v in ENRICH.items()}
def lookup_enrich(pat):
    k = norm(pat)
    if k in ENRICH_N:
        return ENRICH_N[k]
    for ek, v in ENRICH_N.items():
        if len(ek) >= 4 and ek in k:
            return v
    return None

# ───────────────────────── 现有86条（押题层） ─────────────────────────
old = json.load(io.open(os.path.join(BASE, 'data', 'KAOSHI.json'), encoding='utf-8'))
REMAP = {
    '一、题型与模板':        '一、题型与模板',
    '二、汉字读音 TOP25':    '二、汉字读音 TOP25（押题层）',
    '三、形近字·同音字':      '四、形近字·同音字',
    '四、易混辨析 20 组':     '五、跨课易混辨析 20 组',
    '五、中译日 15 句':       '八、中译日 15 句',
    '六、活用速查':          '九、活用速查（13动词＋使役受身）',
    '七、翻译踩点':          '十、Q5 逐篇细节陷阱',
    '八、惯用与文体':        '十二、惯用与文体',
}
buckets = {}
for s in old['segments']:
    ns = REMAP[s['section']]
    buckets.setdefault(ns, []).append({
        'jp': jp_clean(s['jp']),
        'cn': clean_text(s['cn']),
        'notes': [clean_text(t) for t in s['notes']],
        'section': ns})
flat_old = ''
for s in old['segments']:
    flat_old += s['jp'] + s['cn'] + ''.join(s['notes'])
seen_keys = {norm(s['jp'][:14]) for s in old['segments']}
def dup(jp):
    k = norm(jp)[:14]
    if k and k in seen_keys:
        return True
    seen_keys.add(k)
    return False

def emit(section, jp, cn, note):
    jp = jp_clean(jp)
    cn = clean_text(cn)
    note = clean_text(note)
    if not jp_ok(jp):
        return 'JPFAIL'
    if any(w in (jp + cn + note) for w in FORBIDDEN):
        return 'FORBIDDEN'
    if not note:
        note = '注意接续与使用语境'
    if not cn:
        cn = jp
    buckets.setdefault(section, []).append(
        {'jp': jp, 'cn': cn, 'notes': [note], 'section': section})
    return None

stats = {}
def tick(tag):
    stats[tag] = stats.get(tag, 0) + 1

def tt(lesson):
    return LESSON_TITLES.get(lesson, '')

# ───────────────────────── 1. 单词全量补遗 ─────────────────────────
SEC_W = '三、Q1/Q2 单词全量补遗'
def parse_words(rng):
    lesson = ''
    for l in sec(*rng):
        m = re.match(r'####\s+(\d+-\d+)', l)
        if m:
            lesson = m.group(1); continue
        # 补充行
        if '补充' in l and not l.startswith('|'):
            for ww, rr in re.findall(r'([一-龯々]+)（([ぁ-んァ-ヶー]+)）', l):
                if ww in flat_old or dup(ww):
                    continue
                g = GLOSS.get(ww, '')
                cn = g or '课文正文补充·可考词'
                note = clean_text(f'《{tt(lesson)}》正文补充词：注意音读与训读的区分')
                if emit(SEC_W, f'{ww}＝{rr}', cn, note) is None:
                    tick('词补')
            continue
        if not l.startswith('|') or '---' in l[:6]:
            continue
        c = cells(l)
        if len(c) < 4 or c[0] in ('单词','读音') or set(c[0]) <= set('-: '):
            continue
        w, r, trap, lv = c[0], c[1], c[2], c[3]
        if is_kana(w) and not is_kana(r):
            w, r = r, w
        for ww in re.split(r'[／/]', w):
            ww = ww.strip().split('（')[0]
            rr = r.strip().split('（')[0]
            if not ww or not rr or ww in flat_old or dup(ww):
                continue
            g = GLOSS.get(ww, '')
            trap_ok = trap if (trap and trap != lv) else ''
            cn = g or trap_ok or '单词表可考汉字词'
            lvt = {'★':'高频','◎':'次高频','△':'可考'}.get(lv, '')
            src = f'《{tt(lesson)}》' if tt(lesson) else ''
            note = clean_text(f'{src}{lvt}：{trap_ok}') if trap_ok else \
                   clean_text(f'{src}{lvt or "可考"}：给汉字选读音、给读音写汉字双向可考')
            if emit(SEC_W, f'{ww}＝{rr}', cn, note) is None:
                tick('词')
parse_words((104, 310))
parse_words((354, 537))

# ───────────────────────── 2. Q3 句型全量 ─────────────────────────
SEC_P = '六、Q3 句型全量（逐课）'
def emit_pat(lesson, pat, example, point, lv, src):
    pat, example, point = smd(pat), smd(example), smd(point)
    if norm(pat) in norm(flat_old) or pat_dup(pat):
        return False
    full = f'{pat}　{example}' if example else pat
    if jp_ok(full):
        jp = full
    elif jp_ok(pat):
        jp = pat
    elif example and jp_ok(example):
        jp = example
    else:
        return False
    if dup(jp):
        return False
    ecn, enote = lookup_enrich(pat) or (None, None)
    cn = ecn or point or pat
    src_t = f'《{tt(lesson)}》' if tt(lesson) else ''
    note = enote or clean_text(
        f'{src_t}课文原句挖空，考「{pat}」的接续、含义与近义句型辨析')
    if emit(SEC_P, jp, cn, note) is None:
        tick('句型')
        return True
    return False

lesson = ''
for l in sec(550, 763):
    m = re.match(r'####\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1); continue
    if not l.startswith('|') or '---' in l[:6]:
        continue
    c = cells(l)
    if len(c) < 4 or not (c[0].startswith('～') or c[0].startswith('~')):
        continue
    emit_pat(lesson, c[0], c[1], c[2], c[3], '§3.1')

# §16 补遗
lesson = ''
keigo = False
for l in sec(3007, 3184):
    m = re.match(r'###\s+16\.\d+\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1)
    m = re.match(r'####\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1)
    # 表格
    if l.startswith('|') and '---' not in l[:6]:
        c = cells(l)
        if c and c[0].strip() == '敬语类型':
            keigo = True; continue
        if len(c) >= 4 and c[0] not in ('#','敬语类型') and not c[0].startswith('句型'):
            if keigo or '敬语' in c[0]:
                jp, cn = smd(c[1]), f'{smd(c[0])}→{smd(c[2])}；{smd(c[3])}'
                if jp_ok(jp) and not dup(jp) and emit(
                        SEC_P, jp, cn,
                        clean_text(f'《{tt(lesson)}》敬语四层（尊他·自谦·美化·郑重）——书信翻译必须译出敬意')) is None:
                    tick('敬语')
            elif c[0].isdigit():
                emit_pat(lesson, smd(c[1]), smd(c[2]), smd(c[3]), '', '§16')
        continue
    if not l.startswith('|'):
        keigo = False
    # 编号列表 / bullet
    m = re.match(r'^(?:\d+\.\s+|-\s+)(.+)$', l)
    if m and not l.startswith('#'):
        body = smd(m.group(1))
        if not body:
            continue
        mp = re.match(r'^(.*?)(?:「([^」]+)」)(.*)$', body)
        if mp and mp.group(2):
            pat, ex, tail = mp.group(1).strip(), mp.group(2), mp.group(3)
            if pat and pat_dup(pat):
                continue
            cand = f'{pat}　「{ex}」' if pat else f'「{ex}」'
            if jp_ok(cand):
                jp = cand
            elif jp_ok(f'「{ex}」'):
                jp = f'「{ex}」'
            else:
                jp = None
            if jp and not dup(jp):
                segs_ex = re.split(r'——', tail) if tail else []
                final = segs_ex[-1].strip() if segs_ex else ''
                mid = '——'.join(segs_ex[:-1]).strip(' ＝=-—–') if len(segs_ex) > 1 else ''
                ecn, enote = lookup_enrich(pat) or (None, None)
                cn = ecn or mid or final or pat
                src_t = f'《{tt(lesson)}》' if tt(lesson) else ''
                tmpl = clean_text(f'{src_t}课文语法点，注意接续与使用语境') or '课文语法点，注意接续与使用语境'
                if enote:
                    note = enote
                elif final and final != cn:
                    note = final
                else:
                    note = tmpl
                if emit(SEC_P, jp, cn, note) is None:
                    tick('句型16')
        else:
            runs = re.findall(r'[一-鿿ぁ-んァ-ヶー々〆ヶ〇〜～]+', body)
            jp = next((r for r in runs if jp_ok(r) and len(r) >= 4), None)
            if jp and not dup(jp):
                cn = body if not jp_ok(body) else f'《{tt(lesson)}》课文语法点'
                note = clean_text(f'《{tt(lesson)}》课文语法点，注意接续与使用语境') if tt(lesson) else '课文语法点，注意接续与使用语境'
                if emit(SEC_P, jp, cn, note) is None:
                    tick('句型16b')

# ───────────────────────── 3. 助词·副词·活用 ─────────────────────────
SEC_A = '七、Q3 助词·副词·活用（逐课）'
lesson = ''
for l in sec(550, 763):
    m = re.match(r'####\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1); continue
    mb = re.match(r'^\*\*【(助词|副词|活用)】\*\*[：:]?(.*)$', l)
    if not mb:
        continue
    label0, rest = mb.group(1), mb.group(2)
    for item in rest.split('｜'):
        item = smd(item).strip()
        if not item or item.startswith('——'):
            continue
        mi = re.match(r'^(.{1,6}?)（(.+)）$', item)
        inner_has_kana = mi and re.search(r'[ぁ-んァ-ヶ]', mi.group(2))
        if mi and len(mi.group(2)) >= 4 and inner_has_kana and jp_ok(mi.group(2)):
            jp = mi.group(2)
            label = mi.group(1).strip() or item[:2]
        else:
            jp = item
            label = re.split(r'[（(]', item)[0].strip()
        if not jp_ok(jp):
            jp = jp_fallback(item)
            if jp is None:
                continue
        if dup(jp):
            continue
        src_t = f'《{tt(lesson)}》' if tt(lesson) else ''
        cn = clean_text(f'{src_t}「{label}」原句挖空，考{label0}的固定搭配与取舍')
        note = clean_text(LABEL_RULE.get(label, '') or
               f'{src_t}课文原句再现，注意「{label}」与易混项的取舍')
        if emit(SEC_A, jp, cn, note) is None:
            tick('助词')

# ───────────────────────── 4. Q5 逐篇细节陷阱 ─────────────────────────
SEC_T = '十、Q5 逐篇细节陷阱'
lesson = ''
for l in sec(1363, 1473):
    m = re.match(r'####\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1); continue
    if not l.startswith('|') or '---' in l[:6]:
        continue
    c = cells(l)
    if len(c) < 3 or c[0] == '陷阱类型' or set(c[0]) <= set('-: '):
        continue
    jp, cn, typ = smd(c[1]), smd(c[2]), smd(c[0])
    if not jp_ok(jp):
        fb = jp_fallback(jp, minlen=3)
        if fb is None:
            continue
        cn = f'{cn}｜原文：{jp}'
        jp = fb
    if dup(jp):
        continue
    src_t = f'《{tt(lesson)}》' if tt(lesson) else ''
    note = clean_text(f'{src_t}{typ}——Q5译文踩点，漏译该点要扣分')
    if emit(SEC_T, jp, cn, note) is None:
        tick('陷阱')

# ───────────────────────── 5. 言葉の使い方 26词 ─────────────────────────
SEC_U = '十一、言葉の使い方 26 词用法'
lesson = ''
i = 0
s17 = sec(3185, len(lines))
while i < len(s17):
    l = s17[i]
    m = re.match(r'###\s+17\.\d+\s+第(\d)课', l)
    if m:
        lesson = f'第{m.group(1)}课'
    mh = re.match(r'^####\s+\d+\.\s+(.+)$', l)
    if mh:
        head = smd(mh.group(1))
        point = ''
        for j in range(i+1, min(i+8, len(s17))):
            t = s17[j]
            if t.startswith('####') or t.startswith('###'):
                break
            if t.startswith('|') and '---' not in t[:6] and '例句' not in t:
                cc = cells(t)
                if len(cc) >= 3 and cc[-1]:
                    point = smd(cc[-1]); break
            if t.startswith('**') and len(t) > 10:
                point = smd(t); break
            if t.startswith('- ') and len(t) > 10:
                point = smd(t[2:]); break
        mp = re.match(r'^(.+?)（(.+?)）\s*·\s*(.+?)——(.+)$', head)
        mp2 = re.match(r'^(.+?)\s*·\s*(.+?)——(.+)$', head)
        if mp:
            jp = f'{mp.group(1)}（{mp.group(2)}）'
            cn = f'{mp.group(3)}——{mp.group(4)}'
        elif mp2:
            jp, cn = mp2.group(1), f'{mp2.group(2)}——{mp2.group(3)}'
        else:
            jp, cn = head.split('·')[0].strip(), head
        if not jp_ok(jp):
            i += 1; continue
        k2 = norm(jp + cn)[:24]      # 词+要点联合键：词表已有词时仍收录用法详解
        if k2 in seen_keys:
            i += 1; continue
        seen_keys.add(k2)
        note = clean_text(f'{lesson}：{point or head}')
        if emit(SEC_U, jp, cn, note) is None:
            tick('词用法')
    i += 1

# ───────────────────────── 6. 特殊动词＋使役受身 ─────────────────────────
SEC_V = '九、活用速查（13动词＋使役受身）'
extra = [
    ('ある：あって・あれば・ある／なければ（受身・使役なし）',
     '存在动词特殊：无被动、无使役形式；「なければ」＝没有（但「なければなりません」例外常用）',
     '特殊动词不规则变化：受身·使役格一律不适用'),
    ('いる：いて・いれば／てある（結果残存）・ている（継続）',
     '与てある/ている的区分＝Q3高频；「貼ってある」＝贴着（结果留存）',
     '特殊动词：いる本身无使役形，重点在てある/ている的搭配'),
    ('できる：できれば・できる／留学できたら（假定）',
     '可能形原形＝できる；「できたら」表愿望实现（中译日15句型用例）',
     '特殊动词：可能形不规则，假定直接用できたら'),
    ('わかる：わかって・わかれば・わかれる（可能）／わかるようになる',
     '自动词可能形＝わかるれる；「分かれる（分开）」≠「わかれる（能懂）」形近陷阱',
     '特殊动词：可能形加れる，与自动词「分かれる」字形撞车＝Q2形近陷阱'),
    ('使役受身＝させられる：五段かせられる・一段させられる（書かせられる／感じさせられる）',
     '使役＋被动＝「让别人…」；押题第33、40题原题（思い出＿＿／感じ＿＿）',
     '使役受身：五段用かせられる、一段用させられる；与可能形「書ける」形态区分'),
]
for jp, cn, note in extra:
    if dup(jp):
        continue
    if emit(SEC_V, jp, cn, note) is None:
        tick('活用补')

# ───────────────────────── 组装输出 ─────────────────────────
ORDER = ['一、题型与模板','二、汉字读音 TOP25（押题层）', SEC_W,
         '四、形近字·同音字','五、跨课易混辨析 20 组', SEC_P, SEC_A,
         '八、中译日 15 句', SEC_V, SEC_T, SEC_U, '十二、惯用与文体']
segs = []
n = 0
for sname in ORDER:
    for s in buckets.get(sname, []):
        n += 1
        segs.append({'seg': str(n), 'section': sname,
                     'jp': s['jp'], 'cn': s['cn'], 'notes': s['notes']})
for sname, lst in buckets.items():
    if sname not in ORDER:
        print('!! 未归类分区:', sname, len(lst))
        for s in lst:
            n += 1
            segs.append({'seg': str(n), 'section': sname,
                         'jp': s['jp'], 'cn': s['cn'], 'notes': s['notes']})

out = {'meta': {'name': '陈冠臻', 'student_id': '20261210050',
                'title_jp': '必記必背・全量', 'title_cn': '全考点详解',
                'style': 'clean', 'suffix': '_考点详解'},
       'segments': segs}
io.open(os.path.join(BASE, 'data', 'KAOSHI_ZEN.json'), 'w', encoding='utf-8').write(
    json.dumps(out, ensure_ascii=False, indent=1))

# ───────────────────────── 校验报告 ─────────────────────────
print('分区统计：')
for sname in ORDER:
    print(f'  {sname}: {len(buckets.get(sname, []))}')
print('抽取计数:', stats)
print('总条数:', len(segs))
fails = [s['seg'] for s in segs if not jp_ok(s['jp'])]
fors = [s['seg'] for s in segs if any(w in s['jp']+s['cn']+ ''.join(s['notes']) for w in FORBIDDEN)]
empt = [s['seg'] for s in segs if not s['cn'] or not s['notes']]
# 编码残留扫描（§ / ★ / 1-1 课次码，含 jp 行）
leftover = []
for s in segs:
    blob = s['jp'] + s['cn'] + ''.join(s['notes'])
    if re.search(r'§\d|[1-3]-[1-3]|★|◎|△', blob):
        leftover.append((s['seg'], blob[:60]))
# 无词义的词
nogloss = [s['jp'].split('＝')[0] for s in segs
           if s['section'] == SEC_W and s['cn'] == '单词表可考汉字词']
print('JP缺字:', fails or '无 ✓', '| 禁词:', fors or '无 ✓', '| 空项:', empt or '无 ✓')
print('编码残留:', leftover[:8] if leftover else '无 ✓')
print('未配词义:', '、'.join(nogloss) if nogloss else '无 ✓')
