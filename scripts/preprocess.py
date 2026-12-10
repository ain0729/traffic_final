from pathlib import Path
import pandas as pd
import numpy as np

BASE = Path(__file__).resolve().parent.parent / 'data'
accident_path = BASE / '한국도로교통공단_시도 시군구별 교통사고 통계_20251231 (1).csv'
population_path = BASE / '101_DT_1B04006_Y_2025.csv'
keys = ['시도', '시군구']
a = pd.read_csv(accident_path, encoding='cp949')
p = pd.read_csv(population_path, encoding='cp949', skiprows=2)
a = a.drop_duplicates().copy()
p = p.drop_duplicates().copy()
assert not a.isnull().any().any() and not p.isnull().any().any(), '결측치 확인 필요'
assert p['시점'].eq(2025).all()
p = p.rename(columns={'C행정구역(시군구)별':'행정구역코드','행정구역(시군구)별':'시군구','총인구수 (명)':'인구수'})
p['행정구역코드'] = p['행정구역코드'].str.lstrip("'")
p['시군구'] = p['시군구'].str.strip()
assert not p.duplicated(['행정구역코드','연령별']).any()
province = dict(zip(['11','26','27','28','29','30','31','36','41','51','43','44','52','46','47','48','50'], ['서울','부산','대구','인천','광주','대전','울산','세종','경기','강원','충북','충남','전북','전남','경북','경남','제주']))
p['시도'] = p['행정구역코드'].str[:2].map(province)
national = int(p.loc[p['행정구역코드'].eq('00') & p['연령별'].eq('계'),'인구수'].iloc[0])
# 전체 연령 합계 행과 65세 이상 개별 연령을 별도로 집계
age = pd.to_numeric(p['연령별'].str.extract(r'^(\d+)세')[0], errors='coerce')
assert p['인구수'].ge(0).all() and p['인구수'].mod(1).eq(0).all()
totals = p.loc[p['연령별'].eq('계') & p['행정구역코드'].str.len().eq(5), ['행정구역코드','시도','시군구','인구수']].rename(columns={'인구수':'총인구수'})
elderly = p.loc[age.ge(65)].groupby('행정구역코드')['인구수'].sum().rename('고령인구수')
totals = totals.merge(elderly, on='행정구역코드', validate='one_to_one')
totals['시군구'] = totals['시군구'].replace({'세종특별자치시':'세종시','창원시(통합)':'창원시'})
for k in keys: a[k] = a[k].str.strip()
# 사고 데이터의 지역 키에 해당하는 인구 행만 선택: 일반구/출장소 중복 집계 방지
selected = totals.merge(a[keys], on=keys, how='inner', validate='many_to_one')
assert not selected.duplicated(keys).any(), '인구 지역 키 중복 확인 필요'
merged = a.merge(selected, on=keys, how='left', validate='one_to_one', indicator=True)
assert merged['_merge'].eq('both').all(), merged.loc[merged['_merge'].ne('both'),keys]
merged = merged.drop(columns='_merge')
assert merged['총인구수'].sum() == national, '전국 인구 합계 불일치'
assert merged['고령인구수'].sum() == p.loc[p['행정구역코드'].eq('00') & age.ge(65),'인구수'].sum()
assert merged['총인구수'].gt(0).all()
for c in ['총인구수','고령인구수']: merged[c] = merged[c].astype('int64')
merged['사고율'] = merged['사고건수'] / merged['총인구수'] * 10000
merged['치사율'] = merged['사망자수'] / merged['사고건수'].replace(0,np.nan) * 100
merged['고령인구비율'] = merged['고령인구수'] / merged['총인구수'] * 100
merged['인구규모'] = np.where(merged['총인구수'] >= 500000, '대', np.where(merged['총인구수'] >= 100000, '중', '소'))
merged.to_csv(BASE / 'traffic_population_2025.csv', index=False, encoding='utf-8-sig')
print('원본 사고:', a.shape, '인구:', p.shape, '병합:', merged.shape)
print(merged[['총인구수','고령인구수','사고건수','사망자수','중상자수']].sum())
print('결측치:', merged.isna().sum().sum(), '지역 중복:', merged.duplicated(keys).sum())
print(merged['인구규모'].value_counts())
print(merged.head(3).to_string(index=False))
