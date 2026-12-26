"""Independent pandas re-computation of key answers (does not use the SQL)."""
import pandas as pd
o = pd.read_csv('data/raw/orders.csv')
ts = pd.to_datetime(o.created_at.str.replace('T',' ').str.rstrip('Z'))
o['ts'] = ts.where(o.source_system=='app', ts + pd.Timedelta('330min'))
assert len(o) - len(o.drop_duplicates(['order_id','status'])) == 3702
o = o.drop_duplicates(['order_id','status']); o = o[~o.is_test]
d = o[o.status=='DELIVERED']; assert len(d) == 316981
s = d[d.ts >= '2026-09-28']; night = s.ts.dt.hour < 4
assert round(100*night.mean(), 2) == 16.89
ref = o[o.status=='REFUNDED']; ref = (-ref.gmv).groupby(ref.order_id.str.removesuffix('-R')).sum()
r = s.order_id.map(ref).fillna(0)
assert round(100*r[night].sum()/s.gmv[night].sum(), 3) == 2.719
rider = s.ts.dt.hour.map(pd.read_csv('data/raw/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order)
cm = .22*(s.gmv-s.discount) + s.delivery_fee - rider - 7
assert round((cm[night].sum() - 2300*16*56)/night.sum(), 2) == -21.52
print('all checks passed')

# the SQL pipeline output must agree with pandas
import duckdb
n, share = duckdb.sql("select count(*), round(100*avg(is_night::int),2) from 'data/orders.parquet' where since_launch").fetchall()[0]
assert (n, share) == (len(s), round(100*night.mean(), 2)), f'SQL differs from pandas: {n}, {share}. Re-run analysis.py'
print('SQL output matches pandas')
