import numpy as np
import pandas as pd

from common import DATA, KEYS, RENAME, YEARS, population_path, read_accident_sido

PROVINCE = dict(zip(
    ['11', '26', '27', '28', '29', '30', '31', '36', '41', '51', '43', '44', '52', '46', '47', '48', '50'],
    ['서울', '부산', '대구', '인천', '광주', '대전', '울산', '세종', '경기', '강원', '충북', '충남', '전북', '전남', '경북', '경남', '제주']))


def build_year(year):
    a = read_accident_sido(year)
    p = pd.read_csv(population_path(year), encoding='cp949', skiprows=2).drop_duplicates().copy()
    assert not p.isnull().any().any(), f'{year} 인구 결측치 확인 필요'
    assert p['시점'].eq(year).all()
    p = p.rename(columns={'C행정구역(시군구)별': '행정구역코드', '행정구역(시군구)별': '시군구', '총인구수 (명)': '인구수'})
    p['행정구역코드'] = p['행정구역코드'].str.lstrip("'")
    p['시군구'] = p['시군구'].str.strip()
    assert not p.duplicated(['행정구역코드', '연령별']).any()
    p['시도'] = p['행정구역코드'].str[:2].map(PROVINCE)

    national = int(p.loc[p['행정구역코드'].eq('00') & p['연령별'].eq('계'), '인구수'].iloc[0])
    age = pd.to_numeric(p['연령별'].str.extract(r'^(\d+)세')[0], errors='coerce')
    assert p['인구수'].ge(0).all() and p['인구수'].mod(1).eq(0).all()

    totals = p.loc[p['연령별'].eq('계') & p['행정구역코드'].str.len().eq(5),
                   ['행정구역코드', '시도', '시군구', '인구수']].rename(columns={'인구수': '총인구수'})
    elderly = p.loc[age.ge(65)].groupby('행정구역코드')['인구수'].sum().rename('고령인구수')
    totals = totals.merge(elderly, on='행정구역코드', validate='one_to_one')
    totals['시군구'] = totals['시군구'].replace(RENAME)

    selected = totals.merge(a[KEYS], on=KEYS, how='inner', validate='many_to_one')
    assert not selected.duplicated(KEYS).any(), f'{year} 인구 지역 키 중복 확인 필요'
    merged = a.merge(selected, on=KEYS, how='left', validate='one_to_one', indicator=True)
    assert merged['_merge'].eq('both').all(), merged.loc[merged['_merge'].ne('both'), KEYS]
    merged = merged.drop(columns='_merge')
    assert merged['총인구수'].sum() == national, f'{year} 전국 인구 합계 불일치'
    assert merged['고령인구수'].sum() == p.loc[p['행정구역코드'].eq('00') & age.ge(65), '인구수'].sum()
    assert merged['총인구수'].gt(0).all()
    for c in ['총인구수', '고령인구수']:
        merged[c] = merged[c].astype('int64')

    merged['사고율'] = merged['사고건수'] / merged['총인구수'] * 10000
    merged['치사율'] = merged['사망자수'] / merged['사고건수'].replace(0, np.nan) * 100
    merged['고령인구비율'] = merged['고령인구수'] / merged['총인구수'] * 100
    merged['인구규모'] = np.where(merged['총인구수'] >= 500000, '대', np.where(merged['총인구수'] >= 100000, '중', '소'))
    merged.insert(0, '연도', year)
    return merged


def main():
    panel = pd.concat([build_year(y) for y in YEARS], ignore_index=True)

    regions = panel.groupby('연도')[KEYS].apply(lambda d: set(map(tuple, d.values)))
    assert all(regions[y] == regions[YEARS[0]] for y in YEARS), '연도별 지역 구성이 다릅니다'
    panel.to_csv(DATA / 'traffic_population_2023_2025.csv', index=False, encoding='utf-8-sig')

    print('병합:', panel.shape, '결측치:', panel.isna().sum().sum(), '지역 중복:', panel.duplicated(['연도'] + KEYS).sum())
    print(panel.groupby('연도')[['총인구수', '고령인구수', '사고건수', '사망자수', '중상자수']].sum())
    print(panel.groupby('연도')['인구규모'].value_counts().unstack())

if __name__ == '__main__':
    main()
