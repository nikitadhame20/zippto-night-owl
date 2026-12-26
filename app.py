"""Zippto Night Owl | Streamlit decision dashboard."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'
st.set_page_config(page_title='Zippto | Night Owl',page_icon='🌙',layout='wide')
st.markdown("""<style>
.stApp{background:#f5f7fa}.block-container{padding-top:2rem;max-width:1400px}
[data-testid="stMetric"]{background:white;border:1px solid #e1e7ef;border-radius:12px;padding:15px}
</style>""",unsafe_allow_html=True)
@st.cache_data
def read_data():
    return pd.read_parquet(OUT/'orders.parquet'),pd.read_csv(OUT/'store_nights.csv'),pd.read_csv(OUT/'weekly.csv'),pd.read_csv(OUT/'experiment.csv')
orders,grid,weekly,experiment=read_data()
st.title('Zippto | Night Owl')
st.caption('Decision dashboard · IST · Delivered, deduplicated, non-test orders · 16 weeks')
st.sidebar.header('Filter orders')
city=st.sidebar.multiselect('City',sorted(orders.city.unique()),default=sorted(orders.city.unique()))
band=st.sidebar.multiselect('Hour band',['Day','Night'],default=['Day','Night'])
weeks=st.sidebar.slider('Week range',1,16,(9,16))
groups=st.sidebar.multiselect('Experiment group',['control','free_delivery'],default=['control','free_delivery'])
hours=st.sidebar.slider('Hour (IST)',0,23,(0,23))
d=orders[orders.city.isin(city)&orders.band.isin(band)&orders.week.between(*weeks)&orders.experiment_group.isin(groups)&orders.hour.between(*hours)]
idle=grid[grid.city.isin(city)&grid.week.between(*weeks)].idle_cost.sum() if 'Night' in band and len(groups)==2 and hours[0]==0 and hours[1]>=3 else 0
n=len(d); repeat=(d.groupby('customer_id').size()>=2).mean() if n else 0
metrics=[('Orders',f'{n:,}'),('Gross GMV',f'₹{d.gmv.sum():,.0f}'),('AOV',f'₹{d.gmv.mean():,.2f}' if n else '—'),('Margin / order',f'₹{(d.margin.sum()-idle)/n:,.2f}' if n else '—'),('Repeat rate',f'{repeat:.1%}'),('On-time',f'{d.on_time.mean():.1%}' if n else '—')]
for col,(label,value) in zip(st.columns(6),metrics): col.metric(label,value)
st.caption('Repeat rate = customers with ≥2 delivered orders among customers in the selected slice. Fixed cost is allocated per store-night; unallocated idle costs apply only to complete night/all-arm aggregates. Pre-launch group labels are retrospective.')
if not n: st.warning('No orders match these filters.'); st.stop()
tabs=st.tabs(['Performance','Unit economics','Experiment','Order drill-down','Answers & audit'])
with tabs[0]:
    left,right=st.columns(2)
    with left:
        st.subheader('Weekly demand')
        st.line_chart(d.groupby(['week','band']).size().unstack(fill_value=0))
    with right:
        st.subheader('Margin per order by city')
        st.bar_chart(d.groupby(['city','band']).margin.mean().unstack())
    st.subheader('Hourly order volume (IST)')
    st.bar_chart(d.groupby('hour').size().reindex(range(24),fill_value=0))
    st.subheader('City performance')
    table=d.groupby(['city','band']).agg(orders=('order_id','size'),gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),aov=('gmv','mean'),margin_per_order=('margin','mean'),on_time=('on_time','mean'))
    table['on_time']*=100
    st.dataframe(table.round(2),width="stretch")
with tabs[1]:
    st.subheader('Contribution bridge · INR per order')
    costs=pd.Series({'GMV':d.gmv.mean(),'Discount':-d.discount.mean(),'Goods revenue (22%)':.22*(d.gmv-d.discount).mean(),'Delivery fee':d.delivery_fee.mean(),'Rider':-d.rider_cost.mean(),'Packaging':-d.packaging_cost.mean(),'Night store':-(d.store_cost.sum()+idle)/n,'Contribution':(d.margin.sum()-idle)/n})
    st.bar_chart(costs)
    unit=d.groupby(['city','band']).agg(orders=('order_id','size'),gmv=('gmv','sum'),discount=('discount','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging_cost','sum'),store=('store_cost','sum'),margin=('margin','sum'))
    unit['margin_per_order']=unit.margin/unit.orders
    st.dataframe(unit.round(2),width="stretch")
    st.caption('Cost sheet definition: 22% × (GMV − discount) + fee − rider − packaging − night store. Refund rate and net GMV are separate.')
with tabs[2]:
    st.subheader('Randomised experiment | full launch period, all assigned users')
    st.caption('Experiment is deliberately unfiltered to preserve intent-to-treat denominators; dashboard filters apply to descriptive tabs.')
    st.line_chart(weekly.set_index('week')[['free','control']])
    st.line_chart(weekly.set_index('week').lift_pct)
    st.dataframe(experiment.round(6),width="stretch")
    st.caption('Difference = free minus control; 95% user-level confidence intervals; AOV and per-order margin use ratio delta method.')
with tabs[3]:
    st.subheader('Drill down from city to store')
    store=st.selectbox('Store',['All']+sorted(d.store_id.unique()))
    dd=d if store=='All' else d[d.store_id==store]
    st.caption(f'{len(dd):,} orders; first 500 displayed.')
    fields=['order_id','city','store_id','ist','band','experiment_group','gmv','refund','discount','delivery_fee','margin','on_time']
    st.dataframe(dd[fields].head(500),width="stretch")
    st.download_button('Download selected orders (CSV)',dd[fields].to_csv(index=False),file_name='zippto_filtered.csv',mime='text/csv')
with tabs[4]:
    for row in json.loads((OUT/'answers.json').read_text()):
        with st.expander(f"Question {row['question']}"):
            st.dataframe(pd.DataFrame(row['answer'])); st.code(row['query'],language='sql')
    st.json(json.loads((OUT/'audit.json').read_text()))
    st.subheader('Bonus | 4-week demand forecast')
    forecast=pd.read_csv(OUT/'forecast.csv')
    st.dataframe(forecast.round(1),width="stretch")
    st.caption('Four-week moving average; scenario bounds are ±2 × rolling backtest MAE, not a statistical prediction interval. Assumes current policy continues.')
