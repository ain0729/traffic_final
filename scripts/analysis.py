from pathlib import Path
from itertools import combinations
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
ROOT=Path(__file__).resolve().parent.parent; P=ROOT/'data'; T=ROOT/'results'/'tables'; T.mkdir(parents=True,exist_ok=True)
a=pd.read_csv(P/'traffic_population_2025.csv'); n=pd.read_csv(P/'traffic_monthly_national_2025.csv'); d=pd.read_csv(P/'hypothesis4_daily.csv')
def save(df,name): df.to_csv(T/f'{name}.csv',index=False,encoding='utf-8-sig'); print(name,'\n',df.to_string(index=False))
a['지역']=a['시도']+' '+a['시군구']; cols=['총인구수','고령인구비율','사고건수','사망자수','사고율','치사율']
save(a[cols].describe().rename_axis('통계량').reset_index(),'기초통계')
rows=[]
for name,fn in [('Pearson',stats.pearsonr),('Spearman',stats.spearmanr)]:
 r,p=fn(a['총인구수'],a['사고건수']); rows.append([name,r,p])
save(pd.DataFrame(rows,columns=['검정','상관계수','p값']),'가설1')
q1,q3=a['사고율'].quantile([.25,.75]); lo=q1-1.5*(q3-q1); hi=q3+1.5*(q3-q1)
save(a.nlargest(10,'사고율'),'사고율_상위10'); save(a.nsmallest(10,'사고율'),'사고율_하위10'); save(a.loc[~a['사고율'].between(lo,hi)],'IQR_이상치'); save(pd.DataFrame([dict(Q1=q1,Q3=q3,IQR=q3-q1,lower=lo,upper=hi)]),'IQR_기준')
b=a.query('사고건수 >= 50'); g=b.groupby('인구규모')['치사율']; save(g.agg(['size','mean','median','std']).reset_index(),'가설3_그룹통계'); h,p=stats.kruskal(*[x for _,x in g]); save(pd.DataFrame([['Kruskal-Wallis',h,p]],columns=['검정','통계량','p값']),'가설3_검정')
pairs=[]
for (x,v),(y,w) in combinations(g,2):
 u,p=stats.mannwhitneyu(v,w,alternative='two-sided'); pairs.append([x,y,u,p])
r=pd.DataFrame(pairs,columns=['그룹1','그룹2','U','p']); r['Holm_p']=multipletests(r.p,method='holm')[1]; save(r,'가설3_사후검정')
save(a[cols].corr().rename_axis('변수').reset_index(),'상관계수'); save(n,'월별통계')
s=n.groupby('계절',as_index=False)[['사고건수','사망자수','월일수']].sum(); s['일평균사고건수']=s['사고건수']/s['월일수']; s['치사율']=s['사망자수']/s['사고건수']*100; save(s,'계절별통계')
w=d.groupby('weekday').accidents.agg(['size','sum','mean']).reset_index(); save(w,'요일별통계')
for f in ['hypothesis4_tests','hypothesis4_posthoc']:
 save(pd.read_csv(P/f'{f}.csv'),f)
