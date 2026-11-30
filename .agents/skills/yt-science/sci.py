#!/usr/bin/env python3
"""sci.py - check the paper behind a science claim, and put big or small numbers on a human scale.

    python3 sci.py doi 10.1038/s41586-020-2649-2        # Crossref: journal, year, type, RETRACTED?
    python3 sci.py arxiv 2303.08774                     # arXiv: preprint or published since?
    python3 sci.py pubmed 10.1056/NEJMoa2034577         # PubMed publication type: RCT, meta-analysis...
    python3 sci.py pubmed 33301246                      # (a PMID works too)
    python3 sci.py find "coffee mortality cohort"       # the real paper behind a headline
    python3 sci.py scale 384400 km                      # in Earth circumferences, Hà Nội-TP.HCM, ...
    python3 sci.py scale 0.0001 mm
    python3 sci.py calendar 66e6 --of 13.8e9            # 66 triệu năm trước, nếu lịch sử vũ trụ là 1 năm
    python3 sci.py calendar 300000 --of 4.54e9 --as day # loài người, nếu lịch sử Trái Đất là 1 ngày

Network lookups use public APIs without keys (Crossref, arXiv, NCBI E-utilities). Keep it to a
few lookups per minute.
"""
import argparse, json, math, re, subprocess, sys, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

UA = "yt-skills/1.0 (YouTube science fact-checking)"


def http_get(url, timeout=30):
    import ssl
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    except urllib.error.URLError as e:
        if not isinstance(getattr(e, "reason", None), ssl.SSLError):
            raise
    r = subprocess.run(["curl", "-sL", "--max-time", str(timeout), "-A", UA, "-w", "\n%{http_code}", url],
                       capture_output=True)
    body, _, code = r.stdout.decode("utf-8").rpartition("\n")
    if code == "404":
        return None
    if r.returncode or not code.startswith("2"):
        raise RuntimeError(f"HTTP {code or r.returncode} for {url}")
    return body


def clean_doi(s):
    s = s.strip()
    s = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", s, flags=re.I)
    return s


def authors(lst, n=3):
    names = [(a.get("family") or a.get("name") or "?") for a in (lst or [])]
    return ", ".join(names[:n]) + (f" +{len(names) - n}" if len(names) > n else "")


def year_of(msg):
    for k in ("published-print", "published-online", "issued", "posted", "created"):
        dp = (msg.get(k) or {}).get("date-parts") or [[None]]
        if dp[0] and dp[0][0]:
            return dp[0][0]
    return "?"


def cmd_doi(a):
    doi = clean_doi(a.doi)
    body = http_get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/()"))
    if not body:
        sys.exit(f"DOI {doi} not found in Crossref. Typo? Some DOIs (DataCite: datasets, Zenodo) live elsewhere: "
                 f"https://doi.org/{doi}")
    m = json.loads(body)["message"]
    title = (m.get("title") or ["?"])[0]
    kind = m.get("type", "?") + (f"/{m['subtype']}" if m.get("subtype") else "")
    print(f"{title}")
    print(f"  {authors(m.get('author'))} ({year_of(m)}). {(m.get('container-title') or ['-'])[0]}. "
          f"{m.get('publisher', '')}")
    print(f"  type: {kind}   cited by: {m.get('is-referenced-by-count', '?')}   https://doi.org/{doi}")
    notes = []
    for u in m.get("updated-by") or []:
        t = (u.get("type") or "").lower()
        notes.append((t, u.get("DOI"), u.get("label") or t))
    for t, d, label in notes:
        flag = "!!! " if t in ("retraction", "withdrawal", "removal") else "  ! "
        print(f"{flag}{label.upper()}: https://doi.org/{d}")
    if re.match(r"^\s*(RETRACTED|WITHDRAWN)", title, re.I) and not any(t == "retraction" for t, *_ in notes):
        print("!!! Title says RETRACTED/WITHDRAWN")
    if any(t in ("retraction", "withdrawal", "removal") for t, *_ in notes) or re.match(r"^\s*RETRACTED", title, re.I):
        print("  -> Do not cite this as evidence. If the video is ABOUT the retraction, say so explicitly.")
    elif any(t == "expression_of_concern" for t, *_ in notes):
        print("  -> Expression of concern: the journal doubts it. Treat as unreliable.")
    if m.get("type") == "posted-content":
        print("  -> Preprint: not peer-reviewed. Say 'một nghiên cứu chưa qua bình duyệt'.")
    for u in m.get("update-to") or []:
        print(f"  (this item is itself a {u.get('type')} notice for https://doi.org/{u.get('DOI')})")


def cmd_arxiv(a):
    aid = re.sub(r"^(https?://arxiv\.org/(abs|pdf)/|arxiv:)", "", a.id.strip(), flags=re.I).removesuffix(".pdf")
    body = http_get("https://export.arxiv.org/api/query?id_list=" + urllib.parse.quote(aid))
    ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
    root = ET.fromstring(body)
    e = root.find("a:entry", ns)
    if e is None or e.find("a:title", ns) is None:
        sys.exit(f"arXiv {aid} not found")
    title = " ".join(e.find("a:title", ns).text.split())
    names = [x.find("a:name", ns).text for x in e.findall("a:author", ns)]
    pub, upd = e.find("a:published", ns).text[:10], e.find("a:updated", ns).text[:10]
    cat = e.find("x:primary_category", ns).get("term")
    jref = e.find("x:journal_ref", ns)
    doi = e.find("x:doi", ns)
    print(title)
    print(f"  {', '.join(names[:3])}{f' +{len(names) - 3}' if len(names) > 3 else ''}. arXiv:{aid} [{cat}] "
          f"first {pub}, latest version {upd}")
    if jref is not None or doi is not None:
        print(f"  published: {jref.text if jref is not None else ''} "
              f"{'https://doi.org/' + doi.text if doi is not None else ''}".rstrip())
        print("  -> Cite the published version; check it with: sci.py doi <that DOI>")
    else:
        print("  -> arXiv lists no journal version. Conference papers often are not linked here, so search:")
        print(f'     python3 sci.py find "{title[:60]}"')
        print("     If no peer-reviewed version exists, call it a preprint (chưa qua bình duyệt) in the video.")


def cmd_pubmed(a):
    q = a.id.strip()
    if re.fullmatch(r"\d{5,9}", q):
        pmid = q
    else:
        term = urllib.parse.quote(clean_doi(q) + "[doi]")
        r = json.loads(http_get(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&term={term}"))
        ids = r.get("esearchresult", {}).get("idlist", [])
        if not ids:
            sys.exit(f"Not in PubMed: {q}. (Physics, CS, engineering papers usually are not; use sci.py doi.)")
        pmid = ids[0]
    r = json.loads(http_get(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id={pmid}"))
    d = r["result"][pmid]
    types = d.get("pubtype", [])
    print(d.get("title", "?"))
    print(f"  {d.get('sortfirstauthor', '?')} et al. {d.get('source', '')} {d.get('pubdate', '')}   "
          f"PMID {pmid}  https://pubmed.ncbi.nlm.nih.gov/{pmid}/")
    print(f"  publication type: {', '.join(types) or '-'}")
    t = " ".join(types).lower()
    if "retract" in t:
        print("!!! Retracted publication. Do not cite as evidence.")
    level = ("tổng hợp nhiều nghiên cứu (mạnh nhất nếu làm tốt)" if ("meta-analysis" in t or "systematic review" in t)
             else "thử nghiệm ngẫu nhiên có đối chứng (RCT): có thể nói về nhân quả, trong phạm vi mẫu" if "randomized" in t
             else "nghiên cứu quan sát: chỉ cho thấy LIÊN QUAN, không chứng minh nhân quả" if "observational" in t
             else "báo cáo ca bệnh: giai thoại, không khái quát được" if "case reports" in t
             else "bài tổng quan: ý kiến tổng hợp, tìm bài gốc mà nó dẫn" if "review" in t
             else "không rõ loại: đọc phần Methods (người hay động vật? bao nhiêu người? có nhóm đối chứng?)")
    print(f"  -> {level}")


def cmd_find(a):
    url = ("https://api.crossref.org/works?rows=25&query.bibliographic=%s&select=DOI,title,author,issued,"
           "container-title,type,is-referenced-by-count" % urllib.parse.quote(a.query))
    items = json.loads(http_get(url))["message"]["items"]
    # Crossref relevance favours recent look-alike titles; the paper people mean is usually the cited one
    items = sorted(items, key=lambda it: -(it.get("is-referenced-by-count") or 0))[: a.rows]
    if not items:
        sys.exit("nothing found")
    for it in items:
        print(f"  {year_of(it)}  {(it.get('title') or ['?'])[0][:90]}")
        print(f"        {authors(it.get('author'), 2)}; {(it.get('container-title') or ['-'])[0][:50]}; "
              f"{it.get('type')}; cited {it.get('is-referenced-by-count', 0)}; https://doi.org/{it['DOI']}")
    print("Search hits are candidates. Open the abstract and confirm it says what the headline claims.")


LENGTH = {"nm": 1e-9, "um": 1e-6, "µm": 1e-6, "mm": 1e-3, "cm": 1e-2, "m": 1.0, "km": 1e3,
          "au": 1.495978707e11, "ly": 9.4607304725808e15, "nam-anh-sang": 9.4607304725808e15}
# Reference lengths: definitions or widely published official figures. Add to this list only with a source.
REFS = [
    ("chiều dài sân bóng đá tiêu chuẩn (105 m)", 105.0),
    ("chiều cao tòa Landmark 81 (461,2 m)", 461.2),
    ("chiều cao đỉnh Everest (8.849 m)", 8849.0),
    ("Hà Nội - TP.HCM đường chim bay (~1.144 km)", 1.144e6),
    ("chu vi Trái Đất ở xích đạo (40.075 km)", 4.0075e7),
    ("khoảng cách trung bình Trái Đất - Mặt Trăng (384.400 km)", 3.844e8),
    ("khoảng cách Trái Đất - Mặt Trời, 1 AU (149,6 triệu km)", 1.495978707e11),
    ("1 năm ánh sáng (9.461 tỷ km)", 9.4607304725808e15),
]


def fmt(v):
    if v == 0:
        return "0"
    a = abs(v)
    if a >= 1e15 or a < 1e-3:
        e = int(math.floor(math.log10(a)))
        return f"{v / 10 ** e:.2f} × 10^{e}".replace(".", ",")
    s = f"{v:,.3f}".rstrip("0").rstrip(".")
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def cmd_scale(a):
    unit = a.unit.lower().replace("μ", "µ")
    if unit not in LENGTH:
        sys.exit(f"unit must be one of: {', '.join(LENGTH)}")
    m = a.value * LENGTH[unit]
    print(f"{fmt(a.value)} {a.unit} = {fmt(m)} m")
    good = []
    for name, ref in REFS:
        r = m / ref
        if 0.05 <= r <= 2000:
            good.append((abs(math.log10(r) - 1), name, r))
    for _, name, r in sorted(good)[:4]:
        print(f"  ≈ {fmt(r)} lần {name}")
    if m < 1e-3:
        for name, ref in (("1 mm", 1e-3), ("1 µm (micromet)", 1e-6), ("1 nm (nanomet)", 1e-9)):
            if m >= ref:
                print(f"  ≈ {fmt(m / ref)} × {name}")
                break
    light = m / 299792458.0
    if light >= 1:
        print(f"  ánh sáng đi hết {fmt(light)} giây" + (f" (≈ {fmt(light / 60)} phút)" if light > 120 else ""))
    print("So sánh chỉ giúp hình dung. Chọn MỘT phép so sánh khán giả đã từng thấy tận mắt.")


def cmd_calendar(a):
    if a.ago > a.of:
        sys.exit("the event is older than the whole span")
    frac = 1 - a.ago / a.of
    if a.as_ == "day":
        secs = frac * 86400
        h, rem = divmod(secs, 3600)
        mi, s = divmod(rem, 60)
        left = 86400 - secs
        sec = f"{s:04.1f}".replace(".", ",")
        print(f"Nếu {fmt(a.of)} năm là 1 ngày: sự kiện cách đây {fmt(a.ago)} năm rơi vào "
              f"{int(h):02d}:{int(mi):02d}:{sec} (còn {fmt(round(left, 1))} giây nữa là nửa đêm)")
    else:
        import datetime as dt
        start = dt.datetime(2001, 1, 1)
        t = start + dt.timedelta(seconds=frac * 365 * 86400)
        left = (1 - frac) * 365 * 86400
        unit = (f"{fmt(round(left / 86400, 1))} ngày" if left > 86400 else f"{fmt(round(left / 3600, 1))} giờ"
                if left > 3600 else f"{fmt(round(left / 60, 1))} phút" if left > 60 else f"{fmt(round(left, 1))} giây")
        print(f"Nếu {fmt(a.of)} năm là 1 năm (lịch vũ trụ): sự kiện cách đây {fmt(a.ago)} năm rơi vào "
              f"{t.day}/{t.month} lúc {t:%H:%M:%S} (trước giao thừa {unit})")
    print("Nguồn mốc thời gian phải vào claims ledger (ví dụ tuổi vũ trụ 13,8 tỷ năm: Planck 2018).")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("doi"); s.add_argument("doi"); s.set_defaults(fn=cmd_doi)
    s = sub.add_parser("arxiv"); s.add_argument("id"); s.set_defaults(fn=cmd_arxiv)
    s = sub.add_parser("pubmed"); s.add_argument("id", help="PMID or DOI"); s.set_defaults(fn=cmd_pubmed)
    s = sub.add_parser("find"); s.add_argument("query"); s.add_argument("--rows", type=int, default=5)
    s.set_defaults(fn=cmd_find)
    s = sub.add_parser("scale"); s.add_argument("value", type=float); s.add_argument("unit")
    s.set_defaults(fn=cmd_scale)
    s = sub.add_parser("calendar", help="map 'X years ago' onto one year or one day")
    s.add_argument("ago", type=float, help="years ago")
    s.add_argument("--of", type=float, required=True, help="total span in years (13.8e9 universe, 4.54e9 Earth)")
    s.add_argument("--as", dest="as_", choices=["year", "day"], default="year")
    s.set_defaults(fn=cmd_calendar)
    a = p.parse_args()
    try:
        a.fn(a)
    except (RuntimeError, urllib.error.URLError, TimeoutError) as e:
        sys.exit(f"lookup failed: {e}")


if __name__ == "__main__":
    main()
