import numpy as np
import pandas as pd

from common import COUNTS, DATA, KEYS, SEASON, YEARS, read_accident_daily

panel = pd.read_csv(DATA / 'traffic_population_2023_2025.csv')
monthly, national = [], []

for year in YEARS:
    a = panel[panel['연도'] == year]
    d = read_accident_daily(year)
    assert not d.duplicated(KEYS + ['발생월', '발생일']).any()
    pop = a.drop(columns=COUNTS + ['사고율', '치사율'])
    d = d.merge(pop[KEYS], on=KEYS, validate='many_to_one', how='left', indicator=True)
    assert d['_merge'].eq('both').all(), f'{year} 인구와 매칭되지 않는 지역이 있습니다'

    pd.testing.assert_frame_equal(d.groupby(KEYS)[COUNTS].sum().sort_index(),
                                  a.set_index(KEYS)[COUNTS].sort_index())

    m = pop.merge(pd.DataFrame({'발생월': range(1, 13)}), how='cross').merge(
        d.groupby(KEYS + ['발생월'])[COUNTS].sum().reset_index(), on=KEYS + ['발생월'], how='left', validate='one_to_one')
    m[COUNTS] = m[COUNTS].fillna(0).astype(int)
    m['월일수'] = pd.to_datetime(dict(year=year, month=m['발생월'], day=1)).dt.days_in_month
    m['계절'] = m['발생월'].map(SEASON)
    m['사고율'] = m['사고건수'] / m['총인구수'] * 10000
    m['치사율'] = m['사망자수'] / m['사고건수'].replace(0, np.nan) * 100
    m['일평균사고건수'] = m['사고건수'] / m['월일수']
    monthly.append(m)

    n = m.groupby(['연도', '발생월', '월일수', '계절'], as_index=False)[COUNTS].sum()
    n['일평균사고건수'] = n['사고건수'] / n['월일수']
    n['치사율'] = n['사망자수'] / n['사고건수'] * 100
    national.append(n)

for name, frames in [('traffic_population_monthly_2023_2025', monthly), ('traffic_monthly_national_2023_2025', national)]:
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(DATA / f'{name}.csv', index=False, encoding='utf-8-sig')
    print(name, out.shape)
