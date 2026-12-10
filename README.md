# 2025년 교통사고 데이터 분석
팀원: 송아인, 정원영

## 폴더 구조
```
.
├── traffic_analysis.ipynb   통합 노트북 (전처리 → 검정 → 분석 → 시각화를 순서대로 실행)
├── requirements.txt         필요한 패키지
├── data/                    입력·중간 CSV
│   ├── 101_DT_1B04006_Y_2025.csv             원본: 시군구별 주민등록인구
│   ├── traffic_population_2025.csv           메인: 시군구별 사고 + 인구 (229행)
│   ├── traffic_population_daily_2025.csv     일자 × 시군구
│   ├── traffic_population_monthly_2025.csv   시군구 × 월
│   ├── traffic_monthly_national_2025.csv     전국 월별
│   └── hypothesis4_*.csv                     가설 4 입력(daily)·결과(tests, posthoc)
├── scripts/                 노트북과 같은 내용의 스크립트 버전
│   ├── preprocess.py        사고 + 인구 병합 → traffic_population_2025.csv
│   ├── merge_daily.py       일별·월별 집계
│   ├── hypothesis4.py       월·계절·요일별 검정
│   ├── analysis.py          통계 분석 → results/tables
│   ├── visualize.py         그래프 → results/figures
│   └── run_all.py           위 5개를 순서대로 실행
└── results/
    ├── tables/              분석 결과표 (CSV)
    └── figures/             그림 12개 (PNG)
```

## 데이터 흐름
```
사고 통계 CSV 2개 + 주민등록인구 CSV
        ↓ preprocess
traffic_population_2025.csv ─→ merge_daily ─→ daily / monthly / national CSV
        │                              ↓
        │                         hypothesis4 ─→ hypothesis4_*.csv
        ↓                              ↓
        └────────→ analysis (results/tables) · visualize (results/figures)
```

## 실행
먼저 `python -m pip install -r requirements.txt`로 패키지를 설치합니다.

- **노트북**: 프로젝트 루트(이 폴더)에서 `traffic_analysis.ipynb`를 열고 위에서부터 실행합니다. 경로는 노트북을 연 폴더 기준입니다.
- **스크립트**: 어느 폴더에서든 `python scripts/run_all.py`를 실행합니다.

결과는 `results/tables`, `results/figures`에 저장됩니다.
한글 폰트는 Windows 맑은 고딕, macOS AppleGothic, Linux NanumGothic 등을 자동 탐색합니다.

### 원본 CSV
처음부터 다시 만들려면 원본 CSV 3개를 `data/`에 둡니다.

| 파일 | 용도 |
|---|---|
| `101_DT_1B04006_Y_2025.csv` | 주민등록인구 (저장소에 포함) |
| `한국도로교통공단_시도 시군구별 교통사고 통계_20251231 (1).csv` | 전처리(1단계) 입력 |
| `한국도로교통공단_일자별 시군구별 교통사고 통계_20251231.csv` | 일별·월별 병합(2단계), 가설 4(3단계) 입력 |

사고 통계 CSV 2개는 저장소에 포함되어 있지 않습니다. 없으면 노트북은 1~3단계를 건너뛰고, `data/`에 이미 있는 중간 CSV로 분석·시각화(4~5단계)를 실행합니다. 스크립트 버전(`scripts/preprocess.py` 등)은 파일이 없으면 오류로 멈춥니다.

## 해석 주의
- 사고율은 연말 주민등록인구 기준이며 교통량 대비 위험도가 아닙니다.
- 치사율은 사고 100건당 사망자 수입니다. 0건 지역·월은 결측으로 유지합니다.
- 가설 3은 사고 50건 이상 지역만 비교합니다. 사후검정에서 소규모와 중·대규모의 차이는 유의하나 중·대규모 차이는 유의하지 않습니다.
- 가설 4의 월별·계절별 치사율은 개별 5% 검정 기준이며 포아송 가정을 사용합니다. 1년만으로 반복적 계절성을 확정하지 않습니다.
- 요일 통제 HAC 회귀는 사고 발생건수 대상이며 교통량, 날씨, 공휴일은 통제하지 않습니다.
