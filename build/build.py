#!/usr/bin/env python3
"""把两份复习资料（已转为 txt）转成抽认卡数据，并注入 template.html。"""
import html, json, re, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AES = open(os.path.join(HERE, 'aesthetics.txt'), encoding='utf-8').read().split('\n')
CRI = open(os.path.join(HERE, 'criticism.txt'), encoding='utf-8').read().split('\n')

CIRC_RE = re.compile(r'[①-⑩]')
MARK_RE = re.compile(r'^(（[一二三四五六七八九十]+）|\d+\.|（\d+）|[①-⑩]|[a-c]\.)\s*(.*)$')
STRIP_RE = re.compile(r'（(填空|简答、论述|名词解释、简答|名词解释|论述)）')


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'《([^》]*)》', r'<span class="bk">《\1》</span>', s)
    s = re.sub(r'“([^”]*)”', r'<span class="q">“\1”</span>', s)
    return s


def split_inline(line):
    """把一行中的 ①②③ 拆成多段。"""
    pos = [m.start() for m in CIRC_RE.finditer(line)]
    if not pos or (len(pos) == 1 and pos[0] == 0):
        return [line]
    out = []
    if pos[0] > 0 and line[:pos[0]].strip():
        out.append(line[:pos[0]].strip())
    for i, p in enumerate(pos):
        seg = line[p:pos[i + 1] if i + 1 < len(pos) else None].strip()
        if seg:
            out.append(seg)
    return out


def para(piece):
    m = MARK_RE.match(piece)
    mk, rest = (m.group(1), m.group(2)) if m else (None, piece)
    idx = rest.find('：')
    if 0 < idx <= 20:
        body = '<b>' + inline(rest[:idx + 1]) + '</b>' + inline(rest[idx + 1:])
    elif mk and len(rest) <= 24 and not rest.endswith(('。', '；', '）')):
        body = '<b>' + inline(rest) + '</b>'
    else:
        body = inline(rest)
    return '<p>' + (f'<span class="mk">{mk}</span>' if mk else '') + body + '</p>'


def plain(h):
    return re.sub(r'<[^>]+>', '', h)


def render(pieces):
    return ''.join(para(p) for p in pieces)


# ---------------- 美学 ----------------
LECT = {1: '第一讲 绪论', 2: '第二讲 审美的本质', 3: '第三讲 美感及其特征',
        4: '第四讲 美感的心理要素', 5: '第五讲 审美形态', 6: '第六讲 审美范畴'}
MRZ = ['名词解释', '简答', '真题']
SPEC = [
    ('a01', 1, '美学要义：美学之父与感性学', ['填空', '真题'], [(27, 28)], 'line'),
    ('a02', 1, '美学的历史', [], [(30, 32)], 'num'),
    ('a03', 1, '美学研究的对象', [], [(34, 40)], 'cn1'),
    ('a04', 1, '美学的学科特性', [], [(43, 45)], 'num'),
    ('a05', 1, '美学的理论形态', [], [(47, 51)], 'num'),
    ('a06', 1, '美学的研究方法', [], [(53, 55)], 'line'),
    ('a07', 2, '审美本质的难解性', [], [(58, 61)], 'num'),
    ('a08', 2, '国内关于审美本质的四种观点', ['填空', '真题'], [(63, 66)], 'num'),
    ('a09', 2, '从客观事物的形式探讨美（毕达哥拉斯）', ['填空', '真题'], [(69, 71)], 'line'),
    ('a10', 2, '从精神活动探寻美的本质', ['填空'], [(73, 76)], 'num'),
    ('a11', 2, '从事物与社会生活的关系探求美', [], [(78, 80)], 'line'),
    ('a12', 2, '美的本质：多种因素的对立统一', [], [(82, 87)], 'circ'),
    ('a13', 2, '美为人而存在', [], [(89, 89), (91, 94)], 'num'),
    ('a14', 2, '审美是一种价值关系', [], [(96, 103)], 'num'),
    ('a15', 2, '广义的美与狭义的美', [], [(105, 108)], 'num'),
    ('a16', 2, '真、善与美的区别', [], [(109, 112)], 'num'),
    ('a17', 2, '审美二特征', [], [(114, 115)], 'par'),
    ('a18', 2, '审美的根源在于社会实践活动', ['论述', '真题'], [(117, 120)], 'num'),
    ('a19', 3, '美感研究的兴起', [], [(124, 124)], 'line'),
    ('a20', 3, '美感的定义', [], [(126, 127)], 'line'),
    ('a21', 3, '美感的本质', [], [(129, 129)], 'line'),
    ('a22', 3, '美感的特性', [], [(132, 136)], 'num'),
    ('a23', 3, '美感与认识的区别', ['简答', '论述', '真题'], [(138, 141)], 'circ'),
    ('a24', 3, '美感与生理快感的区别', ['简答', '论述'], [(143, 146)], 'circ'),
    ('a25', 3, '审美欣赏的主客观条件', [], [(149, 150)], 'num'),
    ('a26', 3, '审美判断的基本标准', [], [(152, 155)], 'num'),
    ('a27', 3, '美感（美的欣赏）的一般过程', ['简答', '论述', '真题'], [(157, 167)], 'num'),
    ('a28', 3, '审美的个性差异与社会共同性', ['论述', '真题'], [(169, 169), (171, 173)], 'line'),
    ('a29', 3, '时代、民族、阶级、地域的审美共同性与差异性', ['论述', '真题'], [(175, 182)], 'circ'),
    ('a30', 4, '美感心理的多功能性与四大要素', ['名词解释'], [(185, 187)], 'line'),
    ('a31', 4, '审美感觉', [], [(189, 189), (191, 194)], 'circ'),
    ('a32', 4, '审美知觉', [], [(196, 197)], 'line'),
    ('a33', 4, '审美感知与日常生活感知的区别', ['简答', '论述'], [(199, 202)], 'circ'),
    ('a34', 4, '审美想象的心理实质', [], [(205, 205)], 'line'),
    ('a35', 4, '联想的分类', [], [(207, 210)], 'circ'),
    ('a36', 4, '想象的分类', [], [(212, 216)], 'circ'),
    ('a37', 4, '审美情感的心理实质', ['名词解释', '真题'], [(219, 219)], 'line'),
    ('a38', 4, '审美情感的特殊性', ['名词解释', '真题'], [(221, 223)], 'circ'),
    ('a39', 4, '情感在美感中的动力作用', [], [(225, 225)], 'line'),
    ('a40', 4, '审美理解的特殊性', [], [(228, 229)], 'line'),
    ('a41', 4, '审美理解关乎价值理性', [], [(231, 231)], 'line'),
    ('a42', 4, '审美理解的前提性和融汇性', [], [(233, 234)], 'line'),
    ('a43', 5, '社会美的含义与特征', ['填空', '真题'], [(238, 241)], 'num'),
    ('a44', 5, '人的美 ①：人体美', MRZ, [(245, 248)], 'circ'),
    ('a45', 5, '人的美 ②：行为美', MRZ, [(250, 251)], 'circ'),
    ('a46', 5, '人的美 ③：人格美', MRZ, [(253, 257)], 'circ'),
    ('a47', 5, '劳动美、技术美与社会产品的美', [], [(258, 259)], 'line'),
    ('a48', 5, '自然美的概念与历史', ['名词解释', '真题'], [(262, 263)], 'num'),
    ('a49', 5, '自然美的特征', ['名词解释', '简答', '填空', '真题'], [(265, 267)], 'num'),
    ('a50', 5, '自然美的根源', ['名词解释', '简答', '真题'], [(269, 274)], 'num'),
    ('a51', 5, '何谓艺术美', [], [(277, 277)], 'line'),
    ('a52', 5, '艺术美的特征', [], [(279, 281)], 'line'),
    ('a53', 5, '艺术美和生活丑的关系', [], [(283, 286)], 'par'),
    ('a54', 6, '崇高范畴的提出：朗吉弩斯与阴柔、阳刚', ['名词解释', '真题'], [(289, 289)], 'line'),
    ('a55', 6, '优美的特征', [], [(291, 296)], 'num'),
    ('a56', 6, '崇高的特征', ['名词解释', '真题'], [(298, 301)], 'num'),
    ('a57', 6, '悲：定义、本质与类型', ['名词解释', '真题'], [(304, 306)], 'num'),
    ('a58', 6, '悲的审美本质与社会性崇高', ['名词解释', '真题'], [(307, 308)], 'line'),
    ('a59', 6, '悲作为失败了的社会性崇高的特征', ['名词解释', '真题'], [(310, 313)], 'par'),
    ('a60', 6, '喜：定义、喜感与三种类型', [], [(315, 321)], 'num'),
    ('a61', 6, '滑稽', [], [(323, 324)], 'par'),
    ('a62', 6, '丑', [], [(326, 327)], 'num'),
]
LEVEL = {'cn1': r'^（[一二三四五六七八九十]+）', 'num': r'^\d+\.', 'par': r'^（\d+）', 'circ': r'^[①-⑩]'}


def card(cid, ch, t, tags, sub, body_html, ctx=None, links=None):
    c = {'id': cid, 'ch': ch, 't': t, 'tags': tags, 'b': body_html}
    if sub: c['sub'] = sub
    if ctx: c['ctx'] = ctx
    if links: c['l'] = links
    c['s'] = (t + ' ' + (sub or '') + ' ' + plain(ctx or '') + ' ' + plain(body_html)).lower()
    return c


def fine_cards(base_id, ch, t, tags, lines, level):
    lines_p = [split_inline(l) for l in lines]
    intro, pts = [], []
    if level == 'line':
        pts = [lp for lp in lines_p]
    else:
        for p in (x for lp in lines_p for x in lp):
            if re.match(LEVEL[level], p) or p.startswith('总之'):
                pts.append([p])
            elif pts:
                pts[-1].append(p)
            else:
                intro.append(p)
    ctx = None
    if intro:
        if ''.join(intro).endswith('：'):
            ctx = render(intro)
        else:
            pts.insert(0, intro)
    n = len(pts)
    return [card(f'{base_id}-{k + 1}', ch, t, tags, f'要点 {k + 1} / {n}', render(p), ctx)
            for k, p in enumerate(pts)]


aes_whole, aes_fine, used = [], [], set()
for key, lec, title, tags, ranges, level in SPEC:
    lines = []
    for s, e in ranges:
        for i in range(s, e + 1):
            used.add(i)
            t = STRIP_RE.sub('', AES[i - 1]).strip()
            if t: lines.append(t)
    ch = LECT[lec]
    aes_whole.append(card(key, ch, title, tags, None, render([x for l in lines for x in split_inline(l)])))
    aes_fine += fine_cards(key, ch, title, tags, lines, level)

# ---------------- 真题 ----------------
EX = '2023级真题'
EXAM = [
    ('e00', '考试说明', '2024级美学期末考试题型', ['说明'],
     ['考试时间：2027年1月2日',
      '一、填空题：10个空，每空1分，共10分',
      '二、名词解释：4小题，每小题5分，共20分',
      '三、简答题：4小题，每小题10分，共40分',
      '四、论述题：2小题，每小题15分，共30分'], []),
    ('e01', EX + ' · 填空', '被称为“美学之父”的是____；Aesthetics 原意为____。', ['填空', '真题'],
     ['答案：鲍姆嘉通；感性学。', '1750年鲍姆嘉通《美学》第一卷出版，正式创立美学学科；研究“情”的 Aesthetics 即感性学（感性认识的完善）。'], ['a01']),
    ('e02', EX + ' · 填空', '“审美无利害”出自____的《____》。', ['填空', '真题'],
     ['答案：康德《判断力批判》。', '康德强调审美具有无私性；美感“超功利而含功利性（无目的而合目的性）”。'], ['a13', 'a22']),
    ('e03', EX + ' · 填空', '朱光潜认为美是____的统一；李泽厚认为美是____的统一。', ['填空', '真题'],
     ['答案：主客观；客观性与社会性。', '朱光潜：美在意象；李泽厚：美在社会实践（人的本质力量的对象化）。'], ['a08']),
    ('e04', EX + ' · 填空', '社会美偏重于____；自然美侧重于____。', ['填空', '真题'],
     ['答案：内容；形式（形式美）。', '社会美偏重于内容，形式服从于内容；自然美侧重于形式美（有别于社会美、艺术美）。'], ['a43', 'a49']),
    ('e05', EX + ' · 填空', '最早从客观事物的形式探讨美、提出黄金分割之美的是____。', ['填空', '真题'],
     ['答案：毕达哥拉斯（古希腊）。', '他认为万事万物都由数量关系构成，形式等因素达到和谐组合时便称其为美。'], ['a09']),
    ('e06', EX + ' · 名词解释', '崇高', ['名词解释', '真题'],
     ['崇高（阳刚美）这一范畴在西方由古罗马朗吉弩斯《论崇高》首先提出。',
      '①内容压倒形式：康德称崇高对象为“无形式”，有数学的崇高、力学的崇高两种形态；',
      '②崇高的对象是实践（含审美）较难把握的对象，对象的崇高体现了征服对象的人类的崇高；',
      '③崇高感是动人心魄的惊赞感：对象先形成威压，使主体产生痛感、恐怖感，继而激发主体的想象力和使命感。'], ['a54', 'a56']),
    ('e07', EX + ' · 名词解释', '悲', ['名词解释', '真题'],
     ['美学上的悲指广义的悲剧，即悲剧性。其本质是“历史的必然要求和这个要求的实际上不可能实现之间的冲突”（恩格斯）。',
      '悲是失败了的社会性崇高：体现人的本质力量的实践主体暂时被否定而最终被肯定。',
      '①悲产生于必然的冲突；②悲剧的美感以“痛快”为特征，化痛感为快感，化悲痛为力量。'], ['a57', 'a58', 'a59']),
    ('e08', EX + ' · 名词解释', '自然美', ['名词解释', '真题'],
     ['自然美是指客观世界中自然物、自然现象之美。',
      '特征：①自然性；②侧重于形式美；③寓意的多面性。',
      '根源：外在自然的人化、内在自然的人化、自然与人形成亲和关系。'], ['a48', 'a49', 'a50']),
    ('e09', EX + ' · 名词解释', '审美情感', ['名词解释', '真题'],
     ['审美情感是美感心理四大要素之一。它不是对实际事物的客观反映，而是对主客体关系的一种评价态度：相符则正面评价、产生积极情感（喜迎），不符则负面评价、产生消极情感（恶拒）。',
      '特殊性：①净化了的情感；②自我反思、自我评价的情感；③规范化、形式化的情感。',
      '情感在美感中起动力作用，如磁力线般贯穿各个意象。'], ['a37', 'a38', 'a39']),
    ('e10', EX + ' · 简答', '人的美', ['简答', '真题'],
     ['①人体美：五官长相、身材比例、活动风度之美，是自然美与社会美的有机结合；分为静态美与动态美（魅美、媚美），人工修饰可增添形体之美；',
      '②行为美：日常生活和人际交往中行为举止（含语言）之美，特点是规范性、分寸感、习惯性；',
      '③人格美：意志、品德、情操之美，类型有健全人格之美、自由人格之美、理想人格之美。'], ['a44', 'a45', 'a46']),
    ('e11', EX + ' · 简答', '美感和认识的区别', ['简答', '真题'],
     ['美感偏于诗性，认识偏于思性：', '①美感的动情性与认识的不动情性；', '②美感注重直觉体验，认识凭借逻辑概念；', '③美感容许自由创造，认识要求精确。'], ['a23']),
    ('e12', EX + ' · 简答', '美感的实现过程', ['简答', '真题'],
     ['①准备阶段：审美的静观、专注的凝视，由日常态度进入审美态度（古称“虚静”）；',
      '②美感实现阶段：感知对象形式产生“第一印象”→主客体双向交流，意象衍生推移→审美情感呈现（美感实现的标志）；',
      '③美感后续阶段：回味无穷，审美的再造与超越，由美感进入审美批评。'], ['a27']),
    ('e13', EX + ' · 论述', '审美的根源', ['论述', '真题'],
     ['审美的根源在于社会实践活动。实践是制造和使用工具改造世界和人自身的过程，亦即外在自然与内在自然不断人化的过程。',
      '①审美素质与物质造型；②审美需要与形式感；③从实践到审美的中介性因素。',
      '可结合：美为人而存在（只有人才能审美，审美范围与审美理想随历史发展）；自然美的根源（外在自然的人化、内在自然的人化、人与自然的亲和关系）；李泽厚“美在社会实践”。'], ['a18', 'a13', 'a50']),
    ('e14', EX + ' · 论述', '美感的差异性和共同性', ['论述', '真题'],
     ['①个性差异：取决于先天质素与后天教养；青年初期形成相对稳定的审美系统；表现为形象感知、对象选择、内容领悟的差异。',
      '②社会共同性：审美个性受社会文化制约，渗入时代（最突出）、民族（文化心理：致思方式、观物方式、行为方式）、阶级（防止绝对化）、地域的共同因素。',
      '③二者相辅相成，不能在审美中割裂开来。'], ['a28', 'a29']),
]
aes_exam = [card(i, ch, t, tags, None, render([x for l in body for x in split_inline(l)]), links=lk)
            for i, ch, t, tags, body, lk in EXAM]

# ---------------- 批评史 ----------------
cri_whole, cri_fine = [], []
items, ch = [], ''
for line in CRI[1:]:
    line = line.strip()
    if not line: continue
    m = re.match(r'^第.章\s+(.+)$', line)
    if m: ch = line.replace('  ', ' '); continue
    m = re.match(r'^([一二三四五六七八九十]+)、(.+)$', line)
    if m: items.append({'t': m.group(2), 'ch': ch, 'secs': []}); continue
    m = re.match(r'^（(出处与内涵|出处|内涵|批评史意义)）(.*)$', line)
    items[-1]['secs'].append((m.group(1), m.group(2)) if m else (None, line))

for n, it in enumerate(items, 1):
    secs = it['secs']
    if len(secs) == 1 and secs[0][0] is None:      # 《毛诗序》：一段含 ①②③
        ps = split_inline(secs[0][1])
        secs = [(f'要点 {k + 1} / {len(ps)}', p) for k, p in enumerate(ps)]
    else:
        names = iter(['内涵', '意义'])
        secs = [(lab.replace('批评史意义', '意义') if lab else next(names), txt) for lab, txt in secs]
    whole = ''.join(f'<div class="sec"><span class="pill">{lab}</span>{render(split_inline(txt))}</div>'
                    for lab, txt in secs)
    cid = f'c{n:02d}'
    cri_whole.append(card(cid, it['ch'], it['t'], [], None, whole))
    for k, (lab, txt) in enumerate(secs, 1):
        cri_fine.append(card(f'{cid}-{k}', it['ch'], it['t'], [], lab, render(split_inline(txt))))

# 覆盖检查：美学正文中未使用的非空行应全部是标题
skipped = [(i, AES[i - 1]) for i in range(24, len(AES) + 1) if AES[i - 1].strip() and i not in used]
if '--check' in sys.argv:
    for i, l in skipped: print(i, l)

DATA = {
    'aes': {'name': '美学', 'decks': {'whole': aes_whole, 'fine': aes_fine, 'exam': aes_exam}},
    'cri': {'name': '中国文学批评史', 'decks': {'whole': cri_whole, 'fine': cri_fine}},
}
tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
out = tpl.replace('/*DATA*/null', json.dumps(DATA, ensure_ascii=False, separators=(',', ':')))
root = os.path.dirname(HERE)
for name in ('index.html', '小马的美学与批评史抽卡.html'):
    open(os.path.join(root, name), 'w', encoding='utf-8').write(out)
print({k: {d: len(v) for d, v in s['decks'].items()} for k, s in DATA.items()}, 'skipped', len(skipped))
