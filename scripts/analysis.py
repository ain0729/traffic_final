from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from common import DATA, KEYS, SIZE_ORDER, TABLES, YEARS

TABLES.mkdir(parents=True, exist_ok=True)
a = pd.read_csv(DATA / 'traffic_population_2023_2025.csv')
n = pd.read_csv(DATA / 'traffic_monthly_national_2023_2025.csv')
d = pd.read_csv(DATA / 'hypothesis4_daily.csv')
a['지역'] = a['시도'] + ' ' + a['시군구']
cols = ['총인구수', '고령인구비율', '사고건수', '사망자수', '사고율', '치사율']


def save(df, name):
    df.to_csv(TABLES / f'{name}.csv', index=False, encoding='utf-8-sig')
    print(name, '\n', df.to_string(index=False))


def by_year(fn):
    return pd.concat([fn(a[a['연도'] == y]).assign(연도=y) for y in YEARS], ignore_index=True).pipe(
        lambda df: df[['연도'] + [c for c in df.columns if c != '연도']])

nat = a.groupby('연도')[['총인구수', '사고건수', '사망자수', '중상자수']].sum()
nat['사고율'] = nat['사고건수'] / nat['총인구수'] * 10000
nat['치사율'] = nat['사망자수'] / nat['사고건수'] * 100
for c in ['사고건수', '사망자수', '사고율']:
    nat[f'{c}_전년대비(%)'] = nat[c].pct_change() * 100
save(nat.reset_index(), '연도별_전국')

save(by_year(lambda x: x[cols].describe().rename_axis('통계량').reset_index()), '기초통계')


def hyp1(x):
    rows = []
    for name, fn in [('Pearson', stats.pearsonr), ('Spearman', stats.spearmanr)]:
        r, p = fn(x['총인구수'], x['사고건수'])
        rows.append([name, r, p, 'Y' if r >= 0.7 else 'N'])
    return pd.DataFrame(rows, columns=['검정', '상관계수', 'p값', '채택(r≥0.7)'])
save(by_year(hyp1), '가설1')


def iqr_bounds(x):
    q1, q3 = x['사고율'].quantile([0.25, 0.75])
    return q1, q3, q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)

bounds = by_year(lambda x: pd.DataFrame([dict(zip(['Q1', 'Q3', 'lower', 'upper'], iqr_bounds(x)))]).assign(
    IQR=lambda t: t.Q3 - t.Q1))
save(bounds, 'IQR_기준')
save(by_year(lambda x: x.nlargest(10, '사고율')), '사고율_상위10')
save(by_year(lambda x: x.nsmallest(10, '사고율')), '사고율_하위10')
save(by_year(lambda x: x.loc[~x['사고율'].between(*iqr_bounds(x)[2:])]), 'IQR_이상치')

rate = a.pivot(index='지역', columns='연도', values='사고율')
avg = rate.mean(axis=1).rename('3개년평균사고율').reset_index()
avg['상위10연수'] = (rate.rank(ascending=False) <= 10).sum(axis=1).reindex(avg['지역']).values
avg['하위10연수'] = (rate.rank(ascending=True) <= 10).sum(axis=1).reindex(avg['지역']).values
save(avg.nlargest(10, '3개년평균사고율'), '사고율_3개년평균_상위10')
save(avg.nsmallest(10, '3개년평균사고율'), '사고율_3개년평균_하위10')
stab = [[f'{y1} vs {y2}', *stats.spearmanr(rate[y1], rate[y2])] for y1, y2 in combinations(YEARS, 2)]
save(pd.DataFrame(stab, columns=['연도쌍', '사고율_스피어만', 'p값']), '사고율_연도간상관')


def hyp3_stats(g):
    return g.agg(['size', 'mean', 'median', 'std']).reindex(SIZE_ORDER).rename_axis('인구규모').reset_index()


def hyp3_test(g):
    h, p = stats.kruskal(*[x for _, x in g])
    return pd.DataFrame([['Kruskal-Wallis', h, p]], columns=['검정', '통계량', 'p값'])


def hyp3_posthoc(g):
    pairs = []
    for (x, v), (y, w) in combinations(g, 2):
        u, p = stats.mannwhitneyu(v, w, alternative='two-sided')
        pairs.append([x, y, u, p])
    r = pd.DataFrame(pairs, columns=['그룹1', '그룹2', 'U', 'p'])
    r['Holm_p'] = multipletests(r.p, method='holm')[1]
    return r

save(by_year(lambda x: hyp3_stats(x.query('사고건수 >= 50').groupby('인구규모')['치사율'])), '가설3_그룹통계')
save(by_year(lambda x: hyp3_test(x.query('사고건수 >= 50').groupby('인구규모')['치사율'])), '가설3_검정')
save(by_year(lambda x: hyp3_posthoc(x.query('사고건수 >= 50').groupby('인구규모')['치사율'])), '가설3_사후검정')

pool = a.groupby(KEYS).agg(사고건수=('사고건수', 'sum'), 사망자수=('사망자수', 'sum'), 평균인구=('총인구수', 'mean')).reset_index()
pool['치사율'] = pool['사망자수'] / pool['사고건수'] * 100
pool['인구규모'] = np.where(pool['평균인구'] >= 500000, '대', np.where(pool['평균인구'] >= 100000, '중', '소'))
gp = pool.query('사고건수 >= 150').groupby('인구규모')['치사율']
save(hyp3_stats(gp), '가설3_3개년합산_그룹통계')
save(hyp3_test(gp), '가설3_3개년합산_검정')
save(hyp3_posthoc(gp), '가설3_3개년합산_사후검정')

save(by_year(lambda x: x[cols].corr().rename_axis('변수').reset_index()), '상관계수')

save(n, '월별통계')
s = n.groupby(['연도', '계절'], as_index=False)[['사고건수', '사망자수', '월일수']].sum()
s['일평균사고건수'] = s['사고건수'] / s['월일수']
s['치사율'] = s['사망자수'] / s['사고건수'] * 100
save(s, '계절별통계')
w = d.groupby(['year', 'weekday']).accidents.agg(['size', 'sum', 'mean']).reset_index().rename(columns={'year': '연도'})
save(w, '요일별통계')
for f in ['hypothesis4_tests', 'hypothesis4_posthoc']:
    save(pd.read_csv(DATA / f'{f}.csv'), f)
