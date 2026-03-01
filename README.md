# 📊 Fin-Checker — 한국 기업 금융 데이터 확인기

간단한 CLI/웹 도구로 한국 기업 밸류에이션과 실시간 환율을 확인합니다.

## 기능

### 1. 한국 기업 밸류 확인
- 종목코드 또는 이름으로 검색
- 현재가, 시가총액, PER, PBR, 배당수익률
- 52주 고가/저가
- 외국인/기관 지분율

### 2. 환율 변환기
- 원(KRW) ↔ 달러(USD) ↔ 엔(JPY) ↔ 위안(CNY)
- 실시간 환율 (ExchangeRate API)
- 양방향 변환

## 설치

```bash
pip install -r requirements.txt
```

## 사용법

### CLI 모드
```bash
# 기업 밸류 확인
python fin_checker.py stock 005930       # 삼성전자
python fin_checker.py stock 삼성전자      # 이름으로도 검색 가능

# 환율 변환
python fin_checker.py fx 1000000 KRW USD  # 100만원 → 달러
python fin_checker.py fx 100 USD KRW      # 100달러 → 원
python fin_checker.py fx 10000 JPY KRW    # 10000엔 → 원

# 환율 테이블
python fin_checker.py rates               # 원 기준 전체 환율표
```

### 웹 모드 (Flask)
```bash
python app.py
# http://localhost:5050 에서 접속
```

## 데이터 소스
- 한국 주식: 네이버 증권 스크래핑 (무료, API 키 불필요)
- 환율: ExchangeRate-API (무료 티어, 일 1500건)

## 라이선스
MIT
