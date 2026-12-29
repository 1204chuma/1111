#!/usr/bin/env python3
"""将《国家公务员制度复习提纲》与《涉外商务秘书英语》转为抽认卡数据，注入 template_civil_eng.html。"""
import html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
CIV = [l.strip() for l in open('/tmp/doc2/civil.txt', encoding='utf-8').read().split('\n')]
ENG = [l.strip() for l in open('/tmp/doc2/english.txt', encoding='utf-8').read().split('\n')]

MARK_RE = re.compile(r'^([①-⑩]|\d+\)|[a-z]\.)\s*(.*)$')
STAR_RE = re.compile(r'\s*(★+)$')


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'《([^》]*)》', r'<span class="bk">《\1》</span>', s)
    s = re.sub(r'“([^”]*)”', r'<span class="q">“\1”</span>', s)
    return s


def para(piece):
    m = MARK_RE.match(piece)
    mk, rest = (m.group(1), m.group(2)) if m else (None, piece)
    idx = rest.find('：')
    if 0 < idx <= 22:
        body = '<b>' + inline(rest[:idx + 1]) + '</b>' + inline(rest[idx + 1:])
    elif piece.startswith(('【材料】', '【分析】')):
        body = '<b>' + inline(piece[:4]) + '</b>' + inline(piece[4:])
    else:
        body = inline(rest)
    return '<p>' + (f'<span class="mk">{mk}</span>' if mk else '') + body + '</p>'


def plain(h):
    return re.sub(r'<[^>]+>', '', h)


def render(pieces):
    return ''.join(para(p) for p in pieces)


def card(cid, ch, t, tags, sub, body_html, ctx=None):
    c = {'id': cid, 'ch': ch, 't': t, 'tags': tags, 'b': body_html}
    if sub: c['sub'] = sub
    if ctx: c['ctx'] = ctx
    c['s'] = (t + ' ' + (sub or '') + ' ' + plain(ctx or '') + ' ' + plain(body_html)).lower()
    return c


# ============================================================
# 1. 国家公务员制度
# ============================================================
civ_whole, civ_fine = [], []
civ_idx = 0


def add_civ(ch, title, tag, stars, lines, ctx_lines=None):
    global civ_idx
    civ_idx += 1
    cid = f'g{civ_idx:02d}'
    tags = [tag] + ([stars] if stars else [])
    ctx_html = render(ctx_lines) if ctx_lines else None
    civ_whole.append(card(cid, ch, title, tags, None, render(lines), ctx_html))
    if len(lines) == 1:
        civ_fine.append(card(f'{cid}-1', ch, title, tags, '要点 1 / 1', render(lines), ctx_html))
    else:
        n = len(lines)
        for k, ln in enumerate(lines, 1):
            civ_fine.append(card(f'{cid}-{k}', ch, title, tags, f'要点 {k} / {n}', render([ln]), ctx_html))


sec_map = {'一、单选': ('一、单选高频考点', '单选'),
           '二、名词解释': ('二、名词解释', '名词解释'),
           '三、简答': ('三、简答', '简答')}

cur_ch, cur_tag = None, None
cur_item = None
i = 1  # skip line 0 title
while i < len(CIV):
    ln = CIV[i]
    if ln in sec_map:
        if cur_item:
            add_civ(cur_ch, cur_item['t'], cur_tag, cur_item['st'], cur_item['lines'])
            cur_item = None
        cur_ch, cur_tag = sec_map[ln]
        i += 1
        continue
    if ln == '四、案例分析':
        if cur_item:
            add_civ(cur_ch, cur_item['t'], cur_tag, cur_item['st'], cur_item['lines'])
            cur_item = None
        break
    m = re.match(r'^(\d+)\.\s*(.+)$', ln)
    if m and cur_ch:
        if cur_item:
            add_civ(cur_ch, cur_item['t'], cur_tag, cur_item['st'], cur_item['lines'])
        raw_t = m.group(2)
        sm = STAR_RE.search(raw_t)
        stars = sm.group(1) if sm else ''
        title = STAR_RE.sub('', raw_t).strip()
        cur_item = {'t': title, 'st': stars, 'lines': []}
    elif cur_item and ln:
        cur_item['lines'].append(ln)
    i += 1

# 四、案例分析
case_start = CIV.index('四、案例分析') + 1
t1_start = CIV.index('附表一　数字速记')
cur_case = None
for ln in CIV[case_start:t1_start]:
    m = re.match(r'^(预测[一二三四五])：(.+)$', ln)
    if m:
        if cur_case:
            add_civ('四、案例分析', cur_case['t'], '案例', cur_case['st'], cur_case['lines'], cur_case['ctx'])
        sm = STAR_RE.search(m.group(2))
        stars = sm.group(1) if sm else ''
        title = m.group(1) + '：' + STAR_RE.sub('', m.group(2)).strip()
        cur_case = {'t': title, 'st': stars, 'ctx': [], 'lines': []}
    elif ln.startswith('【材料】'):
        cur_case['ctx'].append(ln)
    elif ln == '【分析】':
        continue
    elif cur_case and ln:
        cur_case['lines'].append(ln)
if cur_case:
    add_civ('四、案例分析', cur_case['t'], '案例', cur_case['st'], cur_case['lines'], cur_case['ctx'])

# 附表一 数字速记
t2_start = CIV.index('附表二　易混对照')
t1_rows = CIV[t1_start + 3:t2_start]  # skip header + 2 col headers
pairs1 = [(t1_rows[k], t1_rows[k + 1]) for k in range(0, len(t1_rows), 2)]
tbl1 = '<table class="tbl"><tr><th>考点</th><th>数字／表述</th></tr>' + ''.join(
    f'<tr><td><b>{inline(a)}</b></td><td>{inline(b)}</td></tr>' for a, b in pairs1) + '</table>'
civ_idx += 1
civ_whole.append(card(f'g{civ_idx:02d}', '附表一 数字速记', '数字速记总表（18项）', ['速记'], None, tbl1))
for k, (a, b) in enumerate(pairs1, 1):
    civ_fine.append(card(f'g{civ_idx:02d}-{k}', '附表一 数字速记', a, ['速记'], f'速记 {k} / {len(pairs1)}', f'<p><b>{inline(b)}</b></p>'))

# 附表二 易混对照
rev_start = CIV.index('附：按教材核对修订记录')
t2_rows = CIV[t2_start + 5:rev_start]  # skip header + 4 col headers
quads2 = [(t2_rows[k], t2_rows[k + 1], t2_rows[k + 2], t2_rows[k + 3]) for k in range(0, len(t2_rows), 4)]
tbl2 = '<table class="tbl"><tr><th>对比项</th><th>前者</th><th>后者</th><th>区别要点</th></tr>' + ''.join(
    f'<tr><td><b>{inline(a)}</b></td><td>{inline(b)}</td><td>{inline(c)}</td><td>{inline(d)}</td></tr>'
    for a, b, c, d in quads2) + '</table>'
civ_idx += 1
civ_whole.append(card(f'g{civ_idx:02d}', '附表二 易混对照', '易混概念对照总表（10组）', ['对照'], None, tbl2))
for k, (a, b, c, d) in enumerate(quads2, 1):
    body = f'<p><b>前者：</b>{inline(b)}</p><p><b>后者：</b>{inline(c)}</p><p><b>区别要点：</b>{inline(d)}</p>'
    civ_fine.append(card(f'g{civ_idx:02d}-{k}', '附表二 易混对照', a, ['对照'], f'对照 {k} / {len(quads2)}', body))

# 附：按教材核对修订记录
rev_note = CIV[rev_start + 1]
rev_end_note = CIV[-1]
rev_rows = CIV[rev_start + 7:-1]  # skip title + note + 5 col headers, and last summary line
revs = [rev_rows[k:k + 5] for k in range(0, len(rev_rows), 5)]
for grp_i in range(0, len(revs), 6):
    chunk = revs[grp_i:grp_i + 6]
    civ_idx += 1
    s_no, e_no = chunk[0][0], chunk[-1][0]
    body = ''.join(
        f'<div class="sec"><span class="pill">#{r[0]} {inline(r[1])}（p.{inline(r[4])}）</span>'
        f'<p><b>原稿问题：</b>{inline(r[2])}</p>'
        f'<p><b>教材表述：</b>{inline(r[3])}</p></div>'
        for r in chunk
    )
    if grp_i + 6 >= len(revs):
        body += f'<div class="ctx"><p>{inline(rev_end_note)}</p></div>'
    civ_whole.append(card(f'g{civ_idx:02d}', '附：按教材核对修订记录', f'教材核对修订记录（#{s_no}—#{e_no}）', ['修订'], None, body, f'<p>{inline(rev_note)}</p>'))
for r in revs:
    civ_idx += 1
    body = f'<p><b>原稿问题：</b>{inline(r[2])}</p><p><b>教材表述：</b>{inline(r[3])}</p><p><b>教材页码：</b>{inline(r[4])}</p>'
    civ_fine.append(card(f'g{civ_idx:02d}', '附：按教材核对修订记录', f'#{r[0]} {r[1]}', ['修订'], f'修订 {r[0]} / {len(revs)}', body, f'<p>{inline(rev_note)}</p>'))


# ============================================================
# 2. 涉外商务秘书英语
# ============================================================
eng_whole, eng_fine = [], []
eng_idx = 0


def eng_word_html(lines):
    out = []
    for ln in lines:
        if re.match(r'^[①②③]\s*', ln):
            out.append(f'<div class="sec"><span class="pill">{inline(ln)}</span></div>')
        elif '｜' in ln:
            parts = [p.strip() for p in ln.split('｜') if p.strip()]
            out.append(''.join(f'<p>{fmt_vocab(p)}</p>' for p in parts))
        else:
            out.append(f'<p>{fmt_vocab(ln)}</p>')
    return ''.join(out)


def fmt_vocab(s):
    m = re.match(r'^([A-Za-z0-9\s/\-\'’().&,]+?)\s+((?:n\.|v\.|adj\.|adv\.|prep\.|conj\.|[\u4e00-\u9fff（]).*)$', s)
    if m:
        return f'<span class="en">{html.escape(m.group(1))}</span> {inline(m.group(2))}'
    return inline(s)


def fmt_phrase(s):
    if '｜' in s:
        return ''.join(f'<p>{fmt_phrase(p.strip())}</p>' for p in s.split('｜') if p.strip())
    m = re.match(r'^([A-Za-z0-9\s/\-\'’().&,…]+?)\s+([\u4e00-\u9fff“（].*)$', s)
    if m:
        return f'<p><span class="en">{html.escape(m.group(1))}</span>　{inline(m.group(2))}</p>'
    return f'<p>{inline(s)}</p>'


def chunk_list(lst, size):
    return [lst[k:k + size] for k in range(0, len(lst), size)]


# 课程总览（前4行）
eng_idx += 1
overview_html = render(ENG[1:4])
eng_whole.append(card(f'e{eng_idx:02d}', '课程说明', '课程结构与单元一览', ['总汇'], None, overview_html))
eng_fine.append(card(f'e{eng_idx:02d}-1', '课程说明', '课程结构与单元一览', ['总汇'], None, overview_html))

# 识别单元与总汇、附录切分点
unit_starts = [idx for idx, l in enumerate(ENG) if re.match(r'^(Unit\s+\d+|专题　AI 与秘书)', l)]
part2_idx = ENG.index('第二部分　应用文总汇')
appx_idx = ENG.index('附录　易混辨析')
bounds = unit_starts + [part2_idx]

for u_i in range(len(unit_starts)):
    s_i, e_i = bounds[u_i], bounds[u_i + 1]
    u_title = ENG[s_i].replace('　', ' ')
    u_intro = ENG[s_i + 1]
    u_lines = ENG[s_i + 2:e_i]
    # 拆五个板块
    sec_pos = [idx for idx, l in enumerate(u_lines) if re.match(r'^[一二三四五]、', l)]
    sec_pos.append(len(u_lines))
    for k in range(len(sec_pos) - 1):
        sec_head = u_lines[sec_pos[k]]
        sec_body = u_lines[sec_pos[k] + 1:sec_pos[k + 1]]
        eng_idx += 1
        cid = f'e{eng_idx:02d}'
        ctx_u = f'<p>{inline(u_intro)}</p>' if k == 0 else None
        u_prefix = ' '.join(u_title.split()[:2]) if u_title.startswith('Unit') else u_title.split()[0]

        if sec_head.startswith('一、必背单词'):
            eng_whole.append(card(cid, u_title, f'{u_prefix} 必背单词', ['单词'], None, eng_word_html(sec_body), ctx_u))
            # 细卡：有 ①②③ 按分类拆，否则每6行一组
            groups, cur_g, cur_lbl = [], [], None
            for ln in sec_body:
                if re.match(r'^[①②③]\s*', ln):
                    if cur_g: groups.append((cur_lbl, cur_g))
                    cur_lbl, cur_g = ln, []
                else:
                    cur_g.append(ln)
            if cur_g: groups.append((cur_lbl, cur_g))
            if len(groups) == 1 and groups[0][0] is None:
                chunks = chunk_list(groups[0][1], 6)
                for gi, ch_l in enumerate(chunks, 1):
                    eng_fine.append(card(f'{cid}-{gi}', u_title, f'{u_prefix} 必背单词', ['单词'], f'单词 {gi} / {len(chunks)}', eng_word_html(ch_l), ctx_u if gi == 1 else None))
            else:
                for gi, (lbl, ch_l) in enumerate(groups, 1):
                    eng_fine.append(card(f'{cid}-{gi}', u_title, f'{u_prefix} 必背单词 · {lbl or gi}', ['单词'], f'分类 {gi} / {len(groups)}', eng_word_html(ch_l), ctx_u if gi == 1 else None))

        elif sec_head.startswith('二、必背词组'):
            w_html = ''.join(fmt_phrase(l) for l in sec_body)
            eng_whole.append(card(cid, u_title, f'{u_prefix} 必背词组', ['词组'], None, w_html))
            chunks = chunk_list(sec_body, 6)
            for gi, ch_l in enumerate(chunks, 1):
                eng_fine.append(card(f'{cid}-{gi}', u_title, f'{u_prefix} 必背词组', ['词组'], f'词组 {gi} / {len(chunks)}', ''.join(fmt_phrase(l) for l in ch_l)))

        elif sec_head.startswith('三、必背句子'):
            pairs = []
            j = 0
            while j < len(sec_body):
                if j + 1 < len(sec_body) and sec_body[j + 1].startswith('译：'):
                    pairs.append((sec_body[j], sec_body[j + 1]))
                    j += 2
                else:
                    pairs.append((sec_body[j], ''))
                    j += 1
            w_html = ''.join(f'<div class="sec"><p><span class="en">{html.escape(en)}</span></p><p>{inline(zh)}</p></div>' for en, zh in pairs)
            eng_whole.append(card(cid, u_title, sec_head.replace('三、', f'{u_prefix} '), ['句子'], None, w_html))
            for gi, (en, zh) in enumerate(pairs, 1):
                eng_fine.append(card(f'{cid}-{gi}', u_title, en, ['句子'], f'句子 {gi} / {len(pairs)}', f'<p>{inline(zh)}</p>'))

        elif sec_head.startswith('四、翻译练习'):
            pairs, notes = [], []
            j = 0
            while j < len(sec_body):
                if sec_body[j].startswith('中：') and j + 1 < len(sec_body) and sec_body[j + 1].startswith('英：'):
                    pairs.append((sec_body[j][2:].strip(), sec_body[j + 1][2:].strip()))
                    j += 2
                else:
                    notes.append(sec_body[j])
                    j += 1
            w_html = ''.join(f'<div class="sec"><p><b>中：</b>{inline(zh)}</p><p><b>英：</b><span class="en">{html.escape(en)}</span></p></div>' for zh, en in pairs)
            if notes:
                w_html += f'<div class="ctx">{render(notes)}</div>'
            eng_whole.append(card(cid, u_title, sec_head.replace('四、', f'{u_title.split()[0]} '), ['翻译'], None, w_html))
            n_ctx = f'<div class="ctx">{render(notes)}</div>' if notes else ''
            for gi, (zh, en) in enumerate(pairs, 1):
                b = f'<p><span class="en">{html.escape(en)}</span></p>' + (n_ctx if gi == len(pairs) else '')
                eng_fine.append(card(f'{cid}-{gi}', u_title, zh, ['翻译'], f'翻译 {gi} / {len(pairs)}', b))

        else:  # 五、应用文 或 写作／口语框架
            head_clean = re.sub(r'^五、', '', sec_head)
            star_m = STAR_RE.search(head_clean)
            stars = star_m.group(1) if star_m else ''
            head_clean = STAR_RE.sub('', head_clean).strip()
            tags = ['应用文'] + ([stars] if stars else [])

            def render_writing(lines):
                out, in_sample, buf = [], False, []
                def flush_sample():
                    nonlocal in_sample, buf
                    if buf:
                        out.append('<div class="sample">' + ''.join(f'<p>{html.escape(x)}</p>' for x in buf) + '</div>')
                        buf = []
                    in_sample = False
                for l in lines:
                    if re.match(r'^范文', l):
                        flush_sample()
                        out.append(f'<p><b>{inline(l)}</b></p>')
                        in_sample = True
                    elif l.startswith(('写作要点：', '说明：', '第一层', '第二层', '第三层', '结尾')):
                        flush_sample()
                        out.append(para(l))
                    elif in_sample:
                        buf.append(l)
                    else:
                        out.append(para(l))
                flush_sample()
                return ''.join(out)

            eng_whole.append(card(cid, u_title, head_clean, tags, None, render_writing(sec_body)))
            # 细卡拆成：概览/定义特点、各范文、写作要点
            sub_blocks, cur_b_lbl, cur_b_lines = [], '要点与特征', []
            for l in sec_body:
                if re.match(r'^范文', l) or l.startswith('写作要点：'):
                    if cur_b_lines:
                        sub_blocks.append((cur_b_lbl, cur_b_lines))
                    cur_b_lbl = l.split('：')[0]
                    cur_b_lines = [l]
                else:
                    cur_b_lines.append(l)
            if cur_b_lines:
                sub_blocks.append((cur_b_lbl, cur_b_lines))
            for gi, (lbl, blines) in enumerate(sub_blocks, 1):
                eng_fine.append(card(f'{cid}-{gi}', u_title, f'{head_clean} · {lbl}', tags, f'模块 {gi} / {len(sub_blocks)}', render_writing(blines)))

# 第二部分 应用文总汇
p2_lines = ENG[part2_idx + 1:appx_idx]
p2_intro = p2_lines[0]
# 一、七类文书对照
i_t7 = p2_lines.index('一、七类文书对照')
i_step = p2_lines.index('二、通用写作步骤')
i_sent = p2_lines.index('三、高频句式库')

t7_rows = p2_lines[i_t7 + 6:i_step]  # skip header + 5 cols
docs7 = [t7_rows[k:k + 5] for k in range(0, len(t7_rows), 5)]
tbl7 = '<table class="tbl"><tr><th>文种</th><th>对象与语体</th><th>必备要素与场景</th></tr>' + ''.join(
    f'<tr><td><b>{inline(d[0])}</b></td><td>{inline(d[1])}<br><small>{inline(d[2])}</small></td><td>{inline(d[3])}<br><small>{inline(d[4])}</small></td></tr>'
    for d in docs7) + '</table>'
eng_idx += 1
eng_whole.append(card(f'e{eng_idx:02d}', '第二部分 应用文总汇', '七类文书对照总表', ['总汇'], None, tbl7, f'<p>{inline(p2_intro)}</p>'))
for k, d in enumerate(docs7, 1):
    b = f'<p><b>行文对象：</b>{inline(d[1])}</p><p><b>语体：</b>{inline(d[2])}</p><p><b>必备格式要素：</b>{inline(d[3])}</p><p><b>典型场景：</b>{inline(d[4])}</p>'
    eng_fine.append(card(f'e{eng_idx:02d}-{k}', '第二部分 应用文总汇', d[0], ['总汇'], f'文种 {k} / {len(docs7)}', b))

# 二、通用写作步骤
steps5 = p2_lines[i_step + 1:i_sent]
eng_idx += 1
eng_whole.append(card(f'e{eng_idx:02d}', '第二部分 应用文总汇', '应用文通用写作五步法', ['总汇'], None, render(steps5)))
for k, stp in enumerate(steps5, 1):
    eng_fine.append(card(f'e{eng_idx:02d}-{k}', '第二部分 应用文总汇', f'通用写作第 {k} 步', ['总汇'], f'步骤 {k} / {len(steps5)}', para(stp)))

# 三、高频句式库
sent_lines = p2_lines[i_sent + 1:]
sent_groups, cur_sg = [], None
for l in sent_lines:
    if l.endswith('：'):
        cur_sg = [l[:-1], []]
        sent_groups.append(cur_sg)
    elif cur_sg:
        cur_sg[1].append(l)
w_sent = ''.join(f'<div class="sec"><span class="pill">{inline(g[0])}</span>' + ''.join(fmt_phrase(x) for x in g[1]) + '</div>' for g in sent_groups)
eng_idx += 1
eng_whole.append(card(f'e{eng_idx:02d}', '第二部分 应用文总汇', '应用文高频句式库', ['总汇'], None, w_sent))
for k, (lbl, items_s) in enumerate(sent_groups, 1):
    eng_fine.append(card(f'e{eng_idx:02d}-{k}', '第二部分 应用文总汇', f'高频句式 · {lbl}', ['总汇'], f'分类 {k} / {len(sent_groups)}', ''.join(fmt_phrase(x) for x in items_s)))

# 附录 易混辨析
ap_lines = ENG[appx_idx + 1:]
i_ap2 = ap_lines.index('二、易混词')
ap1 = ap_lines[1:i_ap2]
ap2 = ap_lines[i_ap2 + 1:]

eng_idx += 1
eng_whole.append(card(f'e{eng_idx:02d}', '附录 易混辨析', '易混文种辨析', ['辨析'], None, render(ap1)))
for k, l in enumerate(ap1, 1):
    eng_fine.append(card(f'e{eng_idx:02d}-{k}', '附录 易混辨析', l.split('：')[0], ['辨析'], f'文种辨析 {k} / {len(ap1)}', para(l)))

eng_idx += 1
eng_whole.append(card(f'e{eng_idx:02d}', '附录 易混辨析', '易混词汇辨析', ['辨析'], None, render(ap2)))
for k, l in enumerate(ap2, 1):
    eng_fine.append(card(f'e{eng_idx:02d}-{k}', '附录 易混辨析', l.split('：')[0], ['辨析'], f'词汇辨析 {k} / {len(ap2)}', para(l)))

# ============================================================
# 3. 秘书礼仪
# ============================================================
ETQ = [l.strip() for l in open('/tmp/doc2/etiquette.txt', encoding='utf-8').read().split('\n')]
etq_whole, etq_fine = [], []
etq_idx = 0

def split_circ_etq(line):
    # 把同一行中非开头的 ②③④ 等拆成独立段落
    parts = re.split(r'(?<=。)\s*(?=[①-⑳])|(?<=；)\s*(?=[①-⑳])|\s+(?=[⑤⑥⑦⑧⑨⑩⑪⑫])', line)
    return [p.strip() for p in parts if p.strip()]

def parse_etq_tags(raw):
    tags = []
    sm = re.search(r'（(★+)）', raw)
    if sm: tags.append(sm.group(1))
    tm = re.search(r'【([^】]+)】', raw)
    if tm:
        tstr = tm.group(1)
        if '考过' in tstr: tags.append('考过')
        for k in ('单选', '选择', '判断', '改错', '填空', '名词解释', '简答', '论述', '案例', '材料'):
            if k in tstr:
                mapped = {'选择': '单选', '改错': '判断', '材料': '案例'}.get(k, k)
                if mapped not in tags: tags.append(mapped)
    title = re.sub(r'（★+）|【[^】]+】', '', raw).strip()
    return title, tags

# 考试说明与往年考法
i_ch1 = next(i for i, l in enumerate(ETQ) if l.startswith('第 1 章'))
i_past = ETQ.index('往年考法回顾（据任课教师课上原话，括号内为课时与时刻）')
exam_rows = ETQ[8:i_past]
exam_tbl = '<table class="tbl"><tr><th>题型</th><th>题量与分值</th><th>答题要求</th></tr>' + ''.join(
    f'<tr><td><b>{inline(exam_rows[k])}</b></td><td>{inline(exam_rows[k+1])}<br>{inline(exam_rows[k+2])}</td><td>{inline(exam_rows[k+3])}</td></tr>'
    for k in range(0, len(exam_rows), 4)) + '</table>'
etq_idx += 1
etq_whole.append(card(f'l{etq_idx:02d}', '考情与考法', '考试形式与题型分值', ['总汇'], None, f'<p>{inline(ETQ[2])}</p>' + exam_tbl))
etq_fine.append(card(f'l{etq_idx:02d}-1', '考情与考法', '考试形式与题型分值', ['总汇'], None, f'<p>{inline(ETQ[2])}</p>' + exam_tbl))

past_rows = ETQ[i_past + 4:i_ch1 - 1]
past_tbl = '<table class="tbl"><tr><th>题型</th><th>往年考过内容</th></tr>' + ''.join(
    f'<tr><td><b>{inline(past_rows[k])}</b></td><td>{inline(past_rows[k+1])}</td></tr>'
    for k in range(0, len(past_rows), 2)) + '</table>'
etq_idx += 1
etq_whole.append(card(f'l{etq_idx:02d}', '考情与考法', '往年考法回顾（老师课上原话）', ['考过'], None, past_tbl, f'<p>{inline(ETQ[i_ch1 - 1])}</p>'))
for k in range(0, len(past_rows), 2):
    etq_fine.append(card(f'l{etq_idx:02d}-{k//2+1}', '考情与考法', f'往年考过 · {past_rows[k]}', ['考过'], f'考法 {k//2+1} / {len(past_rows)//2}', para(past_rows[k+1])))

# 第 1-9 章
i_a1 = ETQ.index('附一  数字与细节速记表')
cur_ch = ''
cur_it = None

def flush_etq():
    global etq_idx
    if not cur_it: return
    etq_idx += 1
    cid = f'l{etq_idx:02d}'
    pts = [p for ln in cur_it['lines'] for p in split_circ_etq(ln)]
    note_html = f'<div class="ctx">{render(cur_it["notes"])}</div>' if cur_it['notes'] else ''
    etq_whole.append(card(cid, cur_ch, cur_it['t'], cur_it['tags'], None, render(pts) + note_html))
    if len(pts) <= 1:
        etq_fine.append(card(f'{cid}-1', cur_ch, cur_it['t'], cur_it['tags'], '要点 1 / 1', render(pts) + note_html))
    else:
        for k, p in enumerate(pts, 1):
            etq_fine.append(card(f'{cid}-{k}', cur_ch, cur_it['t'], cur_it['tags'], f'要点 {k} / {len(pts)}', render([p]) + (note_html if k == len(pts) else '')))

for ln in ETQ[i_ch1:i_a1]:
    if re.match(r'^第 \d+ 章\s+', ln):
        flush_etq(); cur_it = None
        cur_ch = re.sub(r'\s+', ' ', ln)
        continue
    m = re.match(r'^(\d+)\.\s*(.+)$', ln)
    if m:
        flush_etq()
        title, tags = parse_etq_tags(m.group(2))
        cur_it = {'t': f'{m.group(1)}. {title}', 'tags': tags, 'lines': [], 'notes': []}
        continue
    if re.match(r'^图 \d+\s+', ln):
        continue
    if cur_it:
        if ln.startswith('原话：') or ln.startswith('考法提醒：'):
            cur_it['notes'].append(ln)
        else:
            cur_it['lines'].append(ln)
flush_etq()

# 附一 数字与细节速记表
i_a2 = ETQ.index('附二  易混点对照')
a1_rows = ETQ[i_a1 + 4:i_a2]
a1_trips = [a1_rows[k:k+3] for k in range(0, len(a1_rows), 3)]
tbl_a1 = '<table class="tbl"><tr><th>考点</th><th>数字／表述</th><th>对应</th></tr>' + ''.join(
    f'<tr><td><b>{inline(r[0])}</b></td><td>{inline(r[1])}</td><td><small>{inline(r[2])}</small></td></tr>'
    for r in a1_trips) + '</table>'
etq_idx += 1
etq_whole.append(card(f'l{etq_idx:02d}', '附一 数字与细节速记表', f'数字与细节速记总表（{len(a1_trips)}项）', ['速记'], None, tbl_a1))
for k, r in enumerate(a1_trips, 1):
    etq_fine.append(card(f'l{etq_idx:02d}-{k}', '附一 数字与细节速记表', r[0], ['速记'], f'速记 {k} / {len(a1_trips)}', f'<p><b>{inline(r[1])}</b></p><p><small>对应：{inline(r[2])}</small></p>'))

# 附二 易混点对照
a2_rows = ETQ[i_a2 + 4:]
a2_trips = [a2_rows[k:k+3] for k in range(0, len(a2_rows), 3)]
tbl_a2 = '<table class="tbl"><tr><th>考点</th><th>其一</th><th>其二</th></tr>' + ''.join(
    f'<tr><td><b>{inline(r[0])}</b></td><td>{inline(r[1])}</td><td>{inline(r[2])}</td></tr>'
    for r in a2_trips) + '</table>'
etq_idx += 1
etq_whole.append(card(f'l{etq_idx:02d}', '附二 易混点对照', f'易混点对照总表（{len(a2_trips)}组）', ['对照'], None, tbl_a2))
for k, r in enumerate(a2_trips, 1):
    etq_fine.append(card(f'l{etq_idx:02d}-{k}', '附二 易混点对照', r[0], ['对照'], f'对照 {k} / {len(a2_trips)}', f'<p><b>其一：</b>{inline(r[1])}</p><p><b>其二：</b>{inline(r[2])}</p>'))

DATA = {
    'civil': {'name': '国家公务员制度', 'decks': {'whole': civ_whole, 'fine': civ_fine}},
    'eng': {'name': '涉外商务秘书英语', 'decks': {'whole': eng_whole, 'fine': eng_fine}},
    'etq': {'name': '秘书礼仪', 'decks': {'whole': etq_whole, 'fine': etq_fine}},
}
tpl = open(os.path.join(HERE, 'template_civil_eng.html'), encoding='utf-8').read()
out = tpl.replace('/*DATA*/null', json.dumps(DATA, ensure_ascii=False, separators=(',', ':')))
root = os.path.dirname(HERE)
target = os.path.join(root, '国家公务员制度与英语抽卡.html')
open(target, 'w', encoding='utf-8').write(out)
print({k: {d: len(v) for d, v in s['decks'].items()} for k, s in DATA.items()}, 'size:', os.path.getsize(target))
