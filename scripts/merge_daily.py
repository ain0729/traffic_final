from pathlib import Path
import pandas as pd
import numpy as np
P=Path(__file__).resolve().parent.parent/'data'
keys=['시도','시군구']; counts=['사고건수','사망자수','중상자수','경상자수','부상신고자수']
a=pd.read_csv(P/'traffic_population_2025.csv'); d=pd.read_csv(P/'한국도로교통공단_일자별 시군구별 교통사고 통계_20251231.csv',encoding='cp949')
assert not d.isna().any().any() and not d.duplicated(keys+['발생월','발생일']).any()
d['날짜']=pd.to_datetime(dict(year=2025,month=d['발생월'],day=d['발생일']))
pop=a.drop(columns=counts+['사고율','치사율']); d=d.merge(pop,on=keys,validate='many_to_one',how='left',indicator=True); assert d['_merge'].eq('both').all(); d=d.drop(columns='_merge')
pd.testing.assert_frame_equal(d.groupby(keys)[counts].sum().sort_index(),a.set_index(keys)[counts].sort_index())
m=pop.merge(pd.DataFrame({'발생월':range(1,13)}),how='cross').merge(d.groupby(keys+['발생월'])[counts].sum().reset_index(),on=keys+['발생월'],how='left',validate='one_to_one'); m[counts]=m[counts].fillna(0).astype(int)
season={1:'겨울',2:'겨울',3:'봄',4:'봄',5:'봄',6:'여름',7:'여름',8:'여름',9:'가을',10:'가을',11:'가을',12:'겨울'}
m['월일수']=pd.to_datetime(dict(year=2025,month=m['발생월'],day=1)).dt.days_in_month; m['계절']=m['발생월'].map(season); m['사고율']=m['사고건수']/m['총인구수']*10000; m['치사율']=m['사망자수']/m['사고건수'].replace(0,np.nan)*100; m['일평균사고건수']=m['사고건수']/m['월일수']
n=m.groupby(['발생월','월일수','계절'],as_index=False)[counts].sum(); n['일평균사고건수']=n['사고건수']/n['월일수']; n['치사율']=n['사망자수']/n['사고건수']*100
for name,df in [('traffic_population_daily_2025',d),('traffic_population_monthly_2025',m),('traffic_monthly_national_2025',n)]: df.to_csv(P/f'{name}.csv',index=False,encoding='utf-8-sig')
