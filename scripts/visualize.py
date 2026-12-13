import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from common import DATA, FIGURES, SIZE_ORDER, YEARS, set_korean_font

FIGURES.mkdir(parents=True, exist_ok=True)
sns.set_theme(style='whitegrid')
set_korean_font()
COLORS = dict(zip(YEARS, sns.color_palette('deep', len(YEARS))))

A = pd.read_csv(DATA / 'traffic_population_2023_2025.csv')
A['지역'] = A['시도'] + ' ' + A['시군구']
M = pd.read_csv(DATA / 'traffic_population_monthly_2023_2025.csv')
N = pd.read_csv(DATA / 'traffic_monthly_national_2023_2025.csv')
D = pd.read_csv(DATA / 'hypothesis4_daily.csv')
PERIOD = f'{YEARS[0]}~{YEARS[-1]}'


def start(size=(9, 5)):
    plt.figure(figsize=size)


def finish(name, title, x='', y=''):
    plt.title(title)
    plt.xlabel(x)
    plt.ylabel(y)
    plt.tight_layout()
    plt.savefig(FIGURES / f'{name}.png', dpi=180, bbox_inches='tight')
    plt.close()


def year_lines(name, col, title, y):
    start()
    for year in YEARS:
        s = N[N['연도'] == year]
        plt.plot(s['발생월'], s[col], marker='o', label=year, color=COLORS[year])
    plt.xticks(range(1, 13))
    plt.legend(title='연도')
    finish(name, title, '월', y)

fig, axes = plt.subplots(1, len(YEARS), figsize=(14, 4.5), sharex=True, sharey=True)
for ax, year in zip(axes, YEARS):
    x = A[A['연도'] == year]
    sns.regplot(data=x, x='총인구수', y='사고건수', ax=ax, color=COLORS[year], scatter_kws={'alpha': .55})
    ax.set_title(f'{year}년 (피어슨 r = {x["총인구수"].corr(x["사고건수"]):.3f})')
    ax.set_xlabel('인구수(명)')
    ax.set_ylabel('사고건수(건)' if ax is axes[0] else '')
fig.suptitle('인구수와 교통사고 발생 건수')
fig.tight_layout()
fig.savefig(FIGURES / '01_scatter.png', dpi=180, bbox_inches='tight')
plt.close(fig)

rate = A.pivot(index='지역', columns='연도', values='사고율')
national_rate = A['사고건수'].sum() / A['총인구수'].sum() * 10000
for name, title, order in [('02_top10', '상위 10개', False), ('03_bottom10', '하위 10개', True)]:
    mean = rate.mean(axis=1).sort_values(ascending=order).head(10)
    start()
    plt.barh(mean.index, mean.values, color='lightgray', label=f'{PERIOD} 평균')
    for year in YEARS:
        plt.scatter(rate.loc[mean.index, year], mean.index, color=COLORS[year], zorder=3, label=f'{year}년')
    plt.gca().invert_yaxis()
    plt.axvline(national_rate, linestyle='--', color='gray', label=f'전국 사고율({PERIOD} 통합)')
    plt.legend(loc='upper left', bbox_to_anchor=(1.01, 1))
    finish(name, f'지역별 사고율 {title} ({PERIOD} 평균 기준)', '인구 1만 명당 사고건수', '지역')

start()
sns.boxplot(data=A, x='연도', y='사고율', palette=COLORS, hue='연도', legend=False)
finish('04_iqr', '지역별 사고율 분포 및 이상치', '연도', '인구 1만 명당 사고건수')

start()
sns.boxplot(data=A[A['사고건수'] >= 50], x='인구규모', y='치사율', order=SIZE_ORDER, hue='연도', palette=COLORS)
finish('05_population_fatality', '인구 규모별 치사율 (사고 50건 이상)', '인구 규모', '사고 100건당 사망자 수')

start((9, 7))
sns.heatmap(A[['총인구수', '고령인구비율', '사고건수', '사망자수', '사고율', '치사율']].corr(),
            annot=True, fmt='.2f', vmin=-1, vmax=1, center=0, cmap='vlag')
finish('06_correlation', f'변수 간 피어슨 상관계수 ({PERIOD} 통합)')

year_lines('07_monthly_count', '사고건수', '월별 사고 발생 건수', '사고건수(건)')
year_lines('08_monthly_daily', '일평균사고건수', '월별 일평균 사고 발생 건수', '일평균 사고건수(건)')
year_lines('10_monthly_fatality', '치사율', '월별 치사율', '사고 100건당 사망자 수')

s = N.groupby(['연도', '계절'])[['사고건수', '월일수']].sum()
season = (s['사고건수'] / s['월일수']).unstack('연도').reindex(['봄', '여름', '가을', '겨울'])
start()
season.plot.bar(rot=0, ax=plt.gca(), color=[COLORS[y] for y in YEARS])
finish('09_season', '계절별 일평균 사고건수', '계절', '일평균 사고건수(건)')

w = D.groupby(['weekday', 'year']).accidents.mean().unstack('year')
w.columns.name = '연도'
w.index = list('월화수목금토일')
start()
w.plot.bar(rot=0, ax=plt.gca(), color=[COLORS[y] for y in YEARS])
finish('11_weekday', '요일별 일평균 사고건수', '요일', '일평균 사고건수(건)')

r = M.groupby(['시도', '발생월'])[['사고건수', '총인구수']].sum()
heat = (r['사고건수'] / r['총인구수'] * 10000).unstack()
start((12, 8))
sns.heatmap(heat, annot=True, fmt='.1f')
finish('12_region_month', f'시도별 월간 사고율 ({PERIOD} 평균, 인구 1만 명당)', '월', '시도')

nat = A.groupby('연도')[['총인구수', '사고건수', '사망자수']].sum()
nat['사고율'] = nat['사고건수'] / nat['총인구수'] * 10000
nat['치사율'] = nat['사망자수'] / nat['사고건수'] * 100
fig, axes = plt.subplots(1, 4, figsize=(14, 4))
for ax, (col, title) in zip(axes, [('사고건수', '사고건수(건)'), ('사망자수', '사망자수(명)'),
                                   ('사고율', '사고율(1만 명당)'), ('치사율', '치사율(100건당 사망)')]):
    ax.plot([str(y) for y in nat.index], nat[col], marker='o', color='gray')
    for year, v in nat[col].items():
        ax.annotate(f'{v:.2f}' if col in ('사고율', '치사율') else f'{v:,.0f}', (str(year), v),
                    textcoords='offset points', xytext=(0, 8), ha='center')
    ax.set_title(title)
    ax.margins(x=0.3)
    pad = (nat[col].max() - nat[col].min()) * 0.4
    ax.set_ylim(nat[col].min() - pad, nat[col].max() + pad)
fig.suptitle('전국 연도별 추이 (y축은 변화가 보이도록 일부 구간만 표시)')
fig.tight_layout()
fig.savefig(FIGURES / '13_yearly_trend.png', dpi=180, bbox_inches='tight')
plt.close(fig)

first, last = YEARS[0], YEARS[-1]
start((6.5, 6.5))
plt.scatter(rate[first], rate[last], alpha=.6)
top = max(rate[first].max(), rate[last].max()) * 1.05
plt.plot([0, top], [0, top], '--', color='gray', label='y = x')
rho = rate[first].corr(rate[last], method='spearman')
plt.legend()
finish('14_rate_stability', f'지역별 사고율: {first}년 vs {last}년 (스피어만 상관 {rho:.2f})',
       f'{first}년 사고율(1만 명당)', f'{last}년 사고율(1만 명당)')
