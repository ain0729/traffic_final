from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
from itertools import combinations
P=Path(__file__).resolve().parent.parent/'data'
raw=pd.read_csv(P/'한국도로교통공단_일자별 시군구별 교통사고 통계_20251231.csv',encoding='cp949')
raw['date']=pd.to_datetime(dict(year=2025,month=raw['발생월'],day=raw['발생일']))
d=raw.groupby('date')[['사고건수','사망자수']].sum().reindex(pd.date_range('2025-01-01','2025-12-31'),fill_value=0).rename(columns={'사고건수':'accidents','사망자수':'deaths'}).rename_axis('date').reset_index()
d['month']=d.date.dt.month; d['weekday']=d.date.dt.dayofweek; d['season']=d.month.map({1:'winter',2:'winter',3:'spring',4:'spring',5:'spring',6:'summer',7:'summer',8:'summer',9:'autumn',10:'autumn',11:'autumn',12:'winter'})
print('totals',d[['accidents','deaths']].sum(), 'zero days',sum(d.accidents==0))
results=[]
for col in ['month','season','weekday']:
 g=d.groupby(col).accidents
 print(col,g.agg(['size','sum','mean','std']).to_string())
 h,p=stats.kruskal(*[x.values for _,x in g]); print('KW',h,p,'eps2',(h-g.ngroups+1)/(len(d)-g.ngroups));results.append([col,'Kruskal-Wallis',h,p])
 if col=='weekday': continue
 model=smf.ols(f'accidents ~ C({col}) + C(weekday)',d).fit(cov_type='HAC',cov_kwds={'maxlags':7})
 print(model.wald_test_terms(scalar=True).table)
 w=model.wald_test_terms(scalar=True).table.loc[f'C({col})'];results.append([col,'OLS weekday adjusted HAC7 Wald',float(w.statistic),float(w.pvalue)])
 if col=='season':
  pairs=[]
  for (a,x),(b,y) in combinations(g,2):
   u,p=stats.mannwhitneyu(x,y,alternative='two-sided');pairs.append([a,b,u,p])
  pairs=pd.DataFrame(pairs,columns=['season1','season2','U','p']);pairs['p_holm']=multipletests(pairs.p,method='holm')[1];print(pairs.to_string(index=False));pairs.to_csv(P/'hypothesis4_posthoc.csv',index=False,encoding='utf-8-sig')
for col in ['month','season']:
 s=d.groupby(col)[['accidents','deaths']].sum(); expected=s.accidents/s.accidents.sum()*s.deaths.sum(); test=stats.chisquare(s.deaths,expected); print('death rate poisson',col,test);results.append([col,'Pearson Poisson deaths offset accidents',test.statistic,test.pvalue]);print(s.assign(rate=s.deaths/s.accidents*100))
print('lag1',d.accidents.autocorr())
pd.DataFrame(results,columns=['factor','test','statistic','p']).to_csv(P/'hypothesis4_tests.csv',index=False,encoding='utf-8-sig')
d.to_csv(P/'hypothesis4_daily.csv',index=False,encoding='utf-8-sig')
