# -*- coding: utf-8 -*-
"""从 buffett-life-archive 的真实文件生成巴菲特知识图谱（单文件交互式 HTML）。"""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
OUT = HERE / 'buffett-knowledge-graph.html'
TPL = HERE / 'graph-template.html'

nodes = []
links = []
seen = set()

def node(id, name, type, group, path=None, desc='', freq=None, value=1):
    if id in seen:
        return
    seen.add(id)
    nodes.append(dict(id=id, name=name, type=type, group=group,
                      path=path, desc=desc, freq=freq, value=value))

def link(a, b, label, kind=''):
    if a in seen and b in seen and a != b:
        links.append(dict(source=a, target=b, label=label, kind=kind))

def read(p):
    return (REPO / p).read_text(encoding='utf-8')

def summary(p, limit=190):
    try:
        t = read(p)
    except Exception:
        return ''
    parts = t.split('\n---\n')
    body = parts[-1] if len(parts) > 1 else t
    lines = [l.strip() for l in body.splitlines() if l.strip()]
    for l in lines:
        if l.startswith('#') or l.startswith('>') or l.startswith('另见'):
            continue
        if len(l) < 45:
            continue
        l = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', l)
        return l[:limit].rstrip('，。；、 ') + '…'
    return ''

# ---------- 中心 ----------
node('core', '沃伦·巴菲特', 'core', '核心',
     path='README.md',
     desc='Warren E. Buffett（1930.08.30—2026.12.01）。价值投资的代表人物，1956 年创立巴菲特合伙企业，1965 年取得伯克希尔·哈撒韦控制权，2026 年 1 月交任 CEO，2026 年 12 月 1 日逝世。本图谱的全部节点均来自「沃伦·巴菲特生平全档案」仓库。',
     value=34)

# ---------- 索引解析 ----------
concept_groups = ['核心投资哲学', '商业分析与治理', '伯克希尔运营', '投资策略与品种', '宏观与风险']
chapter = read('04-思想体系/索引/核心思想图谱.md')
current = None
concepts = {}   # name -> (group, freq)
for raw in chapter.splitlines():
    line = raw.strip()
    if line in concept_groups:
        current = line
        continue
    if current and '—' in line and not line.startswith('另见'):
        name = re.split(r'[（—]', line)[0].strip()
        if not name or name.startswith('另见'):
            continue
        m = re.search(r'(\d+)\s*篇', line)
        concepts[name] = (current, int(m.group(1)) if m else None)

industries = {}
for raw in chapter.splitlines():
    line = raw.strip()
    m = re.match(r'^(保险业|银行业|零售与消费|媒体与出版|纺织业务|航空业|能源|铁路运输|科技与互联网)（(.+?)）$', line)
    if m:
        name = m.group(1)
        industries[name] = [x.strip() for x in m.group(2).split('、')]
        # 行业观察段落里的行业本身也是概念节点
        concepts.setdefault(name, ('行业观察', None))

people = {}
for raw in read('04-思想体系/索引/人物索引.md').splitlines():
    m = re.match(r'^(.+?)（.+?）— 出现于 (\d+) 篇信件', raw.strip())
    if m:
        people[m.group(1)] = int(m.group(2))

companies = {}
company_group = {}
cg = None
company_groups = ['保险承保', '旗下企业', '铁路与能源', '消费品', '零售与家居', '制造', '媒体', '金融与服务', '航空服务', '投资持仓', '历史关联']
for raw in read('04-思想体系/索引/公司索引.md').splitlines():
    line = raw.strip()
    if line in company_groups:
        cg = line
        continue
    m = re.match(r'^(.+?)（.+?）— (\d+) 篇$', line)
    if m and cg:
        companies[m.group(1)] = int(m.group(2))
        company_group[m.group(1)] = cg

# ---------- 主题层 ----------
theme_desc = {
    '核心投资哲学': '巴菲特反复阐述的投资原则：复利、低估、内在价值、安全边际、能力圈、护城河与市场先生。',
    '商业分析与治理': '如何判断一门生意与管理者：管理层、诚信、品牌、企业文化、公司治理与收购标准。',
    '伯克希尔运营': '伯克希尔体系自身的运转逻辑：浮存金、承保纪律、账面价值、资本配置与税收效率。',
    '投资策略与品种': '套利、债券与可转换证券等具体工具，是合伙基金时期与伯克希尔的重要策略。',
    '宏观与风险': '对通胀、杠杆、衍生品、市场预测与有效市场理论的一贯态度。',
    '行业观察': '信件中被反复分析的行业，以及对应的代表性公司。',
}
for t, d in theme_desc.items():
    node('theme:' + t, t, 'theme', '主题', path='04-思想体系/索引/核心思想图谱.md',
         desc=d, value=17)
    link('core', 'theme:' + t, '思想体系')

# ---------- 人物 ----------
person_desc = {
    '格雷厄姆': '本杰明·格雷厄姆，哥伦比亚大学教授，《聪明的投资者》作者。1951 年巴菲特成为其学生，1954—1956 年在格雷厄姆-纽曼公司共事。安全边际与低估思想的源头。',
    '芒格': '查理·芒格（1924—2023），1959 年与巴菲特相识，伯克希尔副董事长。他推动巴菲特从「捡烟蒂」转向「以合理价格买伟大企业」，被称为伯克希尔的建筑师。',
    '阿吉特·贾恩': 'Ajit Jain，伯克希尔保险业务副主席。1986 年加入，主导国民保险与再保险业务，是浮存金体系的关键执行者。',
    '格雷格·阿贝尔': 'Greg Abel，2026 年 1 月 1 日起任伯克希尔总裁兼 CEO，2026 年 9 月接任董事（巴菲特转任荣誉董事长）。此前长期负责能源与非保险业务。',
    '托德·库姆斯': 'Todd Combs，2010 年加入伯克希尔，与泰德·韦施勒共同管理部分股票投资组合。',
    '泰德·韦施勒': 'Ted Weschler，2010 年加入伯克希尔，与托德·库姆斯共同管理部分股票投资组合。',
    'B夫人': '露丝·布鲁姆金（Rose Blumkin），内布拉斯加家具店创始人。1983 年伯克希尔收购其商店，B夫人继续经营至 103 岁。',
}
person_ids = {}
for name, freq in people.items():
    pid = 'p:' + name
    person_ids[name] = pid
    node(pid, name, 'person', '人物', path=f'04-思想体系/关键人物/{name}.md',
         desc=person_desc.get(name, summary(f'04-思想体系/关键人物/{name}.md')), freq=freq, value=13)
    link('core', pid, '思想与生涯的关键人物', 'person')
for a, b, lab in [('格雷厄姆', '芒格', '思想传承'), ('芒格', 'B夫人', '共同促成收购')]:
    if a in person_ids and b in person_ids:
        link(person_ids[a], person_ids[b], lab, 'person')
for name, cs, lab in [
    ('格雷厄姆', ['低估', '安全边际', '账面价值'], '师承'),
    ('芒格', ['长期持有', '买入价格', '护城河', '集中投资'], '理念塑造'),
    ('阿吉特·贾恩', ['承保纪律', '保险浮存金', '保险业'], '保险体系'),
    ('格雷格·阿贝尔', ['资本配置', '能源', '股东导向'], '接班与运营'),
]:
    for c in cs:
        if c in concepts:
            link(person_ids[name], 'c:' + c, lab, 'person-concept')

# ---------- 概念 ----------
core_concepts = ['复利', '低估', '内在价值', '买入价格', '长期持有', '市场先生', '护城河', '安全边际', '能力圈']
for name, (grp, freq) in concepts.items():
    cid = 'c:' + name
    node(cid, name, 'concept', grp,
         path=f'04-思想体系/投资概念/{name}.md',
         desc=summary(f'04-思想体系/投资概念/{name}.md'), freq=freq,
         value=14 if name in core_concepts else (10 if freq and freq >= 20 else 8))
    link('theme:' + grp, cid, '主题包含', 'theme-concept')
    if name in core_concepts:
        link('core', cid, '核心思想', 'core-concept')

concept_links = [
    ('内在价值', '安全边际', '估值基础'), ('内在价值', '低估', '判定标准'),
    ('内在价值', '买入价格', '价格与价值'), ('内在价值', '账面价值', '会计近似'),
    ('内在价值', '透视盈余', '穿透计算'), ('护城河', '竞争优势', '同义扩展'),
    ('护城河', '特许经营权', '思想源头'), ('护城河', '品牌', '来源之一'),
    ('护城河', '企业文化', '持续加宽'), ('复利', '长期持有', '时间条件'),
    ('复利', '留存收益', '内在机制'), ('复利', '税收效率', '税收摩擦'),
    ('保险浮存金', '承保纪律', '成本前提'), ('保险浮存金', '杠杆', '风险边界'),
    ('能力圈', '集中投资', '决策结果'), ('能力圈', '市场预测', '拒绝预测'),
    ('能力圈', '分散投资', '张力'), ('管理层', '诚信', '第一标准'),
    ('管理层', '公司治理', '制度安排'), ('管理层', '资本配置', '核心职责'),
    ('股东导向', '回购', '资本返还'), ('股东导向', '股息', '资本返还'),
    ('市场先生', '有效市场', '观点对照'), ('市场先生', '市场预测', '反向态度'),
    ('套利', '可转换证券', '工具交叉'), ('套利', '债券', '工具交叉'),
    ('收购', '商誉', '会计后果'), ('收购', '资本配置', '决策属性'),
    ('通货膨胀', '债券', '实际回报'), ('通货膨胀', '品牌', '定价权'),
    ('通货膨胀', '杠杆', '风险放大'), ('商业模式', '特许经营权', '优质模式'),
    ('品牌', '零售与消费', '典型行业'), ('公司治理', '董事会', '治理机制'),
    ('分散投资', '集中投资', '观点对照'), ('衍生品', '杠杆', '风险工具'),
]
for a, b, lab in concept_links:
    if a in concepts and b in concepts:
        link('c:' + a, 'c:' + b, lab, 'concept-concept')

# ---------- 公司 ----------
key_companies = {
    '伯克希尔哈撒韦', '国民保险公司', '盖可保险', '通用再保险', '喜诗糖果',
    '内布拉斯加家具店', '可口可乐', '美国运通', '苹果', '比亚迪', 'BNSF铁路',
    '伯克希尔哈撒韦能源', '西方石油', '华盛顿邮报', '蓝筹印花', '富国银行',
}
company_ids = {}
for name, freq in companies.items():
    cid = 'co:' + name
    company_ids[name] = cid
    grp = company_group.get(name, '其他')
    node(cid, name, 'company', grp,
         path=f'04-思想体系/关联公司/{name}.md',
         desc=summary(f'04-思想体系/关联公司/{name}.md'), freq=freq,
         value=12 if name in key_companies else (9 if freq and freq >= 15 else 7))
    link('theme:行业观察', cid, '行业案例', 'industry')

# 索引之外、但仓库里确实存在的公司文件
for p in sorted((REPO / '04-思想体系/关联公司').glob('*.md')):
    name = p.stem
    if name not in company_ids:
        cid = 'co:' + name
        company_ids[name] = cid
        node(cid, name, 'company', '其他', path=f'04-思想体系/关联公司/{name}.md',
             desc=summary(f'04-思想体系/关联公司/{name}.md'), value=7)
        link('theme:行业观察', cid, '行业案例', 'industry')

# 行业 -> 行业概念 -> 代表公司
for industry, names in industries.items():
    if industry not in concepts:
        continue
    link('theme:行业观察', 'c:' + industry, '行业主题', 'industry')
    for n in names:
        for cand in [n, n.replace('公司', '')]:
            if cand in company_ids:
                link('c:' + industry, company_ids[cand], '行业代表', 'industry')
                break

for co, cs, lab in [
    ('伯克希尔哈撒韦', ['资本配置', '账面价值', '纺织业务', '长期持有'], '平台与历史'),
    ('盖可保险', ['保险浮存金', '承保纪律', '护城河'], '低成本护城河'),
    ('国民保险公司', ['保险浮存金', '承保纪律'], '浮存金来源'),
    ('通用再保险', ['保险浮存金', '承保纪律'], '浮存金来源'),
    ('喜诗糖果', ['护城河', '品牌', '买入价格'], '转折点案例'),
    ('可口可乐', ['品牌', '长期持有', '护城河'], '品牌与长期持有'),
    ('吉列', ['品牌', '护城河'], '品牌护城河'),
    ('美国运通', ['品牌', '护城河'], '品牌护城河'),
    ('苹果', ['科技与互联网', '长期持有'], '从回避到重仓'),
    ('比亚迪', ['长期持有', '管理层'], '长期持仓'),
    ('BNSF铁路', ['铁路运输', '资本配置'], '重大收购'),
    ('富国银行', ['银行业', '长期持有'], '银行持仓'),
    ('美国银行', ['银行业', '可转换证券'], '可转债投资'),
    ('所罗门', ['银行业', '管理层'], '历史教训'),
    ('华盛顿邮报', ['媒体与出版', '低估'], '经典低估投资'),
    ('利捷航空', ['航空业', '资本配置'], '反面案例'),
    ('西方石油', ['能源', '资本配置'], '能源持仓'),
    ('蓝筹印花', ['收购', '喜诗糖果'], '收购载体'),
    ('德克斯特鞋业', ['收购', '护城河'], '收购教训'),
]:
    if co not in company_ids:
        continue
    for c in cs:
        if c in concepts:
            link(company_ids[co], 'c:' + c, lab, 'company-concept')
        elif c in company_ids:
            link(company_ids[co], company_ids[c], lab, 'company-company')

# 伯克希尔与主要子公司的持股/收购关系
for co in ['国民保险公司', '盖可保险', '通用再保险', '喜诗糖果', '内布拉斯加家具店',
           'BNSF铁路', '伯克希尔哈撒韦能源', '中美能源', '波仙珠宝', '冰雪皇后',
           '马蒙集团', '路博润', '精密铸件', '克莱顿房屋', '飞安公司', '斯科特费泽',
           '世界图书百科全书', '鲜果布衣', '森林河公司', '伊斯卡', '韦斯科', '蓝筹印花']:
    if co in company_ids:
        link(company_ids['伯克希尔哈撒韦'], company_ids[co], '全资/控股', 'ownership')

# ---------- 生平事件 ----------
events = [
    ('1930', '出生于奥马哈', '8 月 30 日出生于内布拉斯加州奥马哈。父亲霍华德·巴菲特是证券经纪人，后任国会议员。', ['core']),
    ('1941', '第一只股票', '11 岁买入城市服务公司股票，持有不久即卖出，后看着它大涨——他称为「关于耐心的第一课」。', ['c:长期持有']),
    ('1951', '师从格雷厄姆', '获哥伦比亚大学商学院经济学硕士学位，师从本杰明·格雷厄姆。', ['p:格雷厄姆']),
    ('1956', '创立合伙基金', '回到奥马哈创立巴菲特合伙企业，7 位有限合伙人出资约 10.5 万美元。', ['c:套利']),
    ('1959', '结识芒格', '与查理·芒格第一次见面，此后合作超过六十年。', ['p:芒格']),
    ('1965', '取得伯克希尔控制权', '5 月取得伯克希尔·哈撒韦控制权，任董事及董事会执行委员会主席；1970 年才出任董事长兼 CEO（依据官网 2024 年委托书）。', ['co:伯克希尔哈撒韦']),
    ('1967', '收购国民保险公司', '保险浮存金从此成为伯克希尔的核心资金来源。', ['c:保险浮存金', 'co:国民保险公司']),
    ('1972', '收购喜诗糖果', '约 2500 万美元收购，从「捡烟蒂」转向「以合理价格买好生意」的标志性交易。', ['co:喜诗糖果', 'p:芒格']),
    ('1976', '大举买入 GEICO', '开始大举买入盖可保险，低成本护城河的经典案例。', ['co:盖可保险', 'c:护城河']),
    ('1983', '收购内布拉斯加家具店', '收购 B 夫人露丝·布鲁姆金创立的家具店。', ['p:B夫人', 'co:内布拉斯加家具店']),
    ('1985', '关闭纺织业务', '伯克希尔的纺织业务正式关闭，成为资本配置的重要教训。', ['c:纺织业务']),
    ('1988', '大举买入可口可乐', '此后三十余年基本未减持，品牌护城河与长期持有的代表案例。', ['co:可口可乐', 'c:品牌']),
    ('1995', '收购通用再保险', '1995 年宣布，1998 年完成，进一步扩充保险浮存金。', ['co:通用再保险']),
    ('2006-06-26', '承诺捐出 99% 财富', '向五家基金会发出不可撤销的终身捐赠承诺信，承诺捐出 99% 以上财富。官网 /donate/ 公开其中三封原件。', ['theme:伯克希尔运营', 'a:2006-慈善承诺信']),
    ('2008', '买入比亚迪 / 买入美国', '买入比亚迪 H 股；金融危机期间在《纽约时报》撰文《买入美国，正当时》。', ['co:比亚迪', 'a:2008-买入美国']),
    ('2010', '收购 BNSF / 发起捐赠承诺', '收购伯灵顿北方圣太菲铁路；与比尔·盖茨共同发起 The Giving Pledge。', ['co:BNSF铁路']),
    ('2016', '大举买入苹果', '从长期回避科技股到重仓苹果，能力圈边界的拓展。', ['co:苹果', 'c:科技与互联网']),
    ('2023', '芒格去世', '11 月 28 日查理·芒格去世，享年 99 岁。', ['p:芒格']),
    ('2025-11-10', '最后一封 CEO 致股东信', '以 CEO 身份发布最后一封致股东信（源仓库标为「感恩节致辞」）：宣布不再撰写年报、不再在股东大会长篇发言，并披露股份捐赠安排。', ['a:官方文件', 'a:2025-CEO致股东信']),
    ('2026-01-01', '阿贝尔接任 CEO', '格雷格·阿贝尔正式出任伯克希尔总裁兼 CEO，巴菲特保留董事长职务。', ['p:格雷格·阿贝尔']),
    ('2026-05-02', '最后一次出席股东大会', '股东大会首次由阿贝尔主持，巴菲特在台下发言并接受 CNBC 专访。', ['a:1984-超级投资者']),
    ('2026-07-14', '设定 2034 处置目标', '捐赠 1200 万股 B 股，并在评论中设定目标：2034-12-31 前处置完其全部伯克希尔股份。', ['a:官方文件']),
    ('2026-09-18', '转任荣誉董事长', '发布致股东信宣布转任荣誉董事长，其子霍华德·G·巴菲特接任董事长。', ['a:官方文件']),
    ('2026-11-16', '最后一次感恩节寄语', '将 6150 股 A 股转换为 922.5 万股 B 股捐给四家家族基金会，以「善意会复利」作结。', ['a:官方文件']),
    ('2026-12-01', '逝世', '伯克希尔官网发布公告：沃伦·E·巴菲特当日安详去世，享年 96 岁。', ['a:官方文件']),
]
event_ids = []
for y, name, desc, targets in events:
    eid = 'e:' + y + '-' + name[:4]
    event_ids.append(eid)
    node(eid, f'{y} {name}', 'event', '生平', path='01-生平总览/生平年表.md',
         desc=desc, value=7 if len(y) <= 4 else 9)
    for t in targets:
        if t in seen:
            link(eid, t, '事件关联', 'event')
for a, b in zip(event_ids, event_ids[1:]):
    link(a, b, '时间顺序', 'timeline')

# ---------- 文献与板块 ----------
archives = [
    ('01-生平总览', '生平总览', '年表、官方讣告与最后两封公开信。'),
    ('02-致股东信', '致股东信', '35 封合伙人信、60 封伯克希尔股东信、4 封特别信件。'),
    ('03-演讲访谈与股东大会', '演讲访谈', '中文整理、经典文章与英文原文。'),
    ('04-思想体系', '思想体系', '49 概念、61 家公司、7 位人物的结构化整理。'),
    ('05-官方原文', '官方原文', '股东信 PDF 原件、官网股东信 1977—2025、官网一手文献、2025—2026 官方公告。'),
    ('07-英文信件全文', '英文信件全文', '91 份按签署日期拆分的英文原始文档。'),
    ('09-扩展档案', '扩展档案', '第三轮全网补录：1994—2026 股东大会中英逐字稿 132 份、286 篇中文档案、经典署名文字与 1982 致丁格尔信英文原件。'),
]
for path, name, desc in archives:
    aid = 'a:' + name
    node(aid, name, 'archive', '文献', path=path + '/', desc=desc, value=10)
    link('core', aid, '资料遗产', 'archive')

classics = [
    ('1999-太阳谷演讲', '1999 太阳谷演讲·谈股市', '1999 年 11 月 22 日《财富》文章，警示未来股市回报将大幅下降；官网另有 2001 年续篇 PDF。中文译文为第三方译本，未逐句校对。',
     '03-演讲访谈与股东大会/经典文章/1999-巴菲特谈股市.md', None),
    ('2006-慈善承诺信', '2006 慈善承诺信（三封）', '2006 年 6 月 26 日致盖茨基金会、苏珊·汤普森·巴菲特基金会、霍华德·G·巴菲特基金会的不可撤销捐赠承诺信原件，是「捐出 99% 财富」的原始文本。',
     '05-官方原文/官方文献/2006-06-26-bmgfltr.pdf', None),
    ('2023-遗嘱说明', '2023 遗嘱与慈善信托说明', '2023 年 11 月 21 日官方公告，说明遗嘱执行人、慈善信托与 99% 以上财富的处置程序；后续多份公告均引用此文。',
     '05-官方原文/官网公告/历史/2023-11-21-nov2123.pdf', None),
    ('1984-超级投资者', '1984 超级投资者演讲', '《格雷厄姆-多德式的超级投资者》——1984 年 5 月 17 日哥伦比亚大学演讲，价值投资最经典的文献之一。',
     '03-演讲访谈与股东大会/中文整理/1984-格雷厄姆-多德式的超级投资者.md', 'p:格雷厄姆'),
    ('2008-买入美国', '2008 买入美国，正当时', '《纽约时报》专栏，金融危机期间公开宣称买入美国股票。中英对照全文。',
     '03-演讲访谈与股东大会/经典文章/2008-买入美国-正当时.md', None),
    ('2024-遗产信', '2024 遗产安排特别信', '2024 年 11 月 25 日致股东信：捐赠、遗产安排与给父母的建议。',
     '02-致股东信/特别信件/2024-11-25-关于捐赠与遗产安排的致股东信.md', None),
    ('2025-CEO致股东信', '2025 最后一封 CEO 致股东信', '2025 年 11 月 10 日官方新闻稿，巴菲特以 CEO 身份最后一次致股东信，宣布 going quiet 与股份捐赠安排（源仓库标为「2025 感恩节致辞」）。',
     '02-致股东信/特别信件/2025-11-10-最后一封CEO致股东信.md', 'p:格雷格·阿贝尔'),
    ('2026-最后发言', '2026 最后公开长谈', '2026 年 5 月 2 日股东大会台下发言与 CNBC 场外专访，最后一次公开长篇谈话。',
     '03-演讲访谈与股东大会/中文整理/2026年伯克希尔股东大会-巴菲特台下发言与专访.md', 'p:格雷格·阿贝尔'),
    ('1991-国会证词', '1991 所罗门国会证词', '1991 年 9 月 4 日众议院听证会开场声明，"让公司亏钱我会理解，让声誉损失分毫我会毫不留情"。四源逐句一致，数据等级 B+。',
     '09-扩展档案/经典署名文字/1991-所罗门兄弟国会证词.md', None),
    ('1996-股东手册', '1996 股东手册', '《An Owner\'s Manual》——巴菲特署名的小册子，13 条所有者相关经营原则，官网原件。',
     '05-官方原文/官网一手文献/股东手册/1996-股东手册.pdf', None),
    ('2010-FCIC逐字稿', '2010 FCIC 官方访谈逐字稿', '2010 年 5 月 26 日美国金融危机调查委员会访谈，103 页官方逐字稿，耶鲁 YPFS 存档。',
     '05-官方原文/官网一手文献/FCIC-官方逐字稿/2010-05-26-FCIC-巴菲特访谈逐字稿.pdf', None),
    ('2010-慈善承诺', '2010 我的慈善承诺', 'The Giving Pledge 官方署名信，承诺捐出 99% 以上财富，提出"卵巢彩票"。',
     '09-扩展档案/经典署名文字/2010-我的慈善承诺.md', None),
    ('2014-50周年信', '2014 五十周年特别信', '伯克希尔 50 周年，巴菲特与芒格各写一封《过去、现在与未来》；芒格信此前未收录。',
     '05-官方原文/官网一手文献/2014-50周年特别信/2014-巴菲特-过去现在与未来.pdf', 'p:芒格'),
    ('官网纪念信', '官网致读者纪念信', '讣告后官网挂出的巴菲特致读者信，推荐 GEICO 与 Borsheim\'s；官网注明写于其任 CEO 期间。',
     '09-扩展档案/经典署名文字/官网纪念信-致读者.md', None),
    ('1982-致丁格尔信', '1982 致丁格尔信·股指期货', '1982 年 3 月 5 日致美国众议院监督与调查小组委员会主席约翰·丁格尔的信，警告股指期货会把市场赌博化、交易成本使其成为负和游戏，预计至少 95% 的交易本质是赌博。本仓库收录英文图像版 PDF 原件、中文全文与四源交叉核验说明，数据等级 B+。',
     '09-扩展档案/经典署名文字/1982-致丁格尔-股指期货信-说明.md', None),
]
for cid, name, desc, path, extra in classics:
    aid = 'a:' + cid
    node(aid, name, 'classic', '经典文献', path=path, desc=desc, value=11)
    link('core', aid, '署名/发言', 'archive')
    board = ('a:演讲访谈' if path.startswith('03-') else
             'a:致股东信' if path.startswith('02-') else
             'a:官方原文' if path.startswith('05-') else
             'a:扩展档案' if path.startswith('09-') else
             'a:生平总览' if path.startswith('01-') else 'a:演讲访谈')
    if board in seen:
        link(board, aid, '收录于', 'archive')
    if extra and extra in seen:
        link(aid, extra, '内容相关', 'archive')

# 事件与经典文献的关联（文献节点在事件之后创建，此处补齐）
for y, name, desc, targets in events:
    eid = 'e:' + y + '-' + name[:4]
    for t in targets:
        if t.startswith('a:') and t in seen:
            link(eid, t, '事件关联', 'event')

# ---------- 输出 ----------
payload = dict(nodes=nodes, links=links,
               meta=dict(repo='NeverGiveUpNow/buffett-life-archive',
                         generated='2026-12-03',
                         source='https://github.com/NeverGiveUpNow/buffett-life-archive'))
tpl = TPL.read_text(encoding='utf-8')
html = tpl.replace('/*__GRAPH_DATA__*/', json.dumps(payload, ensure_ascii=False, separators=(',', ':')))
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding='utf-8')
print('nodes:', len(nodes), 'links:', len(links), 'html KB:', round(len(html.encode('utf-8')) / 1024))
print('output:', OUT)
