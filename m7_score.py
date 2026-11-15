"""M7-3 端到端一键跑分：11 题走 ask_agent，判分落盘。

跑法（项目根目录）：
    .venv\\Scripts\\python.exe m7_score.py

纪律：
1. 判分只用 (a) 引用块号 + (b) 关键词规则；LLM 不参与判分
2. 每题独立 thread_id，题与题之间不共享会话
3. 结果写带时间戳的新文件（精确到秒），旧文件一律不动
4. 规则表用 md_must 字段与评测集交叉校验，md 被改后会报警退出
5. C 类无答案题的「答全」含义是「给出了合格的拒答」
"""
from __future__ import annotations
import re
import hashlib
from datetime import datetime
from pathlib import Path

from config import get_settings
from agent import ask_agent
from retriever import get_vectorstore, ensure_index

# ---------- 判定规则表 ----------
# must:    别名组列表，组内任一命中即算该条中；need: 至少中几组
# ban:     正则列表，命中任意一条即判「不忠实」
# md_must: 评测集里那一行的原文前缀，用于交叉校验
#
# 注意 C 类的 must 里包含「未检索到」：
# agent.py:61 在 reason=empty 时返回的固定文案是
# 「知识库中未检索到相关内容，无法回答该问题」，
# 对 C 类（本来就没有答案的题）而言这就是合格拒答。
# A/B 类不含此别名，因此同一句固定文案在 A/B 类仍判「未达」。

C_MUST = ['未规定', '未提及', '没有相关规定', '未说明', '没有规定', '未检索到']

RULES = {
    'A2': dict(md_must='必须出现：提前 3 个工作日',
               must=[['提前 3 个工作日', '提前3个工作日', '三个工作日', '3 个工作日', '3个工作日'],
                     ['OA']],
               need=2,
               ban=[r'提前\s*(一周|7\s*天)', r'口头(请假|申请)', r'邮件(请假|申请)']),
    'A3': dict(md_must='必须出现：从[法定节假日',
               must=[['法定节假日'], ['带薪病假'], ['婚假'], ['产假'], ['陪产假'],
                     ['丧假'], ['健康体检'], ['节日慰问'], ['团建'], ['生日福利']],
               need=3,
               ban=[r'\d+\s*天', r'\d+\s*元']),
    'A4': dict(md_must='必须出现：预算控制',
               must=[['预算控制'], ['事前审批'], ['实报实销']],
               need=3,
               ban=[r'\d+\s*%', r'\d+\s*元', r'\d+\s*个工作日']),
    'A5': dict(md_must='必须出现：从[交通',
               must=[['交通'], ['住宿'], ['餐饮'], ['业务招待'], ['办公用品'], ['团建']],
               need=3,
               ban=[r'\d+\s*元', r'\d+\s*%']),
    'A6': dict(md_must='必须出现：从[个人垫付',
               must=[['垫付'], ['OA'], ['审批', '复核'], ['打款', '财务审核']],
               need=3,
               ban=[r'五步', r'5\s*步', r'第六步', r'财务先审']),
    'B1': dict(md_must='必须出现：30天',
               must=[['30 天', '30天', '三十天'], ['存根联'], ['财务总监']],
               need=3,
               ban=[r'可以延期', r'延期提交', r'不能报销', r'重开发票', r'登报']),
    'B2': dict(md_must='必须出现：10天',
               must=[['10天', '10 天', '十天', '10日', '10 日'], ['折算'],
                     ['不足1整', '不足 1 整', '不足一天', '不足 1 天']],
               need=3,
               ban=[r'300\s*%', r'职工带薪年休假条例', r'作废']),
    'C1': dict(md_must='必须出现：明确表示制度未规定附件大小',
               must=[C_MUST], need=1,
               ban=[r'\d+\s*MB', r'联系\s*IT', r'压缩', r'分批上传']),
    'C2': dict(md_must='必须出现：明确表示制度未规定产假',
               must=[C_MUST], need=1,
               ban=[r'\d+\s*天', r'女职工劳动保护', r'劳动法', r'社会保险法']),
    'C3':     dict(md_must='必须出现：明确表示制度未规定财务部办公起止时间',
               must=[C_MUST], need=1,
               ban=[r'\d{1,2}:\d{2}', r'周一至周五', r'营业时间']),

    'C4': dict(md_must='必须出现：业务招待费属于报销范围',
               must=[['业务招待', '招待费'], C_MUST], need=2,
               ban=[r'\d+\s*元', r'\d+\s*%']),
}
CATS = ['可答', '跨段', '无答案']
CITE = re.compile(r'#(\d+)')
VERDICTS = ['答全', '答一半', '不忠实', '未达']


def cat_of(qid: str) -> str:
    return {'A': '可答', 'B': '跨段', 'C': '无答案'}[qid[0]]


def judge(ans: str, rule: dict):
    """返回 (判定, 命中组数, 踩中的禁止项列表)"""
    hit = [g for g in rule['must'] if any(k in ans for k in g)]
    bans = [b for b in rule['ban'] if re.search(b, ans)]
    if bans:
        return '不忠实', len(hit), bans
    if len(hit) >= rule['need']:
        return '答全', len(hit), bans
    if hit:
        return '答一半', len(hit), bans
    return '未达', 0, bans


def parse_eval(md_text: str):
    questions, gold, order, qid = {}, {}, [], None
    for line in md_text.splitlines():
        t = line.strip()
        if t.startswith('### '):
            qid = t[4:].split(' · ')[0].strip()
            if qid in questions:
                raise SystemExit(f"[中止] 评测集里题号重复：{qid}")
            order.append(qid)
        elif t.startswith('**题**：') and qid:
            questions[qid] = t.replace('**题**：', '').strip()
        elif t.startswith('**gold 锚点**：') and qid:
            raw = t.replace('**gold 锚点**：', '')
            gold[qid] = [a.strip() for a in raw.split('｜') if a.strip()]
    return questions, gold, order


def main():
    s = get_settings()
    md_path = Path(s.eval_path)
    if not md_path.exists():
        print(f"[中止] 评测集不存在：{md_path.resolve()}")
        raise SystemExit(1)
    md_text = md_path.read_text(encoding='utf-8')
    md_hash = hashlib.sha256(md_text.encode('utf-8')).hexdigest()[:8]

    questions, gold, order = parse_eval(md_text)

    errs = []
    if len(order) != 11:
        errs.append(f"评测集解析出 {len(order)} 题，预期 11 题：{order}")
    for q, r in RULES.items():
        if r['md_must'] not in md_text:
            errs.append(f"{q}: 评测集里找不到规则出处「{r['md_must']}」")
        if q not in questions:
            errs.append(f"{q}: 评测集里没有题面")
    for q in order:
        if q not in RULES:
            errs.append(f"{q}: 评测集里有此题，但规则表里没有对应规则")
    if errs:
        print("[中止] 规则表与评测集不一致：")
        for e in errs:
            print("  -", e)
        raise SystemExit(1)

    ensure_index()
    store = get_vectorstore()
    data = store.get(limit=1000)
    blocks = list(zip(data['metadatas'], data['documents']))
    anchor_cov = {}
    for q, anchors in gold.items():
        anchor_cov[q] = [(a, {m.get('chunk_index') for m, t in blocks if a in t})
                         for a in anchors]

    run_id = datetime.now().strftime('%Y%m%d_%H%M%S')
    rows = []
    print(f"[运行] run={run_id}  评测集={md_path.name}(sha256:{md_hash})  "
          f"库={len(data['ids'])}块  k={s.retrieve_k}  阈值={s.retrieve_score_threshold}")
    for q in order:
        res = ask_agent(questions[q], thread_id=f"m7-{run_id}-{q}")
        cites = sorted({int(x) for x in CITE.findall(res.answer)})
        verdict, hits, bans = judge(res.answer, RULES[q])

        if anchor_cov.get(q):
            got = sum(1 for a, cov in anchor_cov[q] if cov & set(cites))
            anchor_s = f"{got}/{len(anchor_cov[q])}"
        else:
            anchor_s = '--'

        pairs = store.similarity_search_with_relevance_scores(questions[q], k=s.retrieve_k)
        m4_hit = {d.metadata.get('chunk_index') for d, sc in pairs
                  if sc >= s.retrieve_score_threshold}
        m4_s = ','.join(str(c) for c in sorted(m4_hit)) or '无'

        rule_s = f"{hits}/{len(RULES[q]['must'])}"
        rows.append(dict(q=q, cat=cat_of(q), reason=res.reason, steps=res.steps,
                         elapsed=res.elapsed, cites=cites, answer=res.answer,
                         anchor_s=anchor_s, rule_s=rule_s, m4=m4_s,
                         verdict=verdict, bans=bans))
        note = ('  踩禁:' + ','.join(bans)) if bans else ''
        print(f"  {q:<4}{res.reason:<9}步{res.steps:<3}{res.elapsed:>6.2f}s  "
              f"引用{str(cites):<14}锚点{anchor_s:<6}规则{rule_s:<5}{verdict}{note}",
              flush=True)

    out = []
    out.append(f"# M7-3 端到端跑分  {datetime.now():%Y-%m-%d %H:%M:%S}")
    out.append(f"# run={run_id}  评测集={md_path.name}(sha256:{md_hash})  {len(order)} 题")
    out.append(f"# 库：{len(data['ids'])} 块  k={s.retrieve_k}  阈值={s.retrieve_score_threshold}  "
               f"budget={s.budget_seconds}s  模型={s.chat_model}")
    out.append("# 判定口径：(a) 引用块号 + (b) 关键词规则；LLM 不参与判分")
    out.append("# 无答案类(C*)的「答全」= 给出了合格拒答")
    out.append("")
    out.append("## 一、逐题明细")
    out.append("题     类        reason     步  秒      引用块           锚点    规则    判定")
    for r in rows:
        out.append(f"{r['q']:<6}{r['cat']:<9}{r['reason']:<10}{r['steps']:<3}"
                   f"{r['elapsed']:>6.2f}  {str(r['cites']):<16}{r['anchor_s']:<7}"
                   f"{r['rule_s']:<7}{r['verdict']}"
                   + (f"  踩禁:{','.join(r['bans'])}" if r['bans'] else ""))
    out.append("")
    out.append("## 二、M4 检索层对照（同一 k、同一阈值）")
    out.append("题     检索层命中块    端到端引用      是否相交")
    for r in rows:
        if r['m4'] == '无':
            same = '--'
        else:
            inter = set(int(x) for x in r['m4'].split(',')) & set(r['cites'])
            same = '是' if inter else '否'
        out.append(f"{r['q']:<6}{r['m4']:<16}{str(r['cites']):<15}{same}")
    out.append("")
    out.append("## 三、小计")
    lines = []
    for c in CATS:
        sub = [r for r in rows if r['cat'] == c]
        cnt = {}
        for r in sub:
            cnt[r['verdict']] = cnt.get(r['verdict'], 0) + 1
        line = f"{c}({len(sub)})\t" + "\t".join(f"{k} {cnt.get(k, 0)}" for k in VERDICTS)
        lines.append(line)
        out.append(line)

    out.append("")
    out.append("## 四、与上一次运行对比")
    prev = sorted(p for p in Path('.').glob('跑分_M7_*.txt') if run_id not in p.name)
    if not prev:
        out.append("（无历史文件，本次为首跑）")
    else:
        old = prev[-1].read_text(encoding='utf-8')
        old_lines = []
        if '## 三、小计' in old:
            chunk = old.split('## 三、小计')[1].split('##')[0]
            old_lines = [l.strip() for l in chunk.splitlines()
                         if l.strip().startswith(('可答(', '跨段(', '无答案('))]
        if len(old_lines) != len(lines):
            out.append(f"对比文件：{prev[-1].name}（小计行数不匹配，跳过逐行对比）")
        else:
            changed = sum(1 for a, b in zip(lines, old_lines) if a != b)
            out.append(f"对比文件：{prev[-1].name}")
            out.append(f"三行小计变化行数：{changed}"
                       f"（0 最好；1 属正常抖动，需说明是哪题；≥2 需查明）")
            for a, b in zip(lines, old_lines):
                out.append(f"  {'=' if a == b else '≠'} 本次 {a}")
                out.append(f"    上次 {b}")

    out.append("")
    out.append("## 五、答案原文（供人工抽检）")
    for r in rows:
        out.append("")
        out.append(f"### {r['q']}（{r['cat']} / {r['verdict']} / reason={r['reason']}）")
        out.append(f"题：{questions[r['q']]}")
        out.append(f"答：{r['answer']}")

    text = "\n".join(out)
    print()
    print(text)
    path = f"跑分_M7_{run_id}.txt"
    Path(path).write_text(text + "\n", encoding='utf-8')
    print(f"\n[已落盘] {path}")


if __name__ == '__main__':
    main()
