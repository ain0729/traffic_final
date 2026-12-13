from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
RAW = DATA / 'raw'
TABLES = ROOT / 'results' / 'tables'
FIGURES = ROOT / 'results' / 'figures'

YEARS = [2023, 2024, 2025]
KEYS = ['시도', '시군구']
COUNTS = ['사고건수', '사망자수', '중상자수', '경상자수', '부상신고자수']
SEASON = {1: '겨울', 2: '겨울', 3: '봄', 4: '봄', 5: '봄', 6: '여름',
          7: '여름', 8: '여름', 9: '가을', 10: '가을', 11: '가을', 12: '겨울'}
SIZE_ORDER = ['소', '중', '대']

RENAME = {'세종특별자치시': '세종시', '창원시(통합)': '창원시'}


def population_path(year):
    return RAW / f'101_DT_1B04006_Y_{year}.csv'


def normalize_accident(df):
    df = df.copy()
    for k in KEYS:
        df[k] = df[k].str.strip()
    df['시군구'] = df['시군구'].replace(RENAME)
    df.loc[(df['시도'] == '경북') & (df['시군구'] == '군위군'), '시도'] = '대구'
    return df


def read_accident_sido(year):
    df = pd.read_csv(RAW / f'accident_sido_{year}.csv', encoding='cp949').drop_duplicates()
    assert not df.isnull().any().any(), f'{year} 사고 통계 결측치 확인 필요'
    df = normalize_accident(df)
    return df.groupby(KEYS, as_index=False, sort=False)[COUNTS].sum()


def read_accident_daily(year):
    df = pd.read_csv(RAW / f'accident_daily_{year}.csv', encoding='cp949')
    assert not df.isna().any().any(), f'{year} 일별 통계 결측치 확인 필요'
    df = normalize_accident(df)
    df = df.groupby(KEYS + ['발생월', '발생일'], as_index=False, sort=False)[COUNTS].sum()
    df['날짜'] = pd.to_datetime(dict(year=year, month=df['발생월'], day=df['발생일']))
    return df


def set_korean_font():
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    for name in ['Malgun Gothic', 'AppleGothic', 'NanumGothic', 'Noto Sans CJK KR', 'Noto Sans CJK JP']:
        if name in fonts:
            plt.rcParams['font.family'] = name
            break
    else:
        print('경고: 한글 폰트를 설치하세요.')
    plt.rcParams['axes.unicode_minus'] = False
