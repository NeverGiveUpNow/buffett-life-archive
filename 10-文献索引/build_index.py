# -*- coding: utf-8 -*-
"""从仓库真实文件清单生成可筛选的文献索引页（单文件、离线可用）。

用法：python build_index.py
数据源：git ls-files（回退为遍历目录）。分类、语言、年份均按路径/文件名自动推断，
不做正文内容判断；口径见 10-文献索引/README.md。
"""
import json
import re
import subprocess
from datetime import date
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
OUT = HERE / 'index.html'
TPL = HERE / 'index-template.html'
SELF_DIR = '10-文献索引'
REPO_URL = 'https://github.com/NeverGiveUpNow/buffett-life-archive'

# 顺序敏感：先匹配更具体的路径
RULES = [
    ('02-致股东信/合伙人时期-1956-1970', '合伙人信（中文）'),
    ('02-致股东信/伯克希尔时期-1965-2024', '年度股东信（中文）'),
    ('02-致股东信/特别信件', '特别信件'),
    ('03-演讲访谈与股东大会/中文整理', '演讲访谈（中文）'),
    ('03-演讲访谈与股东大会/经典文章', '经典文章'),
    ('03-演讲访谈与股东大会/英文原文', '演讲访谈（英文）'),
    ('04-思想体系/投资概念', '投资概念'),
    ('04-思想体系/关联公司', '关联公司'),
    ('04-思想体系/关键人物', '关键人物'),
    ('04-思想体系/索引', '思想体系索引'),
    ('05-官方原文/官网股东信-1977-2025', '官网股东信原件'),
    ('05-官方原文/官网公告', '官网公告'),
    ('05-官方原文/官网一手文献', '官网一手文献'),
    ('05-官方原文/官方文献', '官方文献 PDF'),
    ('05-官方原文/英文文本', '官方文件英文文本'),
    ('05-官方原文/股东信PDF/中文', '股东信 PDF（中文）'),
    ('05-官方原文/股东信PDF/英文', '股东信 PDF（英文）'),
    ('05-官方原文/股东信PDF/单篇', '股东信 PDF（单篇）'),
    ('05-官方原文/合集', '合集'),
    ('06-延伸阅读', '延伸阅读'),
    ('07-英文信件全文/letters-en-md', '英文信件全文'),
    ('07-英文信件全文/非巴菲特文档', '非巴菲特文档'),
    ('08-知识图谱', '知识图谱'),
    ('09-扩展档案/股东大会逐字稿-1994-2026/中文', '股东大会逐字稿（中文）'),
    ('09-扩展档案/股东大会逐字稿-1994-2026/英文', '股东大会逐字稿（英文）'),
    ('09-扩展档案/巴菲特知识库-中文档案/访谈与文章', '知识库·访谈与文章'),
    ('09-扩展档案/巴菲特知识库-中文档案/致股东信-对照译本', '知识库·股东信译本'),
    ('09-扩展档案/巴菲特知识库-中文档案/致合伙人信-细分版本', '知识库·合伙人信'),
    ('09-扩展档案/巴菲特知识库-中文档案/股东大会-年度整理', '知识库·股东大会整理'),
    ('09-扩展档案/经典署名文字', '经典署名文字'),
]
BOARD_DEFAULT = {
    '01-生平总览': '生平与年表',
    '02-致股东信': '致股东信',
    '03-演讲访谈与股东大会': '演讲访谈索引',
    '04-思想体系': '思想体系索引',
    '05-官方原文': '官方文件',
    '06-延伸阅读': '延伸阅读',
    '07-英文信件全文': '英文信件索引',
    '08-知识图谱': '知识图谱',
    '09-扩展档案': '扩展档案索引',
    '10-文献索引': '文献索引工具',
}


def list_files():
    try:
        out = subprocess.check_output(
            ['git', '-c', 'core.quotePath=false', 'ls-files'],
            cwd=str(REPO), text=True, encoding='utf-8')
        files = [x.strip() for x in out.splitlines() if x.strip()]
    except Exception:
        files = []
        for p in sorted(REPO.rglob('*')):
            if p.is_file() and '.git' not in p.parts:
                rel = p.relative_to(REPO).as_posix()
                if not rel.startswith(SELF_DIR + '/'):
                    files.append(rel)
    return [f for f in files if not f.startswith(SELF_DIR + '/') and not f.startswith('.git/')]


def classify(p):
    base = p.rsplit('/', 1)[-1]
    if base in ('README.md', 'INDEX.md', 'README.zh-CN.md', '索引.md', 'SOURCES.md',
                'catalog.json', '来源核查清单.md', '数据准确性核查报告.md'):
        return '索引与核查文档'
    for prefix, cat in RULES:
        if p.startswith(prefix + '/') or p == prefix:
            return cat
    board = p.split('/')[0] if '/' in p else ''
    if board == '01-生平总览':
        return '生平与年表'
    if board == '09-扩展档案':
        return '来源核查与索引'
    if board in BOARD_DEFAULT:
        return BOARD_DEFAULT[board]
    return '其他'


def language(p):
    """按目录与文件名推断语言；无法可靠判断时返回未标注。"""
    if '/中文/' in p and '/股东信PDF/中文/' in p:
        return '中文'
    if '巴菲特知识库-中文档案' in p or '逐字稿-1994-2026/中文/' in p:
        return '中文'
    if '中文版' in p or '股东信中文' in p or '中文.pdf' in p:
        return '中文'
    if '逐字稿-1994-2026/英文/' in p or 'letters-en-md' in p or '非巴菲特文档' in p:
        return '英文'
    if '英文原文' in p or '英文文本' in p or '英文原件' in p or '股东英文' in p:
        return '英文'
    if '官网股东信-1977-2025' in p:
        return '英文' if not p.endswith('README.md') else '中文'
    if '官网公告/' in p or '官方文献/' in p:
        return '英文' if not p.endswith('.md') else '中文'
    if '官网一手文献/' in p:
        if p.endswith('README.md'):
            return '中文'
        return '英文' if p.endswith(('.pdf', '.txt')) else '未标注'
    if p.startswith('05-官方原文/股东信PDF/中文/'):
        return '中文'
    if p.startswith('05-官方原文/股东信PDF/英文/'):
        return '英文'
    if p.startswith('07-英文信件全文/'):
        return '英文' if p.endswith(('.md', '.json')) and 'zh-CN' not in p else '中文'
    if p.endswith('.md'):
        return '中文'
    return '未标注'


def source_level(p):
    if p.startswith('05-官方原文/官网'):
        return '官网一手原件'
    if p.startswith('05-官方原文/'):
        return '官方文件 / PDF 合集'
    if p.startswith('07-英文信件全文/'):
        return '英文原始文档'
    if p.startswith('09-扩展档案/'):
        return '第三方扩展档案'
    if p.startswith(('02-致股东信/', '03-演讲访谈与股东大会/')):
        return '中文整理 / 译文'
    if p.startswith('04-思想体系/'):
        return '结构化整理'
    if p.startswith('06-延伸阅读/'):
        return '延伸阅读'
    return '项目文档'


def year_of(name):
    m = re.search(r'(19[5-9]\d|20[0-2]\d)', name)
    return int(m.group(1)) if m else None


def build():
    files = list_files()
    items = []
    missing = []
    for p in files:
        fp = REPO / p
        if not fp.is_file():
            missing.append(p)
            continue
        name = fp.name
        stem = name.rsplit('.', 1)[0] if '.' in name else name
        ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
        items.append(dict(
            p=p, n=stem, b=p.split('/')[0] if '/' in p else '00-项目文档',
            c=classify(p), t=ext.upper() or '—', y=year_of(stem),
            l=language(p), s=source_level(p), sz=round(fp.stat().st_size / 1024),
            u=quote('../' + p, safe='/'),
            g=REPO_URL + '/blob/main/' + quote(p, safe='/'),
        ))
    if missing:
        raise SystemExit('清单中有不存在的文件：' + repr(missing[:10]))
    try:
        commit = subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'],
                                        cwd=str(REPO), text=True).strip()
    except Exception:
        commit = ''
    meta = dict(total=len(items), generated=date.today().isoformat(),
                repo='NeverGiveUpNow/buffett-life-archive', commit=commit,
                repo_url=REPO_URL)
    tpl = TPL.read_text(encoding='utf-8')
    html = (tpl.replace('/*__DATA__*/[]', json.dumps(items, ensure_ascii=False, separators=(',', ':')))
               .replace('/*__META__*/{}', json.dumps(meta, ensure_ascii=False, separators=(',', ':'))))
    OUT.write_text(html, encoding='utf-8')
    print('files:', len(items), '| html KB:', round(len(html.encode('utf-8')) / 1024),
          '| categories:', len({x['c'] for x in items}),
          '| with year:', sum(1 for x in items if x['y']),
          '| commit:', commit)
    return items


if __name__ == '__main__':
    build()
