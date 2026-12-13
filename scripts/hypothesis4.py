from itertools import combinations

import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests

from common import DATA, YEARS, read_accident_daily

SEASON_EN = {1: 'winter', 2: 'winter', 3: 'spring', 4: 'spring', 5: 'spring', 6: 'summer',
             7: 'summer', 8: 'summer', 9: 'autumn', 10: 'autumn', 11: 'autumn', 12: 'winter'}
daily, results, posthoc = [], [], []

for year in YEARS:
    raw = read_accident_daily(year)
    d = (raw.groupby('날짜')[['사고건수', '사망자수']].sum()
         .reindex(pd.date_range(f'{year}-01-01', f'{year}-12-31'), fill_value=0)
         .rename(columns={'사고건수': 'accidents', '사망자수': 'deaths'}).rename_axis('date').reset_index())
    d['month'] = d.date.dt.month
    d['weekday'] = d.date.dt.dayofweek
    d['season'] = d.month.map(SEASON_EN)
    d.insert(0, 'year', year)
    daily.append(d)
    print(year, '합계', d[['accidents', 'deaths']].sum().to_dict(), '사고 0건인 날', int((d.accidents == 0).sum()),
          '1일 전 자기상관', round(d.accidents.autocorr(), 3))

    for col in ['month', 'season', 'weekday']:
        g = d.groupby(col).accidents
        h, p = stats.kruskal(*[x.values for _, x in g])
        results.append([year, col, 'Kruskal-Wallis', h, p])
        if col == 'weekday':
            continue

        model = smf.ols(f'accidents ~ C({col}) + C(weekday)', d).fit(cov_type='HAC', cov_kwds={'maxlags': 7})
        w = model.wald_test_terms(scalar=True).table.loc[f'C({col})']
        results.append([year, col, 'OLS weekday adjusted HAC7 Wald', float(w.statistic), float(w.pvalue)])
        if col == 'season':
            pairs = []
            for (a, x), (b, y) in combinations(g, 2):
                u, p = stats.mannwhitneyu(x, y, alternative='two-sided')
                pairs.append([year, a, b, u, p])
            pairs = pd.DataFrame(pairs, columns=['year', 'season1', 'season2', 'U', 'p'])
            pairs['p_holm'] = multipletests(pairs.p, method='holm')[1]
            posthoc.append(pairs)

    for col in ['month', 'season']:
        s = d.groupby(col)[['accidents', 'deaths']].sum()
        expected = s.accidents / s.accidents.sum() * s.deaths.sum()
        test = stats.chisquare(s.deaths, expected)
        results.append([year, col, 'Pearson Poisson deaths offset accidents', test.statistic, test.pvalue])

tests = pd.DataFrame(results, columns=['year', 'factor', 'test', 'statistic', 'p'])
print(tests.to_string(index=False))
tests.to_csv(DATA / 'hypothesis4_tests.csv', index=False, encoding='utf-8-sig')
pd.concat(posthoc).to_csv(DATA / 'hypothesis4_posthoc.csv', index=False, encoding='utf-8-sig')
pd.concat(daily).to_csv(DATA / 'hypothesis4_daily.csv', index=False, encoding='utf-8-sig')
