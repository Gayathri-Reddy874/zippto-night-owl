"""Builds outputs/Zippto_Report.pdf (page 1 = CFO memo)."""
import pandas as pd, re
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
NAVY, ACCENT = colors.HexColor('#1E2A4A'), colors.HexColor('#5B4BD6')
ZEBRA, LINE, TINT = colors.HexColor('#F6F6FB'), colors.HexColor('#DCDCEA'), colors.HexColor('#EEECFC')
S = getSampleStyleSheet(); H, B, C = S['Heading2'], S['BodyText'], S['Code']
B.fontName, B.fontSize, B.leading, B.spaceAfter, B.textColor = 'Helvetica', 9.5, 13.5, 5, colors.HexColor('#222533')
H.fontName, H.fontSize, H.leading, H.textColor, H.spaceBefore, H.spaceAfter = 'Helvetica-Bold', 13, 16, ACCENT, 10, 7
H.keepWithNext = 1
S['Title'].fontName, S['Title'].fontSize, S['Title'].leading, S['Title'].textColor, S['Title'].alignment = 'Helvetica-Bold', 18, 22, NAVY, 0
C.fontSize, C.leading, C.leftIndent, C.backColor, C.borderPadding, C.spaceBefore, C.spaceAfter = 7, 9, 6, ZEBRA, 5, 4, 14
WIDTH = A4[0] - 88
def P(t, s=B): return Paragraph(t, s)
def T(rows, w=None):
    n = len(rows[0])
    if w is None: w = [WIDTH/n]*n
    else: w = [x*WIDTH/sum(w) for x in w]
    size = 7.2 if n > 8 else 8.3
    base = B.clone('cell', fontSize=size, leading=size+2.6, spaceAfter=0)
    head = base.clone('head', fontName='Helvetica-Bold', textColor=colors.white)
    num = base.clone('num', alignment=2)
    def cell(x, i):
        x = str(x)
        if i == 0: return P(x, head)
        return P(x, num if re.fullmatch(r'(&lt;)?[-+]?(Rs )?[\d,.]+%?', x.replace('-Rs ','-').replace('+Rs ','+')) else base)
    t = Table([[cell(x, i) for x in r] for i, r in enumerate(rows)], colWidths=w, repeatRows=1, spaceBefore=4, spaceAfter=10)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY), ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,ZEBRA]),
        ('LINEBELOW',(0,0),(-1,-1),.5,LINE), ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
        ('TOPPADDING',(0,0),(-1,-1),3.5), ('BOTTOMPADDING',(0,0),(-1,-1),3.5),
        ('LEFTPADDING',(0,0),(-1,-1),4), ('RIGHTPADDING',(0,0),(-1,-1),4)]))
    return t
def callout(t):
    box = Table([[P(t)]], colWidths=[WIDTH], spaceBefore=6, spaceAfter=6)
    box.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),TINT), ('LINEBEFORE',(0,0),(0,-1),4,ACCENT),
        ('LEFTPADDING',(0,0),(-1,-1),12), ('TOPPADDING',(0,0),(-1,-1),9), ('BOTTOMPADDING',(0,0),(-1,-1),6)]))
    return box
def footer(canvas, doc):
    canvas.setFillColor(colors.grey); canvas.setFont('Helvetica', 7.5)
    canvas.drawString(44, 24, 'Zippto Night Owl: late-night delivery analysis')
    canvas.drawRightString(A4[0]-44, 24, f'Page {doc.page}')
    canvas.setFillColor(ACCENT); canvas.rect(0, A4[1]-7, A4[0], 7, fill=1, stroke=0)

memo = [P('CFO memo: late-night delivery (28 Sep to 22 Nov 2026)', S['Title']),
 callout('<b>Decision:</b> (1) End free night delivery now and charge the Rs 25 fee to everyone. (2) Pause night delivery in Gurugram and Hyderabad. (3) Keep Bengaluru and Mumbai for 8 more weeks on trial, with a target of at least 37 orders per night store per night.'),
 P('Evidence', H),
 P('<b>1. Nights lose money.</b> Night orders make -Rs 21.52 each against +Rs 97.17 by day, about -Rs 6.3 lakh in 8 weeks. Each night order contributes Rs 48.71 before store cost but carries Rs 70.23 of store cost. Night stores averaged 32.7 orders a night.'),
 P('<b>2. Free delivery buys unprofitable frequency.</b> Night orders per user rose 14.9% (95% CI about 10% to 19%), but night conversion did not move (+0.35 points, p = 0.38). Contribution per night order before store cost fell from Rs 61.99 to Rs 37.26, and total contribution per user fell Rs 7.47 (95% CI -13.77 to -1.16).'),
 P('<b>3. The habit effect faded.</b> The weekly lift fell from 36.6% in week 1 to 0% in week 8. Night orders overall drifted from 3,946 to 3,538 a week.'),
 P('City view', H),
 T([['City','Night margin/order, actual','Scenario: all users pay the fee'],['Bengaluru','-Rs 1.77','+Rs 7.6'],['Mumbai','-Rs 9.41','-Rs 1.1'],['Gurugram','-Rs 50.65','-Rs 46.4'],['Hyderabad','-Rs 52.14','-Rs 43.3']]),
 P('The scenario scales the control group to all users. It is an estimate, not a measured result.'),
 P('Risks and what to watch', H),
 P('Removing a free perk may hurt more than never offering it: the control group never had it. Closing two cities may lose some daytime loyalty, which this test cannot measure. Night customers repeat often (85.7% ordered twice or more), so some will complain. Refunds are not in the headline margin; deducting them moves night to -Rs 34.44. Eight weeks is short. Review weekly: night orders per store, margin per night order, and day orders of former night users.'),
 PageBreak()]

# data quality
r = [['Issue','Rows affected','Fix','Before → after (rows)'],
 ['Duplicate (order_id, status) rows; copies differ in city spelling or time zone, so exact-match dedup finds none','3,702 extra (3,477 delivered, 123 refund, 102 cancelled)','Keep one per order_id + status','340,249 → 336,547'],
 ['Test orders (is_test, Rs 1, customer C_TEST_QA)','917 raw; 900 after dedup','Removed','336,547 → 335,647'],
 ['City spellings (Bombay, BLR, Gurgaon, Hyd, case, spaces)','102,359','Mapped to 4 names','13 spellings → 4'],
 ['legacy_pos stamped in UTC, app in IST','102,224 (17,710 would flip night/day)','Added 5h30m to UTC rows','Mixed → all IST'],
 ['Refunds as negative rows with order_id suffix -R','10,128 raw; 10,005 clean','Strip -R, join to original order, take its date and night flag','0 orphan refunds'],
 ['Cancelled orders','8,661 cancelled (10,005 refund rows are netted, not counted as orders)','Excluded','335,647 rows - 8,661 - 10,005 = 316,981 delivered orders']]
DASHBOARD_URL = 'https://zippto-night-owl-bczdwz898fwmzwouatuvmk.streamlit.app/'
REPO_URL = 'https://github.com/Gayathri-Reddy874/zippto-night-owl'
links = [P(f'{n}: <link href="{u}" color="blue">{u}</link>') for n, u in [('Live dashboard', DASHBOARD_URL), ('Code and SQL', REPO_URL)] if u]
story = memo + links + [P('1. Data quality', H), T(r,[170,100,125,110])]
story += [P('2. Unit economics', H), P('Net revenue = 22% × (GMV - discount) + delivery fee. Margin = net revenue - rider cost (by IST hour) - Rs 7 packaging - night store cost. Night store cost = Rs 2,300 × 16 night-enabled stores × 56 nights, including empty store-nights. Refunds are left out of the headline because the cost sheet formula does not include them; the sensitivity column deducts the full refunded amount. <b>Night orders are not margin-positive.</b>')]
res = open('outputs/results.md').read()
def md(title):
    block = re.search(r'## '+re.escape(title)+r'.*?\n\n((?:\|.*\n)+)', res).group(1).strip().split('\n')
    rows = [[x.strip() for x in l.strip('|').split('|')] for i,l in enumerate(block) if i!=1]
    for r in rows[1:]:
        for j, name in enumerate(rows[0]):
            if name == 'p' and float(r[j]) < 0.001: r[j] = '&lt;0.001'
            if r[j] == '-0': r[j] = '0.0000'
    names = {'band':'Start hour','city':'City','orders':'Orders','gmv':'GMV','discount':'Discount','net_revenue':'Net rev.','rider':'Rider',
        'packaging':'Pack','store':'Store','margin':'Margin','margin_if_refunds_deducted':'Margin after refunds','metric':'Metric',
        'control':'Control','free':'Free','diff':'Diff.','ci_low':'CI low','ci_high':'CI high','lift_pct':'Lift %','p':'p-value'}
    rows[0] = [names.get(x, x) for x in rows[0]]
    return rows
story += [T(md('Margin per order by hour band (start hour)')), PageBreak(), P('Margin per order by city and hour band (since launch, Rs)', H), T(md('Margin per order by hour band and city'), [.8,1.5,1,1,1,1,.8,.7,.9,.9,1.2])]

ans = ['316,981','1 Bengaluru Rs 32,123,771.74; 2 Mumbai Rs 29,164,027.49; 3 Gurugram Rs 17,017,372.66; 4 Hyderabad Rs 16,815,852.52','16.89%','Night Rs 475.08; day Rs 575.30','Night 80.31%; day 66.58%','Night -Rs 21.52; day Rs 97.17','Hyderabad (-Rs 52.14)','85.72%','Night 2.719%; day 1.810%','3,702','102,224','Free 0.7467; control 0.6501; lift +14.9%']
sql = [s.strip() for s in open('sql/02_questions.sql').read().split(';') if s.strip()]
story += [PageBreak(), P('3. The 12 questions (tables are built by sql/01_clean.sql)', H)]
for i,(a,s) in enumerate(zip(ans,sql),1):
    body = '\n'.join(l for l in s.split('\n') if not l.startswith('--'))
    story += [KeepTogether([P(f'<b>Q{i}: {a}</b>'), Preformatted(body, C, maxLineLength=115)])]

story += [PageBreak(), P('4. Experiment readout', H),
 P('<b>Randomisation:</b> 20,902 control and 21,098 free; no sample ratio mismatch (p = 0.34), same city mix (p = 0.49), same pre-launch orders per user (p = 0.83). Two small imbalances: share active before launch (86.8% free vs 85.8%, p = 0.002) and tenure (3 days shorter, p = 0.009). Restricted to users active before launch, the frequency lift is 12.6% and total contribution per user still falls (Rs 10.57), so the conclusion holds.'),
 P('Intervals are 95%, unit of analysis is the user (delta method for per-order ratios). Several metrics are tested without a multiplicity correction, so treat marginal p-values with care.'),
 T(md('Experiment effects'), [2.6,1,1,1,1,1,1,1]), P('<b>Novelty effect</b> (night orders per user, by week):'), T(md('Novelty: night orders per user by week')),
 P('The change from weeks 1-4 to weeks 5-8 in the free-minus-control gap is -0.048 orders per user (95% CI -0.064 to -0.032), so there is a clear novelty effect.'),
 P('5. AI judgment', H),
 P('AI (Claude) helped write the cleaning SQL, analysis code, dashboard and this draft. Checks: row counts reconciled at every step; key answers recomputed separately in pandas (check.py); refunds tested for orphans; dashboard night figures compared with the SQL answers.'),
 P('<b>Where AI was wrong:</b> its first cleaning SQL joined refunds to orders on order_id directly. Refund ids end in -R, so all 10,005 refunds failed to match and total refunds came out as zero, with no error raised. An orphan count exposed it; stripping the suffix fixed it. Also, its first duplicate test (exact row match) found none, although 3,702 duplicates exist.'),
 P('<b>A second error:</b> the SQL let DuckDB read timestamps as time-zone aware, so results depended on the computer. On an IST laptop UTC orders were shifted twice and night share showed 20.31% instead of 16.89%. Comparing outputs exposed it; reading timestamps as text fixed it, and check.py now compares the SQL output with pandas.'),
 P('6. Bonus', H),
 P('<b>Do night users order more by day?</b> Barely. Before launch, users who later ordered at night had 3.45 orders against 3.40 for others (difference is small; p &lt; 0.001). The randomised test shows no significant change in day orders from free delivery (+0.95%, p = 0.28).'),
 P('<b>4-week forecast:</b> about 3,570 night orders a week (23 Nov to 20 Dec), from the last 4 weeks and weekday pattern; 2-week backtest error (MAPE) 3.7%. It assumes no policy change. Ending free delivery would likely lower it.')]
SimpleDocTemplate('outputs/Zippto_Report.pdf', pagesize=A4, leftMargin=44, rightMargin=44, topMargin=40, bottomMargin=40).build(story, onFirstPage=footer, onLaterPages=footer)