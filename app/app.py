import pathlib, duckdb, pandas as pd, plotly.express as px, streamlit as st

D = pathlib.Path(__file__).resolve().parents[1] / 'data'
st.set_page_config('Zippto Night Owl', '🌙', layout='wide')
GOOD, BAD, MAIN = '#34D399', '#F87171', '#8B7CF6'

@st.cache_data
def load():
    df = duckdb.sql(f"select * from '{D/'orders.parquet'}'").df()
    df['band'] = (df.hr//4*4).map(lambda h: f'{h:02d}-{h+4:02d}')
    # night store cost: 4 stores x Rs 2300 x 7 nights per city-week, shared by that city-week's night orders
    night = df.is_night & df.since_launch
    n = df[night].groupby(['city','week']).order_id.transform('size')
    df['store_cost'] = 0.0
    df.loc[night, 'store_cost'] = 2300*4*7 / n
    df['margin'] = df.net_rev - df.rider_cost - df.packaging - df.store_cost
    df['week'] = df.week.astype(str).str[:10]
    return df

def money(v):
    if pd.isna(v): return '–'
    sign, v = ('-' if v < 0 else ''), abs(v)
    if v >= 1e7: return f'{sign}₹{v/1e7:.2f} Cr'
    if v >= 1e5: return f'{sign}₹{v/1e5:.2f} L'
    return f'{sign}₹{v:,.2f}' if v < 1000 else f'{sign}₹{v:,.0f}'

def kpis(g):
    per_cust = g.groupby('customer_id').size()
    return {'Orders': len(g), 'GMV': g.gmv.sum(), 'Average order value': g.gmv.mean(),
            'Margin per order': g.margin.mean(), 'Repeat rate %': 100*(per_cust >= 2).mean(), 'On-time %': 100*g.on_time.mean()}

def table(g, by):
    return pd.DataFrame([{by: k, **kpis(x)} for k, x in g.groupby(by)])

def show(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10), paper_bgcolor='rgba(0,0,0,0)',
                      plot_bgcolor='rgba(0,0,0,0)', showlegend=False, xaxis_title=None, yaxis_title=None)
    st.plotly_chart(fig)

def profit_bar(data, x, title):
    data = data.assign(result=data['Margin per order'].map(lambda v: 'Profit' if v >= 0 else 'Loss'))
    fig = px.bar(data, x=x, y='Margin per order', color='result', title=title, text_auto='.0f',
                 color_discrete_map={'Profit': GOOD, 'Loss': BAD})
    fig.update_xaxes(categoryorder='category ascending')
    show(fig)

df = load()

# ---------- filters ----------
with st.sidebar:
    st.header('Filters')
    since = st.toggle('Only after night launch (28 Sep)', True)
    if since: df = df[df.since_launch]
    for col, label in [('city','City'), ('band','Time of day (IST)'), ('week','Week starting'), ('grp','Experiment group')]:
        v = st.multiselect(label, sorted(df[col].dropna().unique()), placeholder='All', key=col,
                           format_func=lambda x: {'free_delivery':'Free delivery','control':'Pays ₹25 fee'}.get(x, x))
        if v: df = df[df[col].isin(v)]
    st.caption('Night = 00:00 to 04:00 IST. GMV = order value before discounts and refunds.')

st.title('🌙 Zippto Night Owl')
st.caption('Are late-night orders making or losing money?')
if df.empty:
    st.info('No orders match these filters. Remove one to continue.'); st.stop()

# ---------- headline ----------
night, day = df[df.is_night & df.since_launch], df[~df.is_night]
if len(night):
    m = night.margin.mean()
    msg = f'**Night orders {"make" if m >= 0 else "lose"} {money(abs(m))} each** in this selection'
    if len(day): msg += f', while day orders average {money(day.margin.mean())}'
    (st.success if m >= 0 else st.error)(msg + '.', icon='✅' if m >= 0 else '⚠️')

cards = kpis(df)
helps = {'GMV':'Total order value', 'Margin per order':'What is left after rider, packaging and night store costs',
         'Repeat rate %':'Customers with 2 or more orders in this selection', 'On-time %':'Delivered within the promised minutes'}
for row in [list(cards)[:3], list(cards)[3:]]:
    for col, name in zip(st.columns(3), row):
        v = cards[name]
        text = f'{v:,}' if name == 'Orders' else f'{v:.1f}%' if '%' in name else money(v)
        col.metric(name.replace(' %',''), text, help=helps.get(name), border=True)

t1, t2, t3, t4, t5 = st.tabs(['📊 Overview', '📈 Trends', '🔍 Drill-down', '🧪 Free delivery test', '🔮 Forecast'])

with t1:
    a, b = st.columns(2)
    with a: profit_bar(table(df, 'band'), 'band', 'Margin per order by time of day (₹)')
    with b: profit_bar(table(df, 'city'), 'city', 'Margin per order by city (₹)')
    if len(night):
        st.subheader('Where does a night order’s money go?')
        parts = {'Earned': night.net_rev.mean(), 'Rider': -night.rider_cost.mean(),
                 'Packaging': -night.packaging.mean(), 'Night store': -night.store_cost.mean()}
        for col, (k, v) in zip(st.columns(4), parts.items()):
            col.metric(k, money(v), border=True)
        st.caption('Earned = 22% of (order value minus discount) plus the delivery fee. The night store cost is the biggest drag when a store gets few orders.')

with t2:
    metric = st.segmented_control('What do you want to track?', list(cards), default='Orders') or 'Orders'
    fig = px.line(table(df, 'week'), x='week', y=metric, markers=True, title=f'{metric} by week')
    fig.update_traces(line_color=MAIN, line_width=3)
    if not since: fig.add_vline(x='2026-09-28', line_dash='dot')
    show(fig, 380)

with t3:
    st.write('Pick a city, then a store, to see the orders behind the numbers.')
    a, b = st.columns(2)
    city = a.selectbox('City', sorted(df.city.unique()))
    c = df[df.city == city]
    store = b.selectbox('Store', sorted(c.store_id.unique()))
    cfg = {k: st.column_config.NumberColumn(format='%.1f') for k in list(cards)[1:]}
    st.markdown(f'**Stores in {city}**')
    st.dataframe(table(c, 'store_id').rename(columns={'store_id':'Store'}), hide_index=True, column_config=cfg)
    s = c[c.store_id == store]
    st.markdown(f'**{store} by hour of day**')
    st.dataframe(table(s, 'hr').rename(columns={'hr':'Hour'}), hide_index=True, column_config=cfg)
    with st.expander('See latest 500 orders'):
        cols = ['order_id','ts_ist','gmv','discount','delivery_fee','refund','rider_cost','store_cost','margin','on_time','grp']
        st.dataframe(s.sort_values('ts_ist', ascending=False).head(500)[cols], hide_index=True)

with t4:
    st.info('Half of users got free night delivery, half paid ₹25. These results always use all 8 weeks and ignore the filters, to keep the comparison fair.')
    e = pd.read_csv(D/'experiment.csv').set_index('metric')
    picks = [('Night orders per user','Night orders per user'), ('Customers ordering at night','Night conversion'),
             ('Contribution per user','Total contribution per user (before store cost)')]
    for col, (label, key) in zip(st.columns(3), picks):
        r = e.loc[key]
        col.metric(label, f'{r.lift_pct:+.1f}%', 'clear change' if r.p < 0.05 else 'no clear change',
                   delta_color='off', delta_arrow='off', border=True)
    st.markdown('**In plain words:** free delivery made night customers order more often, did not clearly bring in more night customers, and earned less per user. Contribution here excludes the fixed night store cost.')
    w = pd.read_csv(D/'weekly_lift.csv')
    w['up'], w['down'] = w.ci_high - w['diff'], w['diff'] - w.ci_low
    fig = px.scatter(w, x='metric', y='diff', error_y='up', error_y_minus='down',
                     title='Extra night orders per user from free delivery (lines show the 95% range)')
    fig.update_traces(marker=dict(size=12, color=MAIN)); fig.add_hline(y=0, line_dash='dot')
    show(fig, 380)
    st.caption('The extra ordering shrinks over time and is about zero by week 8: a novelty effect.')
    with st.expander('Full statistics'):
        st.dataframe(e.reset_index().round(4), hide_index=True)

with t5:
    f = pd.read_csv(D/'forecast.csv')
    st.metric('Expected night orders, next 4 weeks (all cities)', f'{f.forecast.sum():,.0f}', border=True)
    fig = px.area(f, x='date', y='forecast', title='Night orders per day')
    fig.update_traces(line_color=MAIN); show(fig, 380)
    st.caption('Based on the last 4 weeks and the weekday pattern. It assumes the fee policy stays the same and ignores the filters.')