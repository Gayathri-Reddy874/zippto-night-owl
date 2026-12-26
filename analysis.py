"""Run from the repo root: python analysis.py  (builds data/*.parquet and outputs/results.md)"""
import duckdb, numpy as np, pandas as pd
from scipy import stats
db = duckdb.connect(); db.execute(open('sql/01_clean.sql').read())
q = lambda s: db.execute(s).df()
out = []
def show(title, df): out.append(f"## {title}\n\n{df.to_markdown(index=False)}\n")

for i, s in enumerate(filter(str.strip, open('sql/02_questions.sql').read().split(';')), 1):
    show(f"Q{i}", q(s))

show("Cleaning row counts", q("""SELECT (SELECT count(*) FROM raw) raw_rows,(SELECT count(*) FROM dedup) after_dedup,
 (SELECT count(*) FROM clean) after_test_removal,(SELECT count(*) FROM orders) delivered_orders"""))
show("Issue counts", q("""SELECT
 (SELECT count(*) FROM raw WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')) bad_city_rows,
 (SELECT count(*) FROM raw WHERE source_system='legacy_pos') utc_rows,
 (SELECT count(*) FROM raw WHERE is_test) test_rows_raw,
 (SELECT count(*) FROM dedup WHERE is_test) test_rows_after_dedup,
 (SELECT count(*) FROM raw WHERE status='REFUNDED') refund_rows_raw,
 (SELECT count(*) FROM clean WHERE status='REFUNDED') refund_rows_clean,
 (SELECT count(*) FROM clean WHERE status='CANCELLED') cancelled_excluded,
 (SELECT count(*) FROM std WHERE source_system='legacy_pos' AND (hour(ts_ist)<4) <> (hour(ts_ist - INTERVAL '330 minutes')<4)) utc_rows_night_flag_would_flip,
 (SELECT count(*) FROM refunds WHERE order_id NOT IN (SELECT order_id FROM orders)) orphan_refunds"""))

# Unit economics by hour band x city (since launch); night store cost sits in the 00-04 band
eco = q("""WITH x AS (SELECT city, hr//4*4 AS band, count(*) orders, sum(gmv) gmv, sum(discount) discount,
   sum(net_rev) net_rev, sum(rider_cost) rider, sum(packaging) packaging, sum(refund) refund
  FROM orders WHERE since_launch GROUP BY ALL),
 s AS (SELECT city, 2300.0*count(*)*56 store FROM stores WHERE night_enabled GROUP BY city)
 SELECT x.*, CASE WHEN band=0 THEN store ELSE 0 END store_cost FROM x JOIN s USING(city)""")
def margin(keys):
    g = eco.groupby(keys)[['orders','gmv','discount','net_rev','rider','packaging','store_cost','refund']].sum()
    n = g.orders
    r = pd.DataFrame({'orders': n, 'gmv': g.gmv/n, 'discount': g.discount/n, 'net_revenue': g.net_rev/n,
        'rider': g.rider/n, 'packaging': g.packaging/n, 'store': g.store_cost/n})
    r['margin'] = r.net_revenue - r.rider - r.packaging - r.store
    r['margin_if_refunds_deducted'] = r.margin - g.refund/n
    return r.round(2).reset_index()
show("Margin per order by hour band (start hour)", margin(['band']))
show("Margin per order by hour band and city", margin(['band','city']))

# ---------- experiment ----------
u = q("""SELECT e.customer_id, e.experiment_group grp, c.city, datediff('day', c.signup_date, DATE '2026-09-28') tenure,
  count(o.order_id) FILTER (WHERE NOT since_launch) pre_orders,
  count(o.order_id) FILTER (WHERE since_launch AND is_night) night_orders,
  count(o.order_id) FILTER (WHERE since_launch AND NOT is_night) day_orders,
  count(o.order_id) FILTER (WHERE since_launch) all_orders,
  coalesce(sum(gmv) FILTER (WHERE since_launch AND is_night),0) night_gmv,
  coalesce(sum(net_rev-rider_cost-packaging) FILTER (WHERE since_launch AND is_night),0) night_margin,
  coalesce(sum(net_rev-rider_cost-packaging) FILTER (WHERE since_launch),0) total_margin
 FROM exp e JOIN read_csv('data/raw/customers.csv') c USING(customer_id)
 LEFT JOIN orders o USING(customer_id) GROUP BY ALL ORDER BY e.customer_id""")
u['night_converted'] = (u.night_orders > 0).astype(float)
u['pre_active'] = (u.pre_orders > 0).astype(float)
f, c = u[u.grp=='free_delivery'], u[u.grp=='control']

def compare(name, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a.mean()-b.mean(); se = np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    return dict(metric=name, control=b.mean(), free=a.mean(), diff=d, ci_low=d-1.96*se, ci_high=d+1.96*se,
                lift_pct=100*d/b.mean(), p=2*stats.norm.sf(abs(d/se)))
def ratio(name, num, den):
    """per-order metric; delta method, because one user's orders are not independent"""
    def est(g):
        x, y = g[num], g[den]; r = x.sum()/y.sum()
        return r, (x-r*y).var(ddof=1)/(len(g)*y.mean()**2)
    (a, va), (b, vb) = est(f), est(c); d = a-b; se = np.sqrt(va+vb)
    return dict(metric=name, control=b, free=a, diff=d, ci_low=d-1.96*se, ci_high=d+1.96*se,
                lift_pct=100*d/b, p=2*stats.norm.sf(abs(d/se)))

srm = stats.chisquare([len(c), len(f)])
show("Randomisation: group size", pd.DataFrame([dict(control=len(c), free=len(f), srm_p=srm.pvalue)]))
show("Randomisation: balance before launch", pd.DataFrame(
    [compare(m, f[m], c[m]) for m in ['pre_orders','pre_active','tenure']]).round(4))
city_p = stats.chi2_contingency(pd.crosstab(u.grp, u.city)).pvalue
out.append(f"City mix chi-square p = {city_p:.3f}\n")
res = [compare(lbl, f[m], c[m]) for lbl, m in [('Night conversion','night_converted'),('Night orders per user','night_orders'),
   ('Day orders per user','day_orders'),('All orders per user','all_orders'),
   ('Night contribution per user (before store cost)','night_margin'),('Total contribution per user (before store cost)','total_margin')]]
res += [ratio('Night AOV','night_gmv','night_orders'), ratio('Night contribution per night order (before store cost)','night_margin','night_orders')]
res = pd.DataFrame(res); res.to_csv('data/experiment.csv', index=False)
show("Experiment effects", res.round(4))
# sensitivity: only users who ordered before launch (restores like-for-like activity)
show("Sensitivity: pre-launch active users only", pd.DataFrame(
    [compare(m, f[f.pre_active==1][m], c[c.pre_active==1][m]) for m in ['night_converted','night_orders','total_margin']]).round(4))

w = q("""SELECT customer_id, ((ts_ist::DATE - DATE '2026-09-28')//7)+1 wk, count(*) n FROM orders
 WHERE since_launch AND is_night GROUP BY ALL""")
weekly = []
for k in range(1, 9):
    s = u.customer_id.map(w[w.wk==k].set_index('customer_id').n).fillna(0)
    weekly.append(compare(f"week {k}", s[u.grp=='free_delivery'], s[u.grp=='control']))
    u[f'w{k}'] = s
weekly = pd.DataFrame(weekly); weekly.to_csv('data/weekly_lift.csv', index=False)
show("Novelty: night orders per user by week", weekly.round(4))
# per-user change: weeks 5-8 minus weeks 1-4, then compare groups
u['late_minus_early'] = u[[f'w{k}' for k in range(5,9)]].sum(axis=1) - u[[f'w{k}' for k in range(1,5)]].sum(axis=1)
f, c = u[u.grp=='free_delivery'], u[u.grp=='control']
show("Novelty test (weeks 5-8 minus 1-4)", pd.DataFrame([compare('change', f.late_minus_early, c.late_minus_early)])[['diff','ci_low','ci_high','p']].round(4))

# ---------- bonus ----------
# Do night users order more by day? Compare PRE-launch ordering, so night delivery cannot have caused it
u['night_user'] = u.night_orders > 0
show("Bonus: night users vs others", u.groupby('night_user')[['pre_orders','day_orders']].mean().round(3).reset_index())

# Bonus: 4-week forecast = recent level (mean of last 4 weeks) x weekday factor; backtest on the last 2 weeks
d = q("SELECT ts_ist::DATE d, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1 ORDER BY 1")
d['d'] = pd.to_datetime(d.d); s = d.set_index('d').n
def forecast(train, days):
    recent = train.tail(28); fac = recent.groupby(recent.index.dayofweek).mean()/recent.mean()
    idx = pd.date_range(train.index[-1]+pd.Timedelta('1D'), periods=days)
    return pd.Series(recent.mean()*fac.reindex(idx.dayofweek).values, index=idx)
test = s.tail(14); mape = (abs(forecast(s.iloc[:-14], 14)-test)/test).mean()*100
fc = forecast(s, 28); fc.rename('forecast').round(0).rename_axis('date').to_csv('data/forecast.csv')
weekly_fc = fc.resample('7D').sum().round(0)
show(f"Bonus: night forecast (2-week backtest MAPE {mape:.1f}%)", pd.DataFrame({'week_starting': weekly_fc.index.date, 'night_orders': weekly_fc.values}))
show("Weekly night orders (actual)", s.resample('7D').sum().reset_index())

db.execute("COPY (SELECT order_id,customer_id,city,ts_ist,hr,is_night,week,grp,gmv,discount,delivery_fee,refund,on_time,net_rev,rider_cost,packaging,since_launch,store_id FROM orders) TO 'data/orders.parquet' (COMPRESSION zstd)")
import os; os.makedirs('outputs', exist_ok=True)
open('outputs/results.md','w').write("\n".join(out))

