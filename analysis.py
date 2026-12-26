"""Reproducible audit, unit economics, SQL answers and user-level experiment."""
from pathlib import Path
import json, sqlite3, urllib.request, zipfile, io
import numpy as np
import pandas as pd
from scipy import stats
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'; OUT=ROOT/'results'
URL='https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip'
START=pd.Timestamp('2026-09-28'); END=pd.Timestamp('2026-11-23')
def load():
    DATA.mkdir(exist_ok=True)
    if not (DATA/'orders.csv').exists():
        with urllib.request.urlopen(URL) as r, zipfile.ZipFile(io.BytesIO(r.read())) as z:
            z.extractall(DATA)
    return pd.read_csv(DATA/'orders.csv')
def build():
    raw=load(); OUT.mkdir(exist_ok=True)
    d=raw.copy()
    z=d.created_at.str.endswith('Z')
    d['ist']=pd.to_datetime(d.created_at.where(~z),format='%Y-%m-%d %H:%M:%S')
    d.loc[z,'ist']=pd.to_datetime(d.loc[z,'created_at'],utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    aliases={'Bombay':'Mumbai','mumbai':'Mumbai','Bangalore':'Bengaluru','BLR':'Bengaluru','bengaluru':'Bengaluru','Gurgaon':'Gurugram','gurugram':'Gurugram','Hyd':'Hyderabad','hyderabad':'Hyderabad'}
    city_bad=(d.city!=d.city.str.strip().replace(aliases))
    d.city=d.city.str.strip().replace(aliases)
    economic=[c for c in d.columns if c not in ['created_at','source_system']]
    assert not d.drop_duplicates(economic).duplicated('order_id').any(), 'Conflicting IDs'
    exact=int(raw.duplicated().sum())
    d=d.drop_duplicates('order_id')
    audit={'raw_rows':len(raw),'raw_utc':int(z.sum()),'raw_city_alias_rows':int(city_bad.sum()),'exact_duplicate_rows':exact,'duplicate_rows':len(raw)-len(d),'normalized_only_duplicates':len(raw)-len(d)-exact,'after_dedup':len(d),'test_rows_raw':int(raw.is_test.sum()),'test_rows_removed':int(d.is_test.sum())}
    d=d[~d.is_test].copy(); audit['after_test_removal']=len(d)
    r=d[d.status=='REFUNDED'].copy(); r['parent']=r.order_id.str.replace(r'-R$','',regex=True)
    o=d[d.status=='DELIVERED'].copy()
    audit.update(refund_rows=len(r),cancelled_rows=int((d.status=='CANCELLED').sum()),delivered_rows=len(o),orphan_refund_rows=int((~r.parent.isin(o.order_id)).sum()),delivered_missing_minutes=int(o.delivered_minutes.isna().sum()),city_alias_after=int(o.city.isin(aliases).sum()),invalid_timestamps=int(o.ist.isna().sum()))
    o['refund']=o.order_id.map(-r.groupby('parent').gmv.sum()).fillna(0)
    o['net_gmv']=o.gmv-o.refund
    o['hour']=o.ist.dt.hour; o['band']=np.where(o.hour<4,'Night','Day')
    o['date']=o.ist.dt.normalize(); o['week']=((o.date-pd.Timestamp('2026-08-03')).dt.days//7+1)
    o['on_time']=(o.delivered_minutes<=o.promised_minutes).astype(int)
    a=pd.read_csv(DATA/'experiment_assignment.csv'); c=pd.read_csv(DATA/'customers.csv'); stores=pd.read_csv(DATA/'stores.csv')
    assert a.customer_id.is_unique and c.customer_id.is_unique and stores.store_id.is_unique
    o=o.merge(a[['customer_id','experiment_group']],on='customer_id',how='left',validate='many_to_one')
    audit['missing_assignment']=int(o.experiment_group.isna().sum())
    audit['store_city_mismatches']=int((o.city!=o.store_id.map(stores.set_index('store_id').city)).sum())
    rider=pd.read_csv(DATA/'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
    cost=json.loads((DATA/'cost_sheet.json').read_text())
    o['rider_cost']=o.hour.map(rider); o['packaging_cost']=cost['packaging_cost_per_order']
    o['net_revenue']=cost['gross_margin_on_goods']*(o.gmv-o.discount)+o.delivery_fee
    o['variable_margin']=o.net_revenue-o.rider_cost-o.packaging_cost
    post=o[o.date>=START].copy()
    night=post[post.band=='Night']
    enabled=stores[stores.night_enabled]
    grid=enabled[['store_id','city']].merge(pd.DataFrame({'date':pd.date_range(START,END-pd.Timedelta(days=1))}),how='cross')
    counts=night.groupby(['store_id','date']).size().rename('orders').reset_index()
    grid=grid.merge(counts,on=['store_id','date'],how='left'); grid.orders=grid.orders.fillna(0).astype(int)
    grid['fixed_cost']=cost['night_store_cost_per_store_per_night_inr']; grid['idle_cost']=np.where(grid.orders==0,grid.fixed_cost,0)
    grid['week']=((grid.date-pd.Timestamp('2026-08-03')).dt.days//7+1)
    audit['night_store_nights']=len(grid); audit['idle_store_nights']=int((grid.orders==0).sum()); audit['night_orders_at_disabled_stores']=int((~night.store_id.isin(enabled.store_id)).sum())
    rate=grid.assign(store_cost=np.where(grid.orders>0,grid.fixed_cost/grid.orders,0)).set_index(['store_id','date']).store_cost
    o['store_cost']=0.; mask=(o.date>=START)&(o.band=='Night')
    o.loc[mask,'store_cost']=pd.MultiIndex.from_frame(o.loc[mask,['store_id','date']]).map(rate).fillna(0)
    o['margin']=o.variable_margin-o.store_cost
    assert np.isclose(o.store_cost.sum()+grid.idle_cost.sum(),grid.fixed_cost.sum())
    audit['fixed_cost_total']=float(grid.fixed_cost.sum()); audit['idle_cost_total']=float(grid.idle_cost.sum())
    # Idle nights stay at city/week level, never invented as delivered orders.
    post=o[o.date>=START].copy()
    assert len(o)==audit['delivered_rows'] and o.order_id.is_unique and audit['missing_assignment']==0
    assert not o.ist.isna().any() and (o.refund>=0).all()
    audit['post_orders']=len(post); audit['post_night_orders']=int((post.band=='Night').sum())
    audit['night_classification_changes_raw_utc']=int(((pd.to_datetime(raw.loc[z,'created_at'],utc=True).dt.hour<4)!=(raw.loc[z,'created_at'].map(lambda x:(int(x[11:13])+5+(int(x[14:16])>=30))%24<4))).sum())
    (OUT/'audit.json').write_text(json.dumps(audit,indent=2))
    o.to_parquet(OUT/'orders.parquet',index=False); grid.to_csv(OUT/'store_nights.csv',index=False)
    db=sqlite3.connect(':memory:'); o.to_sql('orders',db,index=False); grid.to_sql('store_nights',db,index=False); a.to_sql('assignment',db,index=False); pd.DataFrame([audit]).to_sql('audit',db,index=False)
    db.execute("CREATE VIEW post AS SELECT * FROM orders WHERE date >= '2026-09-28'")
    db.execute("CREATE VIEW night AS SELECT * FROM post WHERE band='Night'")
    queries={
    1:"SELECT COUNT(*) AS delivered_orders FROM orders",
    2:"SELECT city, ROUND(SUM(net_gmv),2) AS net_gmv FROM post GROUP BY city ORDER BY net_gmv DESC",
    3:"SELECT 100.0*SUM(band='Night')/COUNT(*) AS night_share_pct FROM post",
    4:"SELECT band, AVG(gmv) AS aov FROM post GROUP BY band",
    5:"SELECT band, 100.0*AVG(on_time) AS on_time_pct FROM post GROUP BY band",
    6:"SELECT band, (SUM(margin)-CASE WHEN band='Night' THEN (SELECT SUM(idle_cost) FROM store_nights) ELSE 0 END)/COUNT(*) AS margin_per_order FROM post GROUP BY band",
    7:"SELECT city,(SUM(margin)-(SELECT SUM(idle_cost) FROM store_nights s WHERE s.city=n.city))/COUNT(*) AS margin_per_order FROM night n GROUP BY city ORDER BY margin_per_order LIMIT 1",
    8:"SELECT 100.0*AVG(n>=2) AS repeat_pct FROM (SELECT customer_id,COUNT(*) AS n FROM night GROUP BY customer_id)",
    9:"SELECT band,100.0*SUM(refund)/SUM(gmv) AS refund_pct FROM post GROUP BY band",
    10:"SELECT duplicate_rows FROM audit",
    11:"SELECT raw_utc FROM audit",
    12:"WITH rates AS (SELECT a.experiment_group,COUNT(n.order_id)*1.0/COUNT(DISTINCT a.customer_id) AS orders_per_user FROM assignment a LEFT JOIN night n ON a.customer_id=n.customer_id GROUP BY a.experiment_group) SELECT MAX(CASE WHEN experiment_group='free_delivery' THEN orders_per_user END) AS free_delivery,MAX(CASE WHEN experiment_group='control' THEN orders_per_user END) AS control,100.0*(MAX(CASE WHEN experiment_group='free_delivery' THEN orders_per_user END)/MAX(CASE WHEN experiment_group='control' THEN orders_per_user END)-1) AS lift_pct FROM rates"}
    answers=[]
    for i,q in queries.items():
        res=pd.read_sql_query(q,db)
        answers.append({'question':i,'query':q,'answer':res.to_dict('records')})
    (OUT/'answers.json').write_text(json.dumps(answers,indent=2))
    (ROOT/'questions.sql').write_text('-- Run against the SQLite tables/views created in analysis.py.\n'+'\n\n'.join(f'-- Q{i}\n{q};' for i,q in queries.items()))
    # City x band unit economics, separately show idle costs.
    unit=post.groupby(['city','band']).agg(orders=('order_id','size'),gmv=('gmv','sum'),discount=('discount','sum'),refund=('refund','sum'),fees=('delivery_fee','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging_cost','sum'),allocated_store=('store_cost','sum'),margin=('margin','sum')).reset_index()
    idle=grid.groupby('city').idle_cost.sum()
    unit['idle_store']=np.where(unit.band=='Night',unit.city.map(idle),0); unit['margin']-=unit.idle_store
    unit['margin_per_order']=unit.margin/unit.orders; unit.to_csv(OUT/'unit_economics.csv',index=False)
    hourly=post.groupby(['city','hour','band']).agg(orders=('order_id','size'),gmv=('gmv','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging_cost','sum'),allocated_store=('store_cost','sum'),margin=('margin','sum')).reset_index()
    # Idle cost cannot be assigned to an actual hour with no orders; show separate city/band rows in unit table.
    hourly['margin_per_order']=hourly.margin/hourly.orders; hourly.to_csv(OUT/'hourly.csv',index=False)
    experiment(post,a,c,grid,o)
    return audit,answers

def experiment(post,a,c,grid,all_orders):
    night=post[post.band=='Night']; users=a.merge(c,on='customer_id',validate='one_to_one')
    pre=all_orders[all_orders.date<START].groupby('customer_id').size()
    users['pre_orders']=users.customer_id.map(pre).fillna(0)
    n=night.groupby('customer_id').agg(n=('order_id','size'),gmv=('gmv','sum'),margin=('margin','sum'),variable_margin=('variable_margin','sum'))
    u=users.merge(n,on='customer_id',how='left').fillna({'n':0,'gmv':0,'margin':0,'variable_margin':0}); u['conversion']=(u.n>0).astype(int)
    allm=post.groupby('customer_id').margin.sum(); u['all_margin']=u.customer_id.map(allm).fillna(0)
    # Idle cost is common policy overhead, excluded from group comparisons; not attributed to assignment.
    groups=[u[u.experiment_group==g] for g in ['free_delivery','control']]
    def diff(a,b):
        est=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
        return est,est-1.96*se,est+1.96*se,2*stats.norm.sf(abs(est/se)) if se else 1.
    def ratio(g,num,den):
        v=g[num].sum()/g[den].sum(); infl=(g[num]-v*g[den])/g[den].mean()
        return v,infl.var(ddof=1)/len(g)
    out=[]
    for name,k in [('Night conversion','conversion'),('Night orders per assigned user','n'),('Night margin per assigned user','margin'),('All-hours margin per assigned user','all_margin'),('Pre-launch orders per assigned user','pre_orders')]:
        x,y=[g[k] for g in groups]; est,lo,hi,p=diff(x,y); out.append([name,x.mean(),y.mean(),est,lo,hi,p])
    for name,k in [('Night AOV','gmv'),('Night margin per order','margin')]:
        (x,vx),(y,vy)=[ratio(g,k,'n') for g in groups]; est=x-y; se=np.sqrt(vx+vy); out.append([name,x,y,est,est-1.96*se,est+1.96*se,2*stats.norm.sf(abs(est/se))])
    ex=pd.DataFrame(out,columns=['metric','free_delivery','control','difference','ci_low','ci_high','p_value']); ex.to_csv(OUT/'experiment.csv',index=False)
    counts=users.experiment_group.value_counts(); city=pd.crosstab(users.city,users.experiment_group)
    chi=stats.chi2_contingency(city)
    balance={'group_sizes':counts.to_dict(),'sample_ratio_p':float(stats.chisquare(counts).pvalue),'city_balance_p':float(chi.pvalue),'city_counts':city.to_dict(),'free_night_fee_zero_rate':float((night.loc[night.experiment_group=='free_delivery','delivery_fee']==0).mean()),'control_night_fee_zero_rate':float((night.loc[night.experiment_group=='control','delivery_fee']==0).mean())}
    (OUT/'balance.json').write_text(json.dumps(balance,indent=2))
    weeks=[]
    novelty_counts = {}
    for w in range(9,17):
        sub=night[night.week==w].groupby('customer_id').size(); x,y=[g.customer_id.map(sub).fillna(0) for g in groups]
        novelty_counts[w] = sub
        est,lo,hi,p=diff(x,y); weeks.append([w,x.mean(),y.mean(),100*(x.mean()/y.mean()-1),est,lo,hi,p])
    pd.DataFrame(weeks,columns=['week','free','control','lift_pct','difference','ci_low','ci_high','p_value']).to_csv(OUT/'weekly.csv',index=False)
    changes=[g.customer_id.map(novelty_counts[16]).fillna(0)-g.customer_id.map(novelty_counts[9]).fillna(0) for g in groups]
    est,lo,hi,p=diff(*changes)
    (OUT/'novelty.json').write_text(json.dumps({'week16_minus_week9_treatment_difference':est,'ci_low':lo,'ci_high':hi,'p_value':p},indent=2))
    daytime=post[post.band=='Day'].groupby('customer_id').size(); u['day_orders']=u.customer_id.map(daytime).fillna(0)
    bonus=u.groupby(u.n>0).day_orders.agg(['mean','size']); bonus.to_csv(OUT/'day_habit.csv')
    # Simple transparent four-week moving-average forecast with rolling-origin backtest.
    actual=night.groupby('week').size().reindex(range(9,17),fill_value=0)
    validation=[{'week':w,'actual':int(actual[w]),'forecast':float(actual.loc[w-4:w-1].mean())} for w in range(13,17)]
    back=pd.DataFrame(validation); back['error']=back.actual-back.forecast; back.to_csv(OUT/'forecast_backtest.csv',index=False)
    pred=float(actual.loc[13:16].mean()); mae=float(back.error.abs().mean())
    pd.DataFrame([{'week':w,'week_start':str((END+pd.Timedelta(weeks=w-17)).date()),'forecast_orders':pred,'scenario_low':max(0,pred-2*mae),'scenario_high':pred+2*mae} for w in range(17,21)]).to_csv(OUT/'forecast.csv',index=False)
if __name__=='__main__':
    audit,answers=build()
    print(json.dumps(audit,indent=2))
    for x in answers: print(x['question'],x['answer'])
