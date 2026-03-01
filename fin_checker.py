#!/usr/bin/env python3
"""
Fin-Checker — 한국 기업 금융 데이터 확인기 + 환율 변환기
"""

import sys
import json
import requests
from bs4 import BeautifulSoup
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# ─── 종목 이름 → 코드 매핑 (주요 종목) ───
STOCK_MAP = {
    "삼성전자": "005930", "SK하이닉스": "000660", "LG에너지솔루션": "373220",
    "삼성바이오로직스": "207940", "현대차": "005380", "기아": "000270",
    "셀트리온": "068270", "KB금융": "105560", "신한지주": "055550",
    "POSCO홀딩스": "005490", "NAVER": "035420", "카카오": "035720",
    "LG화학": "051910", "삼성SDI": "006400", "현대모비스": "012330",
    "삼성전기": "009150", "삼화콘덴서": "001820", "아비코전자": "036010",
    "아모텍": "052710", "한미반도체": "042700", "리노공업": "058470",
    "이수페타시스": "007660", "두산에너빌리티": "034020", "HD현대일렉트릭": "267260",
    "로보티즈": "108860", "레인보우로보틱스": "277810", "오이솔루션": "138580",
    "라이트론": "069540", "피피아이": "062970", "태광산업": "023150",
    "부국증권": "001270", "동양": "001520", "LG전자": "066570",
    "SK텔레콤": "017670", "KT": "030200", "삼성물산": "028260",
    "한화에어로스페이스": "012450", "한국항공우주": "047810",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}


def resolve_code(query: str) -> str:
    """종목코드 또는 이름을 코드로 변환"""
    if query.isdigit() and len(query) == 6:
        return query
    # 이름 매핑
    if query in STOCK_MAP:
        return STOCK_MAP[query]
    # 부분 매칭
    for name, code in STOCK_MAP.items():
        if query in name:
            return code
    return query  # 그대로 시도


def fetch_stock(code: str) -> dict:
    """네이버 증권에서 종목 정보 스크래핑"""
    url = f"https://finance.naver.com/item/main.naver?code={code}"
    r = requests.get(url, headers=HEADERS, timeout=10)
    r.encoding = "utf-8"
    soup = BeautifulSoup(r.text, "html.parser")

    data = {"code": code}

    # 종목명
    wrap_company = soup.select_one(".wrap_company h2 a")
    if wrap_company:
        data["name"] = wrap_company.text.strip()
    else:
        data["name"] = code

    # 현재가
    blind = soup.select_one(".no_today .blind")
    if blind:
        data["price"] = blind.text.strip()

    # 전일대비
    change_el = soup.select_one(".no_exday .blind")
    if change_el:
        data["change"] = change_el.text.strip()

    import re

    def clean(text):
        """공백/탭/줄바꿈 정리"""
        return re.sub(r'[\t\n\r]+', ' ', text).strip()

    def first_val(text):
        """'10.00배 l 22,080원' → '10.00배'"""
        text = clean(text)
        if ' l ' in text:
            return text.split(' l ')[0].strip()
        return text

    # aside_invest_info 테이블 (인덱스 기반 파싱)
    aside = soup.select(".aside_invest_info table tr")
    for i, tr in enumerate(aside):
        th = tr.select_one("th")
        td = tr.select_one("td")
        if not (th and td):
            continue
        key = th.text.strip()
        val = clean(td.text)

        if "시가총액" in key and "순위" not in key:
            # "1,281조 6,016 억원" → "1,281조 6,016억원"
            m = re.search(r'([\d,]+조[\s]?[\d,]*)\s*억원', val)
            if m:
                data["market_cap"] = m.group(0).replace(' ', '')
            else:
                m2 = re.search(r'([\d,]+)\s*억원', val)
                if m2:
                    data["market_cap"] = m2.group(0).replace(' ', '')
        elif "상장주식수" in key:
            m = re.search(r'([\d,]{5,})', val)
            if m:
                data["shares"] = m.group(1)
        elif "외국인소진율" in key:
            m = re.search(r'([\d.]+%)', val)
            if m:
                data["foreign_ratio"] = m.group(1)
        elif "52주최고" in key or "52주" in key:
            parts = val.split(' l ')
            if len(parts) >= 2:
                data["high_52w"] = parts[0].strip()
                data["low_52w"] = parts[1].strip()
            else:
                data["high_52w"] = first_val(val)
        elif "추정PER" in key:
            data["per_fwd"] = first_val(val)
        elif "PER" in key and "업종" not in key and "추정" not in key:
            data["per"] = first_val(val)
        elif "PBR" in key:
            data["pbr"] = first_val(val)
        elif "배당수익률" in key:
            data["dividend"] = first_val(val)
        elif "동일업종 PER" in key:
            data["sector_per"] = first_val(val)

    return data


def display_stock(data: dict):
    """종목 정보를 터미널에 표시"""
    table = Table(title=f"📊 {data.get('name', '?')} ({data['code']})")
    table.add_column("항목", style="cyan", width=16)
    table.add_column("값", style="white")

    fields = [
        ("현재가", "price"), ("전일대비", "change"),
        ("시가총액", "market_cap"), ("상장주식수", "shares"),
        ("PER (trailing)", "per"), ("PER (forward)", "per_fwd"),
        ("PBR", "pbr"), ("배당수익률", "dividend"),
        ("52주 최고", "high_52w"), ("52주 최저", "low_52w"),
        ("외국인 비율", "foreign_ratio"), ("업종 PER", "sector_per"),
    ]

    for label, key in fields:
        val = data.get(key, "-")
        if val:
            table.add_row(label, str(val))

    console.print(table)


# ─── 환율 ───

FX_API_URL = "https://open.er-api.com/v6/latest"
CURRENCIES = ["KRW", "USD", "JPY", "CNY", "EUR"]


def fetch_rates(base: str = "USD") -> dict:
    """ExchangeRate-API에서 환율 조회 (무료, 키 불필요)"""
    r = requests.get(f"{FX_API_URL}/{base}", timeout=10)
    data = r.json()
    if data.get("result") != "success":
        raise ValueError(f"API 오류: {data}")
    return data["rates"]


def convert_fx(amount: float, from_cur: str, to_cur: str) -> float:
    """환율 변환"""
    from_cur = from_cur.upper()
    to_cur = to_cur.upper()

    if from_cur == to_cur:
        return amount

    rates = fetch_rates(from_cur)
    rate = rates.get(to_cur)
    if rate is None:
        raise ValueError(f"지원하지 않는 통화: {to_cur}")
    return amount * rate


def display_fx(amount: float, from_cur: str, to_cur: str):
    """환율 변환 결과 표시"""
    result = convert_fx(amount, from_cur, to_cur)
    console.print(Panel(
        f"[bold cyan]{amount:,.2f} {from_cur.upper()}[/] → [bold green]{result:,.2f} {to_cur.upper()}[/]",
        title="💱 환율 변환",
        border_style="blue"
    ))
    return result


def display_rates():
    """원 기준 환율표"""
    rates = fetch_rates("KRW")
    table = Table(title="💱 환율표 (KRW 기준)")
    table.add_column("통화", style="cyan")
    table.add_column("1 KRW =", style="white")
    table.add_column("1 외화 = KRW", style="green")

    for cur in ["USD", "JPY", "CNY", "EUR"]:
        rate = rates.get(cur, 0)
        inverse = 1 / rate if rate else 0
        table.add_row(cur, f"{rate:.6f}", f"{inverse:,.2f}")

    console.print(table)


# ─── JSON 출력 (에이전트용) ───

def stock_json(code: str) -> str:
    """종목 정보를 JSON으로 반환 (에이전트 연동용)"""
    data = fetch_stock(code)
    return json.dumps(data, ensure_ascii=False, indent=2)


def fx_json(amount: float, from_cur: str, to_cur: str) -> str:
    """환율 변환 결과를 JSON으로 반환"""
    result = convert_fx(amount, from_cur, to_cur)
    return json.dumps({
        "amount": amount,
        "from": from_cur.upper(),
        "to": to_cur.upper(),
        "result": round(result, 2),
    }, ensure_ascii=False, indent=2)


def rates_json() -> str:
    """환율표를 JSON으로 반환"""
    rates = fetch_rates("KRW")
    filtered = {cur: rates.get(cur) for cur in CURRENCIES if cur != "KRW"}
    return json.dumps(filtered, ensure_ascii=False, indent=2)


# ─── CLI ───

def print_help():
    console.print(Panel(
        "[bold]사용법:[/]\n"
        "  [cyan]stock[/] <종목코드|이름>    종목 밸류 확인\n"
        "  [cyan]fx[/] <금액> <FROM> <TO>     환율 변환\n"
        "  [cyan]rates[/]                     환율표\n"
        "  [cyan]--json[/]                    JSON 출력 모드\n\n"
        "[bold]예시:[/]\n"
        "  python fin_checker.py stock 005930\n"
        "  python fin_checker.py stock 삼성전자\n"
        "  python fin_checker.py fx 1000000 KRW USD\n"
        "  python fin_checker.py rates\n"
        "  python fin_checker.py stock 005930 --json",
        title="📊 Fin-Checker",
        border_style="blue"
    ))


def main():
    args = sys.argv[1:]
    json_mode = "--json" in args
    if json_mode:
        args.remove("--json")

    if not args:
        print_help()
        return

    cmd = args[0].lower()

    if cmd == "stock" and len(args) >= 2:
        code = resolve_code(args[1])
        if json_mode:
            print(stock_json(code))
        else:
            data = fetch_stock(code)
            display_stock(data)

    elif cmd == "fx" and len(args) >= 4:
        amount = float(args[1].replace(",", ""))
        from_cur = args[2]
        to_cur = args[3]
        if json_mode:
            print(fx_json(amount, from_cur, to_cur))
        else:
            display_fx(amount, from_cur, to_cur)

    elif cmd == "rates":
        if json_mode:
            print(rates_json())
        else:
            display_rates()

    else:
        print_help()


if __name__ == "__main__":
    main()
