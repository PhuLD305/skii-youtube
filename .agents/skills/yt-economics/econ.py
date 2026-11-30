#!/usr/bin/env python3
"""econ.py - economic numbers for a script, fetched from the World Bank API (no key) and computed
the way an economist would check them.

    python3 econ.py list                                             # indicator aliases
    python3 econ.py wb gdp_pc --countries VNM,THA,IDN,PHL --from 1990 --to 2023 -o gdp_pc.csv
    python3 econ.py wb NY.GDP.MKTP.KD.ZG --countries VNM --from 2000  # any WDI code works
    python3 econ.py real 15000 --year 2000 --to 2023 --country VNM   # 15.000đ năm 2000 = ? đ năm 2023
    python3 econ.py fx 2.5e15 --year 2010 --country VNM              # đồng -> USD at THAT year's rate
    python3 econ.py cagr 98 4323 --years 1990-2023                   # growth rate, doubling time
    python3 econ.py summary gdp_pc.csv                               # first/last/CAGR per column

`wb` writes the CSV shape chart.py reads (year, one column per country) and prints a short
summary, so the numbers never have to pass through the context as a table. Responses are cached
in ~/.cache/yt-skills/wb for 7 days (--refresh to refetch).

The World Bank revises its data. Every summary prints the database's last-updated date: put
"World Bank WDI, truy cập <ngày>" in the claims ledger, not just "World Bank".
"""
import argparse, csv, hashlib, json, math, os, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://api.worldbank.org/v2"
CACHE = os.path.expanduser("~/.cache/yt-skills/wb")

ALIASES = {
    "gdp": ("NY.GDP.MKTP.CD", "GDP, USD giá hiện hành"),
    "gdp_real": ("NY.GDP.MKTP.KD", "GDP, USD giá cố định 2015"),
    "gdp_pc": ("NY.GDP.PCAP.CD", "GDP bình quân đầu người, USD giá hiện hành"),
    "gdp_pc_real": ("NY.GDP.PCAP.KD", "GDP bình quân đầu người, USD giá cố định 2015"),
    "gdp_pc_ppp": ("NY.GDP.PCAP.PP.KD", "GDP bình quân đầu người, PPP, USD quốc tế cố định 2021"),
    "growth": ("NY.GDP.MKTP.KD.ZG", "Tăng trưởng GDP thực, %/năm"),
    "inflation": ("FP.CPI.TOTL.ZG", "Lạm phát CPI, %/năm"),
    "cpi": ("FP.CPI.TOTL", "Chỉ số giá tiêu dùng (2010 = 100)"),
    "pop": ("SP.POP.TOTL", "Dân số"),
    "exports_pct": ("NE.EXP.GNFS.ZS", "Xuất khẩu hàng hóa & dịch vụ, % GDP"),
    "imports_pct": ("NE.IMP.GNFS.ZS", "Nhập khẩu hàng hóa & dịch vụ, % GDP"),
    "fdi": ("BX.KLT.DINV.CD.WD", "FDI ròng vào, USD"),
    "unemployment": ("SL.UEM.TOTL.ZS", "Thất nghiệp, % lực lượng lao động (ước tính ILO)"),
    "gini": ("SI.POV.GINI", "Hệ số Gini"),
    "poverty": ("SI.POV.DDAY", "Tỷ lệ nghèo, ngưỡng 3 USD/ngày (PPP 2021), %"),
    "manufacturing_pct": ("NV.IND.MANF.ZS", "Công nghiệp chế biến chế tạo, % GDP"),
    "agriculture_pct": ("NV.AGR.TOTL.ZS", "Nông lâm thủy sản, % GDP"),
    "life_exp": ("SP.DYN.LE00.IN", "Tuổi thọ trung bình, năm"),
    "fertility": ("SP.DYN.TFRT.IN", "Tổng tỷ suất sinh, con/phụ nữ"),
    "urban_pct": ("SP.URB.TOTL.IN.ZS", "Dân số đô thị, %"),
    "debt_pct": ("GC.DOD.TOTL.GD.ZS", "Nợ chính phủ trung ương, % GDP"),
    "fx": ("PA.NUS.FCRF", "Tỷ giá chính thức, nội tệ/USD, bình quân năm"),
}
NAMES_VI = {
    "VNM": "Việt Nam", "THA": "Thái Lan", "IDN": "Indonesia", "PHL": "Philippines", "MYS": "Malaysia",
    "SGP": "Singapore", "KHM": "Campuchia", "LAO": "Lào", "MMR": "Myanmar", "BRN": "Brunei",
    "CHN": "Trung Quốc", "KOR": "Hàn Quốc", "JPN": "Nhật Bản", "IND": "Ấn Độ", "BGD": "Bangladesh",
    "USA": "Mỹ", "GBR": "Anh", "FRA": "Pháp", "DEU": "Đức", "RUS": "Nga", "BRA": "Brazil",
    "MEX": "Mexico", "AUS": "Úc", "CAN": "Canada", "ITA": "Ý", "ESP": "Tây Ban Nha", "TUR": "Thổ Nhĩ Kỳ",
    "NGA": "Nigeria", "EGY": "Ai Cập", "ZAF": "Nam Phi", "ARG": "Argentina", "PAK": "Pakistan",
    "WLD": "Thế giới", "EAS": "Đông Á & TBD", "EAP": "Đông Á & TBD (thu nhập thấp & TB)",
    "LMC": "Thu nhập trung bình thấp", "UMC": "Thu nhập trung bình cao", "HIC": "Thu nhập cao",
}


def http_get(url, timeout=40):
    """urllib first; python.org builds on macOS often lack CA certificates, so fall back to curl."""
    import ssl, subprocess
    req = urllib.request.Request(url, headers={"User-Agent": "yt-skills/1.0 (YouTube research tools)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8")
    except urllib.error.URLError as e:
        if not isinstance(getattr(e, "reason", None), ssl.SSLError):
            raise
    r = subprocess.run(["curl", "-sfL", "--max-time", str(timeout), "-A", "yt-skills/1.0", url],
                       capture_output=True)
    if r.returncode:
        raise RuntimeError(f"curl exit {r.returncode} for {url}")
    return r.stdout.decode("utf-8")


def get(url, refresh=False):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest()[:16] + ".json")
    if not refresh and os.path.exists(path) and time.time() - os.path.getmtime(path) < 7 * 86400:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    for attempt in range(3):
        try:
            data = json.loads(http_get(url))
            break
        except Exception as e:
            if attempt == 2:
                sys.exit(f"World Bank API failed: {e}")
            time.sleep(2 * (attempt + 1))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return data


def fetch(code, countries, y0, y1, refresh=False):
    url = (f"{API}/country/{';'.join(countries)}/indicator/{urllib.parse.quote(code)}"
           f"?format=json&per_page=20000&date={y0}:{y1}")
    d = get(url, refresh)
    if not isinstance(d, list) or len(d) < 2 or d[1] is None:
        msg = d[0].get("message") if isinstance(d, list) and d and isinstance(d[0], dict) else d
        sys.exit(f"No data for {code} {countries}: {msg}")
    meta, rows = d[0], d[1]
    out = {}
    for r in rows:
        iso = r.get("countryiso3code") or r["country"]["id"]
        out.setdefault(iso, {"name": r["country"]["value"], "values": {}})
        if r.get("value") is not None:
            out[iso]["values"][int(r["date"])] = float(r["value"])
    ind = rows[0]["indicator"]["value"] if rows else code
    return out, ind, meta.get("lastupdated", "?")


def resolve(ind):
    if ind in ALIASES:
        return ALIASES[ind]
    return ind, None


def label(iso, info, names):
    if names == "iso":
        return iso
    if names == "vi":
        return NAMES_VI.get(iso, info["name"])
    return info["name"]


def fmt(v):
    if v is None:
        return "-"
    a = abs(v)
    for lim, w in ((1e12, " nghìn tỷ"), (1e9, " tỷ"), (1e6, " triệu")):
        if a >= lim:
            return f"{v / lim:,.2f}{w}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def cagr(v0, v1, years):
    if v0 is None or v1 is None or v0 <= 0 or v1 <= 0 or years <= 0:
        return None
    return (v1 / v0) ** (1 / years) - 1


def describe(name, vals):
    ys = sorted(vals)
    if not ys:
        return f"  {name:<28} no data"
    y0, y1 = ys[0], ys[-1]
    v0, v1 = vals[y0], vals[y1]
    g = cagr(v0, v1, y1 - y0)
    gap = (y1 - y0 + 1) - len(ys)
    peak_y = max(ys, key=lambda y: vals[y])
    s = f"  {name:<28} {y0}: {fmt(v0):>14}   {y1}: {fmt(v1):>14}"
    if g is not None:
        s += f"   x{v1 / v0:.1f}, {g * 100:+.1f}%/năm"
    if peak_y != y1:
        s += f"   đỉnh {peak_y}: {fmt(vals[peak_y])}"
    if gap:
        s += f"   ({gap} năm thiếu số liệu)"
    return s


def cmd_list(a):
    for k, (code, desc) in ALIASES.items():
        print(f"  {k:<18} {code:<20} {desc}")
    print("Any other WDI code works too: https://data.worldbank.org/indicator")


def cmd_wb(a):
    code, desc = resolve(a.indicator)
    countries = [c.strip().upper() for c in a.countries.split(",") if c.strip()]
    data, ind_name, updated = fetch(code, countries, a.start, a.end, a.refresh)
    years = sorted({y for c in data.values() for y in c["values"]})
    if not years:
        sys.exit(f"{code}: no values for {countries} in {a.start}-{a.end}")
    order = [c for c in countries if c in data] + [c for c in data if c not in countries]
    print(f"{code}  {ind_name}")
    print(f"  World Bank WDI, last updated {updated}; {years[0]}-{years[-1]}")
    for iso in order:
        print(describe(label(iso, data[iso], a.names), data[iso]["values"]))
    missing = [c for c in countries if c not in data or not data[c]["values"]]
    if missing:
        print(f"  no data for: {', '.join(missing)} (Taiwan is not in WDI: use IMF WEO or DGBAS)")
    if a.output:
        with open(a.output, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["year"] + [label(i, data[i], a.names) for i in order])
            for y in years:
                w.writerow([y] + [("" if data[i]["values"].get(y) is None else repr(data[i]["values"][y]))
                                  for i in order])
        print(f"Wrote {a.output}  (chart: ../yt-research/chart.py line {a.output} --source "
              f"\"World Bank WDI ({code}), truy cập {time.strftime('%Y-%m-%d')}\")")


def series_for(code, country, refresh):
    data, _, updated = fetch(code, [country], 1960, 2100, refresh)
    if country not in data or not data[country]["values"]:
        sys.exit(f"No {code} data for {country}")
    return data[country]["values"], updated


def cmd_real(a):
    cpi, updated = series_for("FP.CPI.TOTL", a.country, a.refresh)
    to = a.to or max(cpi)
    for y in (a.year, to):
        if y not in cpi:
            sys.exit(f"No CPI for {a.country} in {y}. CPI years: {min(cpi)}-{max(cpi)}")
    v = a.amount * cpi[to] / cpi[a.year]
    print(f"{fmt(a.amount)} ({a.year}) = {fmt(v)} ({to}) in {a.country} prices "
          f"[CPI {cpi[a.year]:.1f} -> {cpi[to]:.1f}, x{cpi[to] / cpi[a.year]:.2f}]")
    print(f"  Source: World Bank WDI FP.CPI.TOTL, last updated {updated}. "
          "For Vietnam the official CPI is the NSO's (Cục Thống kê, nso.gov.vn); use it if the two differ.")


def cmd_fx(a):
    fx, updated = series_for("PA.NUS.FCRF", a.country, a.refresh)
    if a.year not in fx:
        sys.exit(f"No exchange rate for {a.country} in {a.year}. Years: {min(fx)}-{max(fx)}")
    rate = fx[a.year]
    if a.to_local:
        print(f"{fmt(a.amount)} USD = {fmt(a.amount * rate)} local currency ({a.year} average, {rate:,.2f}/USD)")
    else:
        print(f"{fmt(a.amount)} local currency = {fmt(a.amount / rate)} USD ({a.year} average, {rate:,.2f}/USD)")
    print(f"  Source: World Bank WDI PA.NUS.FCRF (official rate, period average), last updated {updated}.")
    print("  Convert at the rate OF THAT YEAR. Today's rate on an old amount is a common, large error.")


def cmd_cagr(a):
    y0, _, y1 = a.years.partition("-")
    n = int(y1) - int(y0)
    g = cagr(a.start_value, a.end_value, n)
    if g is None:
        sys.exit("need two positive values and an end year after the start year")
    dbl = math.log(2) / math.log(1 + g) if g > 0 else None
    print(f"{fmt(a.start_value)} -> {fmt(a.end_value)} over {n} years: x{a.end_value / a.start_value:.2f}, "
          f"{g * 100:.2f}%/năm" + (f", doubles every {dbl:.1f} years" if dbl else ""))
    print("  CAGR hides the path: a crash and a recovery give the same number as a straight line.")


def cmd_summary(a):
    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    head, body = rows[0], rows[1:]
    for j, name in enumerate(head[1:], 1):
        vals = {}
        for r in body:
            if j < len(r) and r[j].strip():
                try:
                    vals[int(float(r[0]))] = float(r[j])
                except ValueError:
                    pass
        print(describe(name, vals))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="indicator aliases").set_defaults(fn=cmd_list)

    s = sub.add_parser("wb", help="fetch a World Bank indicator")
    s.add_argument("indicator", help="alias (see list) or WDI code")
    s.add_argument("--countries", default="VNM", help="ISO3 codes, comma separated (WLD = world)")
    s.add_argument("--from", dest="start", type=int, default=1990)
    s.add_argument("--to", dest="end", type=int, default=time.localtime().tm_year)
    s.add_argument("--names", choices=["vi", "en", "iso"], default="vi", help="column names in the CSV")
    s.add_argument("-o", "--output", help="write CSV for chart.py")
    s.add_argument("--refresh", action="store_true")
    s.set_defaults(fn=cmd_wb)

    s = sub.add_parser("real", help="inflation-adjust an amount with CPI")
    s.add_argument("amount", type=float)
    s.add_argument("--year", type=int, required=True)
    s.add_argument("--to", type=int, help="target year (default: latest CPI)")
    s.add_argument("--country", default="VNM")
    s.add_argument("--refresh", action="store_true")
    s.set_defaults(fn=cmd_real)

    s = sub.add_parser("fx", help="convert at a year's average official exchange rate")
    s.add_argument("amount", type=float)
    s.add_argument("--year", type=int, required=True)
    s.add_argument("--country", default="VNM")
    s.add_argument("--to-local", action="store_true", help="USD -> local instead of local -> USD")
    s.add_argument("--refresh", action="store_true")
    s.set_defaults(fn=cmd_fx)

    s = sub.add_parser("cagr", help="compound annual growth rate")
    s.add_argument("start_value", type=float)
    s.add_argument("end_value", type=float)
    s.add_argument("--years", required=True, help="e.g. 1990-2023")
    s.set_defaults(fn=cmd_cagr)

    s = sub.add_parser("summary", help="first/last/CAGR for each column of a CSV")
    s.add_argument("csv")
    s.set_defaults(fn=cmd_summary)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
