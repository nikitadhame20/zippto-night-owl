from pathlib import Path
import json, pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from xml.sax.saxutils import escape
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent; R=ROOT/'results'
a=json.loads((R/'audit.json').read_text()); answers=json.loads((R/'answers.json').read_text()); unit=pd.read_csv(R/'unit_economics.csv'); ex=pd.read_csv(R/'experiment.csv'); w=pd.read_csv(R/'weekly.csv')
navy=colors.HexColor('#14283F'); teal=colors.HexColor('#067E83'); red=colors.HexColor('#B84747'); grey=colors.HexColor('#53687A')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='H',fontName='Helvetica-Bold',fontSize=23,leading=28,textColor=navy,spaceAfter=12))
styles.add(ParagraphStyle(name='Sub',fontName='Helvetica-Bold',fontSize=13,leading=17,textColor=teal,spaceBefore=12,spaceAfter=6))
styles.add(ParagraphStyle(name='BodyZ',fontName='Helvetica',fontSize=10,leading=14,textColor=navy,spaceAfter=7))
styles.add(ParagraphStyle(name='SmallZ',fontName='Helvetica',fontSize=8.5,leading=11,textColor=navy))
styles.add(ParagraphStyle(name='SQL',fontName='Courier',fontSize=7.5,leading=10,textColor=navy,wordWrap='CJK'))
styles.add(ParagraphStyle(name='TH',fontName='Helvetica-Bold',fontSize=9,leading=11,textColor=colors.white))
story=[]
def p(t,style='BodyZ'): return Paragraph(t,styles[style])
def body(t):story.append(p(t))
def head(t):story.append(p(t,'H'))
def sub(t):story.append(p(t,'Sub'))
def page():story.append(PageBreak())
def table(rows,widths,small=True):
    rr=[[p(escape(str(x)),'TH' if j==0 else 'SmallZ') if not isinstance(x,Paragraph) else x for x in row] for j,row in enumerate(rows)]
    t=Table(rr,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#EEF4F6')]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),.5,teal)]));story.append(t);story.append(Spacer(1,8))
def footer(c,d):
    c.setStrokeColor(teal); c.line(39,42,556,42);c.setFillColor(grey);c.setFont('Helvetica',8);c.drawString(39,28,'ZIPPTO  /  NIGHT OWL   •   INDIA AI OPEN 2026   •   DATA ANALYTICS');c.drawRightString(556,28,f'{d.page}')
head('CFO memo | Night Owl')
body('<b>Decision:</b> Stop blanket free midnight delivery. Keep a tightly monitored paid-night pilot in Bengaluru and Mumbai; redesign or pause Gurugram and Hyderabad unless store-level demand clears break-even. Do not interpret repeat behaviour as causal proof of a new habit.')
table([['NIGHT ORDERS','NIGHT MARGIN / ORDER','FREE DELIVERY LIFT'],['29,343','INR -21.52','+14.85%']],[170,170,175])
sub('Three pieces of evidence')
body('<b>1. Economics:</b> Night contribution was INR -631,513 across 56 nights, versus INR +97.17 per day order. Before nightly fixed store costs, night orders contributed INR 48.71 each; INR 2,060,800 of store overhead reversed that. Hyderabad is worst per order (-52.14).')
body('<b>2. Growth:</b> 85.72% of night customers purchased at least twice; night on-time rate is 80.31% vs 66.58% day. Free delivery increased night orders per assigned user by 0.0966 (95% CI 0.0670 to 0.1262), but conversion did not significantly change.')
body('<b>3. Sustainability:</b> Free delivery reduced night margin per assigned user by INR 19.17 (95% CI -20.50 to -17.84). The order lift fell from 36.57% in week 9 to -0.03% in week 16. All-hours margin also fell INR 14.16 per user.')
sub('Risks and next decision')
body('Run a fresh randomised test of paid nights, threshold-based free delivery, and limited store coverage. Track all-hours contribution per assigned user, service reliability, retention and refund rates. Require positive fully loaded margin and stable repeat behaviour before expansion. A smaller footprint may change demand, service and rider costs; no no-night randomised group exists.')
body('Observation: night users placed 3.439 day orders on average versus 3.437 for other assigned users. This descriptive comparison is not evidence of incremental daytime demand.')
body('<b>Source:</b> official Zippto Night Owl dataset v1.1, including the cost sheet, assignment and orders. Analysis period 3 Aug-22 Nov 2026; launch 28 Sep; all times IST.')
page()
head('01 | Data quality and reconciliation')
table([['Issue / scope','Rows affected','Fix and validation'],['Raw orders','340,249','Read every row; no sampling.'],['City aliases / whitespace','102,359 raw','Trim and map Bombay/Mumbai, Bangalore/BLR/Bengaluru, Gurgaon/Gurugram, Hyd/Hyderabad; 0 unmatched store-city rows.'],['UTC timestamps','102,224 raw','Parse Z timestamps in UTC and convert +05:30; app strings local IST. 17,710 raw UTC rows would change night/day classification.'],['Duplicates','3,702 excess','1,133 exact; 2,569 non-identical representations. Normalize first, verify economic fields agree, then retain one per ID. 336,547 remain.'],['Test orders','917 raw; 900 deduped','Exclude test IDs; 335,647 remain.'],['Cancelled','8,661','Exclude; delivered-only denominator.'],['Refund records','10,005','Strip -R suffix, link to original delivered order, sum positive refunded GMV. No unlinked refunds; not counted as orders.'],['Delivered orders','316,981','Reconcile 335,647 - 8,661 - 10,005. Unique IDs; zero missing timestamps and delivered minutes.'],['Missing promo code','280,899 raw','Blank means no recorded promo. Keep orders; use numeric discount field.'],['Missing delivered time','18,921 raw','Expected for cancelled and refunds; zero missing on cleaned delivered orders.'],['Assignment and store keys','0 missing / mismatches','Many-to-one joins; assignment and store IDs unique.']],[143,99,273])
body('The raw counts overlap (e.g., a duplicate may also have an alias). The reconciliation counts are sequential. Refund date is not the original purchase date: attach refunds to the parent order even if posted after the analysis window. No delivered order falls after 22 November.')
page()
head('02 | Unit economics')
body('Net revenue = 0.22 × (GMV - discount) + delivery fee. Contribution = net revenue - rider cost at local order hour - INR 7 packaging - INR 2,300 per enabled store per night. At night, allocate cost across each store-night’s delivered orders; if none, keep cost in an idle ledger and subtract from city/night aggregate. Actual: 16 stores × 56 nights = 896 store-nights; zero idle nights, full INR 2,060,800 charged.')
table([['City','Day orders','Day CM/order','Night orders','Night CM/order']]+[[c,f'{int(g.loc["Day","orders"]):,}',f'{g.loc["Day","margin_per_order"]:,.2f}',f'{int(g.loc["Night","orders"]):,}',f'{g.loc["Night","margin_per_order"]:,.2f}'] for c,g in [(c,g.set_index('band')) for c,g in unit.groupby('city')]], [115,95,100,100,105])
rows=[['INR per order','Day','Night']]
for label,col in [('GMV','gmv'),('Discount','discount'),('Net revenue','net_revenue'),('Rider','rider'),('Packaging','packaging'),('Store overhead','allocated_store'),('Contribution','margin')]:
    rows.append([label]+[f'{unit[unit.band==b][col].sum()/unit[unit.band==b].orders.sum():,.2f}' for b in ['Day','Night']])
table(rows,[205,155,155])
body('Refunds are deducted from net GMV for questions 2 and 9. The supplied cost-sheet equation does not deduct refunds from contribution revenue; therefore it is used exactly for the answer key. If goods margin also falls by 22% of refunded GMV, night CM drops to INR -24.36/order. Unobserved refund processing, spoilage and incremental costs may further lower margin.')
body('Break-even at unchanged demand mix: 2,060,800 / 48.71 ≈ 42,307 night orders over eight weeks (755/night network-wide), about 44% more than observed. This is a static illustration, not a demand forecast.')
page()
head('03 | Answer table (questions 1-6)')
labels={1:'Delivered orders (all weeks)',2:'Net GMV by city, ranked',3:'Night order share',4:'AOV (gross GMV)',5:'On-time percent',6:'Fully loaded contribution/order',7:'Worst city night contribution',8:'Night repeat rate',9:'Refund rate',10:'Duplicate rows removed',11:'Raw UTC rows',12:'Night orders per assigned user'}
ans={1:'316,981',2:'Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52 INR',3:'16.89%',4:'Day INR 575.30; night INR 475.08',5:'Day 66.58%; night 80.31%',6:'Day INR +97.17; night INR -21.52',7:'Hyderabad: INR -52.14',8:'85.72%',9:'Day 1.81%; night 2.72%',10:'3,702 (all raw statuses)',11:'102,224 (before dedup)',12:'Free 0.746706; control 0.650129; lift 14.85%'}
def answer_table(lo,hi):
    rows=[['Question','Answer','Executable SQLite query']]
    for item in answers[lo-1:hi]:
        i=item['question'];rows.append([f'{i}. {labels[i]}',ans[i],p(escape(item['query']),'SQL')])
    table(rows,[99,124,292])
answer_table(1,6)
body('SQL views: orders = all cleaned delivered rows, post = date >= 2026-09-28, night = post where band = Night. store_nights contains all enabled store-date rows, including idle_cost. Raw audit counts are persisted to the audit table in analysis.py.')
page()
head('04 | Answer table (questions 7-12)')
answer_table(7,12)
body('Night = local hour 0, 1, 2, 3 (04:00 excluded). On-time = delivered_minutes &lt;= promised_minutes. Experiment rates include every assigned user, including those with zero orders. All queries and their full-precision output are available in the repository.')
page()
head('05 | Randomised experiment')
body('<b>Randomisation:</b> 21,098 free vs 20,902 control, 42,000 assigned users. Sample-ratio mismatch p=0.339 (50:50 expectation); city balance p=0.492. Pre-launch orders/user: 3.408 vs 3.414 (difference -0.0065, p=0.826). Exposure check: 100% of free-arm night orders have zero delivery fee vs 0% in control.')
rows=[['Metric','Free','Control','Difference (95% CI)','p-value']]
for _,r in ex.iterrows():
    if r.metric=='Pre-launch orders per assigned user':continue
    mul=100 if r.metric=='Night conversion' else 1
    rows.append([r.metric,f'{r.free_delivery*mul:.3f}',f'{r.control*mul:.3f}',f'{r.difference*mul:.3f} ({r.ci_low*mul:.3f}, {r.ci_high*mul:.3f})',f'{r.p_value:.3g}'])
table(rows,[150,65,65,175,60])
body('Conversion is displayed in percent and difference in percentage points; monetary metrics are INR. Other frequency metrics are orders/user. AOV and margin/order are order-weighted ratios, with delta-method uncertainty clustered by assigned user. User-level means include zero orders. Two-sided normal approximation; 95% CIs; exploratory outcomes are not multiplicity adjusted.')
sub('Interpretation')
body('Frequency increased significantly, not conversion or AOV. The policy reduced margin both at night and across the whole day. Per-order comparisons are conditional on orders and can reflect a changed mix; per-assigned-user effects are the primary causal evidence. Fixed store allocation depends on observed demand and can introduce interference. Zero idle cost observed; if idle costs existed, common overhead would remain separate rather than be attributed to an arm.')
page()
head('06 | Novelty, bonus and AI judgment')
fig,ax=plt.subplots(figsize=(7.2,2.55));ax.plot(w.week,w.lift_pct,'o-',color='#067E83',linewidth=2.5);ax.axhline(0,color='#81909c',linewidth=.8);ax.set_xticks(w.week);ax.set_ylabel('Order lift (%)');ax.set_xlabel('Dataset week');ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2);fig.tight_layout();chart=R/'novelty_plot.png';fig.savefig(chart,dpi=160);plt.close(fig)
story.append(Image(str(chart),width=500,height=177))
body('Lift declined from +36.57% in week 9 to -0.03% in week 16. User-level difference-in-differences (week 16 minus week 9 treatment effect) = -0.0291 orders/user (95% CI -0.0371 to -0.0210, p&lt;0.001). This supports a novelty effect, not proof of zero long-term benefit.')
sub('Bonus | cross-day demand')
body('Night customers (8,968) placed 3.439 daytime orders/user since launch; remaining assigned customers (33,032) placed 3.437. No meaningful descriptive difference. Self-selection prevents causal claims. A separate randomised no-night exposure or longer retention study is needed.')
sub('AI judgment | specific and checkable')
body('AI assisted with profiling, cleaning code, SQL, experiment calculations and dashboard/report scaffolding. Its first duplicate validation failed: 429 order IDs still conflicted after alias mapping because trailing city whitespace was not stripped. Inspecting the conflicting pairs identified the issue; trimming fixed it, and the assertion then passed. Do not claim this was manually authored or independently verified by the candidate.')
body('Validation: compare sequential row counts, assert unique cleaned IDs, verify original refund links, validate dimension joins, verify all fixed costs reconcile to the calendar spine, and compare SQL outputs against group summaries. Review assumptions before the AI walkthrough; the data contains only eight post-launch weeks.')
page()
head('07 | Bonus demand forecast')
body('Forecast as at the final observed week (22 November 2026), conditional on continuing the same pricing and store footprint. No actual future outcomes are supplied.')
f=pd.read_csv(R/'forecast.csv'); b=pd.read_csv(R/'forecast_backtest.csv')
table([['Week start','Forecast orders','Low scenario','High scenario']]+[[r.week_start,f'{r.forecast_orders:,.0f}',f'{r.scenario_low:,.0f}',f'{r.scenario_high:,.0f}'] for _,r in f.iterrows()],[145,125,125,120])
body('Method: mean of the last four observed weekly night order counts. Forecast = 3,570 orders/week, or 14,280 over four weeks. Rolling-origin evaluation: predict weeks 13-16 using their preceding four weeks. MAE = 89.1 orders/week. Scenario bounds = forecast +/- 2 × MAE; not a calibrated prediction interval.')
table([['Validation week','Actual orders','Forecast','Error']]+[[int(r.week),int(r.actual),f'{r.forecast:,.1f}',f'{r.error:,.1f}'] for _,r in b.iterrows()],[145,125,125,120])
body('Eight weeks of post-launch history and four validation points are insufficient for a complex seasonal model. No holiday, marketing or policy covariates are supplied. Reforecast weekly and update if free delivery or store coverage changes.')
sub('Reproduction')
body('Run python analysis.py to reconstruct the data and all outputs from the official dataset. Run streamlit run app.py to open the dashboard. The answer table SQL is generated from the same pipeline; full precision results are saved in results/answers.json.')
doc=SimpleDocTemplate(str(ROOT/'Zippto_Report.pdf'),pagesize=A4,rightMargin=40,leftMargin=40,topMargin=38,bottomMargin=55)
doc.build(story,onFirstPage=footer,onLaterPages=footer)
