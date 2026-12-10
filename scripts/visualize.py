from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import seaborn as sns
import pandas as pd
ROOT=Path(__file__).resolve().parent.parent; P=ROOT/'data'; F=ROOT/'results'/'figures'; F.mkdir(parents=True,exist_ok=True)
sns.set_theme(style='whitegrid'); fonts={f.name for f in font_manager.fontManager.ttflist}
for name in ['Malgun Gothic','AppleGothic','NanumGothic','Noto Sans CJK KR','Noto Sans CJK JP']:
 if name in fonts: plt.rcParams['font.family']=name; break
else: print('경고: 한글 폰트를 설치하세요.')
plt.rcParams['axes.unicode_minus']=False
A=pd.read_csv(P/'traffic_population_2025.csv'); A['지역']=A['시도']+' '+A['시군구']; M=pd.read_csv(P/'traffic_population_monthly_2025.csv'); N=pd.read_csv(P/'traffic_monthly_national_2025.csv'); D=pd.read_csv(P/'hypothesis4_daily.csv')
def start(size=(9,5)): plt.figure(figsize=size)
def finish(name,title,x='',y=''):
 plt.title(title); plt.xlabel(x); plt.ylabel(y); plt.tight_layout(); plt.savefig(F/f'{name}.png',dpi=180,bbox_inches='tight'); plt.close()
start(); sns.regplot(data=A,x='총인구수',y='사고건수',scatter_kws={'alpha':.55}); finish('01_scatter','인구수와 교통사고 발생 건수','인구수(명)','사고건수(건)')
for k,df in [('02_top10',A.nlargest(10,'사고율')),('03_bottom10',A.nsmallest(10,'사고율'))]:
 start(); plt.barh(df['지역'],df['사고율']); plt.gca().invert_yaxis(); plt.axvline(A['사고건수'].sum()/A['총인구수'].sum()*10000,linestyle='--',label='전국 사고율'); plt.legend(); finish(k,'지역별 사고율 '+('상위 10개' if 'top' in k else '하위 10개'),'인구 1만 명당 사고건수','지역')
start(); plt.boxplot(A['사고율']); finish('04_iqr','지역별 사고율 분포 및 이상치','','인구 1만 명당 사고건수')
start(); plt.boxplot([A.loc[(A['사고건수']>=50) & (A['인구규모']==g),'치사율'] for g in ['소','중','대']]); plt.xticks([1,2,3],['소','중','대']); finish('05_population_fatality','인구 규모별 치사율 (사고 50건 이상)','인구 규모','사고 100건당 사망자 수')
start((9,7)); sns.heatmap(A[['총인구수','고령인구비율','사고건수','사망자수','사고율','치사율']].corr(),annot=True,fmt='.2f',vmin=-1,vmax=1,center=0,cmap='vlag'); finish('06_correlation','변수 간 피어슨 상관계수')
for k,col,title,y in [('07_monthly_count','사고건수','월별 사고 발생 건수','사고건수(건)'),('08_monthly_daily','일평균사고건수','월별 일평균 사고 발생 건수','일평균 사고건수(건)'),('10_monthly_fatality','치사율','월별 치사율','사고 100건당 사망자 수')]:
 start(); plt.plot(N['발생월'],N[col],marker='o'); plt.xticks(range(1,13)); finish(k,title,'월',y)
s=N.groupby('계절')[['사고건수','월일수']].sum(); start(); (s['사고건수']/s['월일수']).reindex(['봄','여름','가을','겨울']).plot.bar(rot=0); finish('09_season','계절별 일평균 사고건수','계절','일평균 사고건수(건)')
start(); w=D.groupby('weekday').accidents.mean(); w.index=list('월화수목금토일'); w.plot.bar(rot=0); finish('11_weekday','요일별 일평균 사고건수','요일','일평균 사고건수(건)')
r=M.groupby(['시도','발생월'])[['사고건수','총인구수']].sum(); rate=(r['사고건수']/r['총인구수']*10000).unstack(); start((12,8)); sns.heatmap(rate,annot=True,fmt='.1f'); finish('12_region_month','시도별 월간 사고율 (인구 1만 명당)','월','시도')
