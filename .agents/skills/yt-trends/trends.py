#!/usr/bin/env python3
"""trends.py - find what people in Vietnam are paying attention to right now, keep what fits this
channel and can be explained accurately, and turn the best one into a brief.

    python3 trends.py run                        # scan -> topics -> enrich -> score -> work/trends/DATE.{json,md}
    python3 trends.py run --comp work/research/comp.json --pillars "lịch sử,kinh tế"
    python3 trends.py run --notify               # + macOS notification with the top 3 (for a scheduled run)
    python3 trends.py show work/trends/2026-12-28.json [--top 15]
    python3 trends.py brief work/trends/2026-12-28.json 3 --slug lam-phat   # -> work/lam-phat/brief.md
    python3 trends.py brief-check work/lam-phat/brief.md                    # gate: own angle written?
    python3 trends.py sources                    # fetch every feed once and say which are alive
    python3 trends.py log "chủ đề" --status published --video-id ID         # idea ledger (ideas.json)
    python3 trends.py ledger

Signals (public, no key): Google Trends daily searches (VN), Vietnamese news RSS (VnExpress, Thanh
Niên, Dân trí, Tuổi Trẻ), outlier videos of the competitor channels you collected (yt-competitor),
then per topic: YouTube search suggestions (the questions people type), YouTube search results of the
last week (is there demand, is anyone covering it), Wikipedia page-view spike (genuine interest, and a
tier-B source to start research from).

The score is a heuristic ranking, not a prediction. It shows every part so you can disagree with it,
and the ledger (ideas.json) records what you made and how it did so the weights can be corrected.
"""
import argparse, collections, datetime as dt, email.utils, html, json, math, os, re, statistics, subprocess
import sys, unicodedata, urllib.parse, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
import ytskills as Y  # noqa: E402

SKILLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(SKILLS))
UA = "yt-skills/1.0 (YouTube topic research; contact: local)"
NOW = dt.datetime.now(dt.timezone.utc)

FEEDS = {
    "gtrends": "https://trends.google.com/trending/rss?geo={geo}",
    "vnexpress": "https://vnexpress.net/rss/tin-moi-nhat.rss",
    "vnexpress-thegioi": "https://vnexpress.net/rss/the-gioi.rss",
    "vnexpress-kinhdoanh": "https://vnexpress.net/rss/kinh-doanh.rss",
    "vnexpress-khcn": "https://vnexpress.net/rss/khoa-hoc-cong-nghe.rss",
    "thanhnien": "https://thanhnien.vn/rss/home.rss",
    "dantri": "https://dantri.com.vn/rss/home.rss",
    "tuoitre": "https://tuoitre.vn/rss/tin-moi-nhat.rss",
}
YT_THIS_WEEK = "CAISAhAB"        # unused; kept for reference (upload date: today)
YT_WEEK = "EgIIAw%253D%253D"     # sp filter: uploaded this week

# ---------------------------------------------------------------- vocabulary

PILLARS = {
    "lịch sử": r"\b(lịch sử|triều đại|vua|hoàng đế|chiến tranh|trận|khởi nghĩa|cách mạng|đế quốc|thực dân|di tích|di sản|cổ đại|trung đại|kỷ niệm \d+ năm|ngày này năm xưa|tướng|nhà (nguyễn|trần|lý|lê|hồ)|thế kỷ|khảo cổ|war|empire|ancient|history)\b",
    "kinh tế": r"\b(kinh tế|gdp|lạm phát|lãi suất|tỷ giá|giá (vàng|xăng|dầu|nhà|đất|gạo)|vàng|xuất khẩu|nhập khẩu|thuế|ngân hàng|chứng khoán|bất động sản|fdi|thương mại|thuế quan|tăng trưởng|nợ|tiền tệ|đô la|usd|bitcoin|tariff|inflation|economy|stock|oil|fed)\b",
    "địa lý": r"\b(biển|đảo|sông|núi|bản đồ|biên giới|eo biển|hoàng sa|trường sa|biển đông|lãnh thổ|khí hậu|bão|lũ|động đất|núi lửa|sa mạc|châu (á|âu|phi|mỹ)|đại dương|cực|quần đảo|vịnh|kênh đào|strait|island|border|earthquake|hurricane|typhoon)\b",
    "khoa học": r"\b(khoa học|nghiên cứu|công nghệ|ai|trí tuệ nhân tạo|vũ trụ|nasa|tên lửa|vệ tinh|sao hỏa|mặt trăng|vắc[- ]?xin|bệnh|gen|chip|bán dẫn|pin|năng lượng|điện hạt nhân|robot|quantum|lượng tử|thiên văn|hóa thạch|virus|space|rocket|nuclear|climate|biến đổi khí hậu)\b",
}
PILLAR_FORMAT = {
    "lịch sử": "tìm tiền lệ trong lịch sử: lần trước chuyện này xảy ra là khi nào, kết cục ra sao",
    "kinh tế": "con số đằng sau tin: nó đo cái gì, so với trước đây và nước khác, ảnh hưởng gì đến túi tiền người xem",
    "địa lý": "bản đồ giải thích: vì sao nơi này quan trọng, ai kiểm soát gì, khoảng cách và quy mô thật",
    "khoa học": "nghiên cứu gốc nói gì (và báo chí hiểu sai gì): loại nghiên cứu, mẫu, mức chắc chắn",
}
PILLAR_SKILL = {"lịch sử": "yt-history", "kinh tế": "yt-economics", "địa lý": "yt-geography", "khoa học": "yt-science"}

# risk: (regex, label, severity)  severity "skip" = leave out unless --keep-risky
RISKS = [
    (r"\b(bóng đá|premier league|v-league|champions league|world cup|ronaldo|messi|arsenal|man utd|man city|liverpool|chelsea|real madrid|barca|hlv|tiền đạo|thủ môn|giải đấu|vòng \d+|trận đấu|đội tuyển|nba|tennis|marathon|ca sĩ|nghệ sĩ|diễn viên|hoa hậu|phim|concert|album|k-pop|blackpink|bts)\b", "thể thao/giải trí: ngoài các trụ nội dung kiến thức của kênh", "skip"),
    (r"\b(lộ clip|clip nóng|khiêu dâm|sex|nude|ảnh nóng|sao việt|drama|scandal|phốt|bóc phốt|ly hôn|ngoại tình|mỹ nhân|người mẫu)\b", "giải trí/tin đồn: khó có giá trị kiến thức, dễ giới hạn quảng cáo", "skip"),
    (r"\b(khởi tố|bắt giam|tạm giam|điều tra vụ|vụ án|bị can|truy tố|xét xử|án mạng|giết người|thi thể|tử vong do|hiếp|dâm ô|ma túy)\b", "vụ án/tội phạm đang diễn ra: dễ sai sự thật và vi phạm suy đoán vô tội", "skip"),
    (r"\b(biểu tình|phản động|lật đổ|chống phá|đảng phái|bầu cử|đàn áp|bất đồng chính kiến|chính trị gia|tổng thống|thủ tướng|chủ tịch nước|tổng bí thư|lãnh đạo|nga ?- ?ukraine|israel|hamas|gaza|tấn công|ném bom|không kích|strike|attack|war on)\b", "chính trị/xung đột đang diễn ra: nhạy cảm pháp lý, thông tin thay đổi theo giờ; chỉ làm phần bối cảnh lịch sử/địa lý", "warn"),
    (r"\b(cổ phiếu|mã [A-Z]{3}|coin|bitcoin|tiền ảo|đầu tư lướt sóng|làm giàu)\b", "tài chính: không khuyến nghị mua/bán (yt-economics)", "warn"),
    (r"\b(chữa|điều trị|thuốc|ung thư|bác sĩ nói|thực phẩm chức năng|vắc[- ]?xin)\b", "y tế: chỉ dùng nguồn WHO/Bộ Y tế/nghiên cứu bình duyệt (yt-science)", "warn"),
    (r"\b(đang cháy|đang diễn ra|cập nhật mới nhất|nóng|khẩn|breaking|live)\b", "tin nóng: số liệu chưa ổn định, chờ 24-48 giờ rồi mới làm video giải thích", "warn"),
]
GENERIC = set(x.lower() for x in """USD|VND|GDP|CPI|TP|HCM|Trung|Nhật|Hàn|Thái|Pháp|Đức|Úc|Người Việt|Việt Nam|Hà Nội|TP HCM|TP.HCM|Thành phố Hồ Chí Minh|Mỹ|Trung Quốc|Nhật Bản|Hàn Quốc|Nga|Anh|Pháp|Đức|Ấn Độ|Châu Á|Châu Âu
Cho biết|Theo|Sáng|Chiều|Tối|Hôm nay|Ngày|Năm|Một|Hai|Ba|Các|Những|Người|Ông|Bà|Anh|Chị|Thủ tướng|Chủ tịch|Tổng thống|Bộ trưởng|Phó|Giám đốc|Công an|Cục|Sở|Bộ|UBND|TP|Quốc hội|Chính phủ|Doanh nghiệp|Công ty|Tập đoàn|Ngân hàng|Học sinh|Sinh viên|Giáo viên|Bác sĩ|Bệnh viện|Trường|Đại học""".split("|"))
ALLOW_SHORT = {"tết", "nasa", "ai", "fed", "opec", "asean", "who", "imf", "wto", "eu"}
INSTITUTION = {"bộ", "sở", "cục", "ngân", "công", "tập", "đại", "trường", "viện", "ủy", "hội", "tổng", "ban", "trung", "phòng", "liên"}
STOPW = set("""group news official company live update says said""".split()) | set("""và của là có không những các một cho với trong được này đã khi thì mà để từ về ra vào lại cũng như nên rồi sẽ đang bị tại hay hoặc nhưng nếu vì do theo trên dưới sau trước đến tới ở đó đây bạn mình tôi ta họ nó
the a an of to in on for and or is are be with how why what who when your you from at by as vs not no new all
news today live update says said after over into about than more most will can could would may might this that these those has have had was were been""".split())
HONORIFICS = ("ông", "bà", "anh", "chị", "thủ tướng", "chủ tịch", "tổng thống", "bộ trưởng", "phó", "giám đốc", "đại tướng",
              "thượng tướng", "tổng bí thư", "giáo sư", "tiến sĩ", "ts", "gs")


def fold(s):
    s = unicodedata.normalize("NFD", s.lower()).replace("đ", "d")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def strip_html(s):
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def num(s):
    s = (s or "").lower().replace(",", "").replace("+", "").strip()
    m = re.match(r"([\d.]+)\s*([kmb]?)", s)
    if not m:
        return 0
    return float(m.group(1)) * {"": 1, "k": 1e3, "m": 1e6, "b": 1e9}[m.group(2)]


# ---------------------------------------------------------------- scan

def parse_time(s):
    try:
        d = email.utils.parsedate_to_datetime(s)
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def fetch_feed(name, url):
    try:
        raw = Y.http_get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"}, binary=True)
        root = ET.fromstring(raw)
    except Exception as e:
        return name, [], f"{e.__class__.__name__}: {str(e)[:80]}"
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in root.iter("item"):
        title = strip_html(it.findtext("title"))
        when = parse_time(it.findtext("pubDate") or "")
        if not title:
            continue
        s = {"src": name, "text": title, "url": (it.findtext("link") or "").strip(),
             "time": when.isoformat() if when else None}
        if name == "gtrends":
            s["kind"] = "search"
            s["traffic"] = num(it.findtext("ht:approx_traffic", namespaces=ns))
            s["news"] = [strip_html(n.findtext("ht:news_item_title", namespaces=ns)) for n in it.findall("ht:news_item", ns)][:3]
            s["url"] = next((n.findtext("ht:news_item_url", namespaces=ns) for n in it.findall("ht:news_item", ns)), s["url"])
            s["text_full"] = title + " | " + " | ".join(s["news"])
        else:
            s["kind"] = "news"
            s["desc"] = strip_html(it.findtext("description"))[:200]
        out.append(s)
    return name, out, None


def youtube_outliers(comp_path, max_age=30, min_mult=2.0):
    sys.path.insert(0, os.path.join(SKILLS, "yt-competitor"))
    import competitor as C
    d, today = C.load(comp_path)
    out = []
    for ch in d["channels"]:
        if ch.get("mine"):
            continue
        vs, med = C.scored(ch, today, 2)
        for v in vs:
            ag = C.age(v, today)
            if ag is not None and ag <= max_age and v["mult"] >= min_mult:
                out.append({"src": "yt:" + ch["name"][:20], "kind": "youtube", "text": v["title"], "url": v["url"],
                            "time": (v["date"] + "T00:00:00+00:00") if v.get("date") else None,
                            "mult": round(v["mult"], 1), "views": v["views"]})
    return out


def scan(a):
    feeds = {k: u.format(geo=a.geo) for k, u in FEEDS.items()}
    signals, status = [], {}
    with ThreadPoolExecutor(6) as ex:
        for name, items, err in ex.map(lambda kv: fetch_feed(*kv), feeds.items()):
            status[name] = (len(items), err)
            signals += items
    if a.comp:
        yo = youtube_outliers(a.comp)
        status["youtube-outliers"] = (len(yo), None)
        signals += yo
    return signals, status


# ---------------------------------------------------------------- topics

def entities(text):
    """Proper-noun phrases from a headline (Vietnamese headlines capitalise only names, so a run of
    capitalised words is a name), lower-cased with honorifics removed. Done word by word: a regex
    range like À-Ỹ would also match lower-case accented letters."""
    toks = [t.strip(".,;:!?\"“”‘’()[]{}|–—-") for t in re.findall(r"\S+", text)]
    runs, cur = [], []
    for i, t in enumerate(toks):
        if not t:
            continue
        if t[0].isupper() or (cur and t.isdigit() and len(t) <= 4):
            cur.append((i, t))
        else:
            if cur:
                runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    out = []
    for run in runs:
        words = [t for _, t in run]
        if run[0][0] == 0 and len(words) == 1:
            continue                          # first word of a headline is capitalised anyway
        if len(words) > 4:                    # Title Case English headline: keep single words only
            out += [(w.lower(), w) for w in words if len(w) >= 5 and w.lower() not in STOPW and w.lower() not in GENERIC]
            continue
        while len(words) > 1 and words[-1].isdigit() and len(words[-1]) <= 2:
            words.pop()                       # "Lê Xuân Thế 33" (an age), not part of the name
        low = " ".join(words).lower().strip("'’")
        orig = " ".join(words).strip("'’")
        if low.split()[0] in INSTITUTION:
            continue                          # "Bộ Tài" (of "Bộ Tài chính"): Vietnamese lower-cases the rest
        for h in HONORIFICS:
            if low.startswith(h + " "):
                low, orig = low[len(h) + 1:], orig[len(h) + 1:]
        if len(low) < 3 or low in GENERIC or low in STOPW or low.isdigit():
            continue
        out.append((low, orig))
    return out


def keys_of(s):
    text = s.get("text_full") or s["text"]
    ks = {}
    for low, orig in entities(text):
        if " " not in low and (len(low) < (5 if low.isascii() else 6)) and low not in ALLOW_SHORT:
            continue                       # "thành", "quảng": a syllable, not a name
        ks[low] = orig
        if low.isascii():                  # "trump" from "donald trump". Not for Vietnamese names:
            for w in low.split():          # one syllable ("nguyễn", "quảng") is too ambiguous as a key
                if len(w) >= 5 and w not in STOPW and w not in GENERIC:
                    ks.setdefault(w, w.capitalize())
    if s["kind"] == "search":              # search queries are often lower-case English
        for w in re.findall(r"[a-zà-ỹđ]{4,}", s["text"].lower()):
            if w not in STOPW and w not in GENERIC:
                ks.setdefault(w, w.capitalize())
    return ks


def cluster(signals, max_df=8, max_size=10):
    ks = [keys_of(s) for s in signals]
    df = collections.Counter(k for d in ks for k in d)
    parent = list(range(len(signals)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    size = collections.Counter()
    for i in range(len(signals)):
        size[i] = 1
    for key, n in sorted(df.items(), key=lambda kv: kv[1]):
        if n < 2 or n > max_df:
            continue
        idx = [i for i, d in enumerate(ks) if key in d]
        base = find(idx[0])
        for j in idx[1:]:
            rj = find(j)
            if rj != base and size[base] + size[rj] <= max_size:
                parent[rj] = base
                size[base] += size[rj]
    groups = collections.defaultdict(list)
    for i in range(len(signals)):
        groups[find(i)].append(i)
    topics = []
    for members in groups.values():
        cnt = collections.Counter()
        orig = {}
        for i in members:
            for k, o in ks[i].items():
                cnt[k] += 1
                orig.setdefault(k, o)
        shared = [(k, c) for k, c in cnt.items() if c >= 2] or list(cnt.items())
        shared.sort(key=lambda kc: (-kc[1], -len(kc[0].split()), kc[0]))
        label = orig[shared[0][0]] if shared else signals[members[0]]["text"][:40]
        lk = shared[0][0] if shared else ""
        # a second name from the same stories ("SpaceX" next to "Starship") keeps searches on this story
        ctx = next((orig[k] for k, c in shared[1:] if c >= 2 and lk not in k and k not in lk), "")
        topics.append({"label": label, "ctx": ctx, "keys": [k for k, _ in shared[:6]], "signals": [signals[i] for i in members]})
    return topics


def classify(text):
    low = text.lower()
    hits = {p: len(re.findall(rx, low)) for p, rx in PILLARS.items()}
    return {p: h for p, h in hits.items() if h}


def risks(text):
    low = text.lower()
    return [(label, sev) for rx, label, sev in RISKS if re.search(rx, low)]


# ---------------------------------------------------------------- enrichment

def suggest(q, hl="vi"):
    try:
        raw = Y.http_get("https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=%s&q=%s"
                         % (hl, urllib.parse.quote(q)), timeout=15)
        return json.loads(raw)[1]
    except Exception:
        return []


def yt_search(q, week=False, n=10):
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q) + ("&sp=" + YT_WEEK if week else "")
    r = subprocess.run(Y.ytdlp() + ["--flat-playlist", "-J", "--playlist-end", str(n), url], capture_output=True, text=True)
    if r.returncode:
        return []
    try:
        es = json.loads(r.stdout).get("entries") or []
    except ValueError:
        return []
    return [{"title": e.get("title", ""), "views": e.get("view_count") or 0, "channel": e.get("channel") or e.get("uploader") or "",
             "duration": e.get("duration") or 0, "url": e.get("url") or ""} for e in es if e]


def wiki(label):
    for lang in ("vi", "en"):
        try:
            r = json.loads(Y.http_get(f"https://{lang}.wikipedia.org/w/api.php?action=opensearch&format=json&limit=3&search="
                                      + urllib.parse.quote(label), timeout=15, headers={"User-Agent": UA}))
        except Exception:
            continue
        titles = r[1] if len(r) > 1 else []
        for t in titles:
            if fold(t) == fold(label) or fold(re.sub(r"\s*\(.*?\)", "", t)) == fold(label):   # exact title only
                start = (NOW - dt.timedelta(days=36)).strftime("%Y%m%d")
                end = (NOW - dt.timedelta(days=1)).strftime("%Y%m%d")
                try:
                    pv = json.loads(Y.http_get(
                        f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{lang}.wikipedia/all-access/user/"
                        f"{urllib.parse.quote(t.replace(' ', '_'), safe='')}/daily/{start}/{end}", timeout=20, headers={"User-Agent": UA}))
                    v = [i["views"] for i in pv["items"]]
                except Exception:
                    v = []
                spike = None
                if len(v) >= 14:
                    base = statistics.median(v[:-3]) + 1
                    spike = round(statistics.mean(v[-3:]) / base, 2)
                return {"title": t, "lang": lang, "url": f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_")),
                        "spike": spike, "recent": v[-3:] if v else []}
    return None


QUESTION_RX = re.compile(r"^(vì sao|tại sao|làm sao|làm thế nào|có phải|có nên|liệu|bao giờ|khi nào|ai |ở đâu|như thế nào|thế nào|là gì|có thật|why|how|what)", re.I)


def enrich(topic, a):
    q = topic["label"]
    qc = (q + " " + topic["ctx"]).strip() if topic.get("ctx") else q
    sug = []
    for form in (qc, f"vì sao {qc}", f"{qc} là gì", f"{q} có thật không"):
        sug += suggest(form)
    seen, uniq = set(), []
    for s in sug:
        if s.lower() not in seen and fold(q) in fold(s):
            seen.add(s.lower())
            uniq.append(s)
    topic["suggestions"] = uniq[:12]
    topic["questions"] = [s for s in uniq if QUESTION_RX.search(s) or " là gì" in s or "thế nào" in s][:6]
    if not a.no_youtube:
        # YouTube always returns 10 results, relevant or not: keep only titles that contain the topic
        rel = lambda vs: [v for v in vs if fold(q) in fold(v["title"] + " " + v["channel"])]
        topic["yt_week_all"] = len(yt_week := yt_search(qc, week=True))
        topic["yt_week"] = rel(yt_week)
        topic["yt_all"] = rel(yt_search(qc, week=False, n=10))[:6]
        topic["query"] = qc
    topic["wiki"] = wiki(q)
    return topic


# ---------------------------------------------------------------- scoring

def age_hours(s):
    if not s.get("time"):
        return 24.0
    return max(0.0, (NOW - dt.datetime.fromisoformat(s["time"])).total_seconds() / 3600)


def score(topic, pillars):
    sig = topic["signals"]
    srcs = {s["src"].split(":")[0] if s["kind"] != "youtube" else "yt" for s in sig}
    kinds = {s["kind"] for s in sig}
    text = " ".join((s.get("text_full") or s["text"]) + " " + s.get("desc", "") for s in sig)
    topic["pillars"] = classify(text + " " + " ".join(topic.get("suggestions", [])))
    topic["risks"] = risks(text)
    fresh = min(age_hours(s) for s in sig)
    traffic = max([s.get("traffic", 0) for s in sig] + [0])
    parts = {}
    # momentum: how many independent kinds of source, how big, how fresh
    m = 7 * min(len(kinds), 3) + 2 * min(len(srcs), 5) + (4 * math.log10(traffic + 1) / 3 if traffic else 0)
    m *= 1.0 if fresh < 24 else 0.8 if fresh < 72 else 0.5
    sp = (topic.get("wiki") or {}).get("spike")
    if sp and sp > 1.5:
        m += min(6, 3 * math.log2(sp))
    parts["momentum"] = min(30, round(m, 1))
    # demand: people typing questions, and relevant videos of the last week actually getting views
    wk = [v["views"] for v in topic.get("yt_week", []) if v["views"]]
    d = min(8, 1.5 * len(topic.get("questions", []))) + min(3, len(topic.get("suggestions", [])) / 4)
    if wk:
        d += min(14, max(0.0, (math.log10(max(wk) + 1) - 3) * 4.5))     # 1K views -> 0, 100K -> 9, 1M -> 13.5
    parts["demand"] = min(25, round(d, 1))
    # gap: there is demand (questions, views) but few relevant videos this week
    n_rel = len(wk)
    has_demand = bool(topic.get("questions")) or (wk and max(wk) > 20000)
    parts["gap"] = round(15 * (1 - min(n_rel, 6) / 6), 1) if has_demand else 0.0
    # fit: matches a chosen pillar
    best = 0.0
    for p in pillars:
        rx = PILLARS[p]
        share = sum(1 for s_ in sig if re.search(rx, (s_.get("text_full") or s_["text"]).lower() + " " + s_.get("desc", "").lower())) / len(sig)
        best = max(best, share)
    parts["fit"] = round(20 * min(1.0, best * 1.6), 1)      # half the headlines matching = full marks
    # explainable: has a reference article to start from
    parts["explainable"] = 10 if topic.get("wiki") else 3
    total = sum(parts.values())
    flags = [r for r in topic["risks"]]
    if any(sev == "skip" for _, sev in flags):
        total -= 40
    elif flags:
        total -= 6 * len(flags)
    topic["score"] = round(max(total, 0), 1)
    topic["parts"] = parts
    topic["fresh_h"] = round(fresh, 1)
    topic["skip"] = any(sev == "skip" for _, sev in flags)
    return topic


def best_pillar(topic, pillars):
    cand = {p: topic["pillars"].get(p, 0) for p in pillars}
    p = max(cand, key=cand.get) if cand and max(cand.values()) else None
    return p


def window(topic):
    f = topic["fresh_h"]
    if any("tin nóng" in r for r, _ in topic["risks"]):
        return "chờ 24-48 giờ cho số liệu ổn định rồi làm video giải thích; Short ngay hôm nay chỉ khi có nguồn A"
    if f < 24:
        return "cửa sổ 2-4 ngày: video giải thích 5-10 phút, hoặc Short bối cảnh trong 24 giờ"
    if f < 96:
        return "còn 1-3 ngày: làm ngay nếu kịp, không thì chuyển thành chủ đề bền (không gắn với tin)"
    return "đã nguội: chỉ làm nếu có góc bền vững (không phụ thuộc tin hôm nay)"


# ---------------------------------------------------------------- report

def md_topic(i, t, pillars):
    p = best_pillar(t, pillars)
    L = [f"### {i}. {t['label']}" + (f" ({t['ctx']})" if t.get("ctx") else "") + f"  — {t['score']:.0f} điểm" + ("  ⚠ nên bỏ qua" if t["skip"] else "")]
    pr = t["parts"]
    L.append(f"- điểm thành phần: momentum {pr['momentum']}/30, nhu cầu {pr['demand']}/25, khoảng trống {pr['gap']}/15, "
             f"hợp kênh {pr['fit']}/20, có tài liệu nền {pr['explainable']}/10")
    L.append("- tín hiệu: " + "; ".join(f"{s['src']} “{s['text'][:70]}”" + (f" (~{int(s['traffic'])}+ lượt tìm)" if s.get("traffic") else "")
                                      + (f" (x{s['mult']} so với kênh đó)" if s.get("mult") else "") for s in t["signals"][:4])
             + (f" +{len(t['signals']) - 4} nữa" if len(t["signals"]) > 4 else ""))
    L.append(f"- mới nhất cách đây {t['fresh_h']:.0f} giờ; {window(t)}")
    if t.get("questions"):
        L.append("- câu hỏi người xem đang gõ: " + "; ".join(f"“{q}”" for q in t["questions"][:5]))
    elif t.get("suggestions"):
        L.append("- gợi ý tìm kiếm: " + "; ".join(t["suggestions"][:5]))
    wk = t.get("yt_week") or []
    if wk:
        v = sorted((x["views"] for x in wk), reverse=True)
        L.append(f"- YouTube tuần này: {len(wk)} video đúng chủ đề, cao nhất {fmt(v[0])} view, trung vị {fmt(statistics.median(v))}")
    elif "yt_week_all" in t:
        L.append("- YouTube tuần này: chưa có video nào nói đúng chủ đề này (khoảng trống, hoặc chưa ai quan tâm)")
    cov = t.get("yt_all") or []
    if cov:
        L.append("- đã có trên YouTube: " + "; ".join(f"{c['title'][:45]} ({fmt(c['views'])}, {c['channel'][:18]})" for c in cov[:3]))
    w = t.get("wiki")
    if w:
        L.append(f"- Wikipedia: [{w['title']}]({w['url']})" + (f", lượt xem 3 ngày qua gấp {w['spike']}x mức thường" if w.get("spike") else ""))
    if p:
        L.append(f"- trụ nội dung: **{p}** → skill `{PILLAR_SKILL[p]}`; hướng: {PILLAR_FORMAT[p]}")
    else:
        L.append("- không thuộc trụ nội dung nào của kênh (lịch sử, kinh tế, địa lý, khoa học): chỉ làm nếu tìm được góc nối vào trụ")
    for r, sev in t["risks"]:
        L.append(f"- {'⛔' if sev == 'skip' else '⚠'} {r}")
    return "\n".join(L)


def fmt(n):
    n = float(n)
    for lim, w in ((1e6, "M"), (1e3, "K")):
        if n >= lim:
            return f"{n / lim:.1f}".rstrip("0").rstrip(".") + w
    return str(int(n))


def write_report(topics, status, a, pillars):
    date = NOW.astimezone().strftime("%Y-%m-%d")
    os.makedirs(a.out, exist_ok=True)
    jp, mp = os.path.join(a.out, f"{date}.json"), os.path.join(a.out, f"{date}.md")
    with open(jp, "w", encoding="utf-8") as f:
        json.dump({"date": date, "pillars": pillars, "sources": {k: v[0] for k, v in status.items()}, "topics": topics},
                  f, ensure_ascii=False, indent=1)
    shown = [t for t in topics if not t["skip"]][: a.top]
    lines = [f"# Xu hướng {date}", "",
             f"Nguồn: " + ", ".join(f"{k} {v[0]}" + (" (lỗi)" if v[1] else "") for k, v in status.items()),
             f"Trụ nội dung: {', '.join(pillars)}. Điểm là xếp hạng gợi ý, không phải dự đoán; xem từng phần điểm.", ""]
    for i, t in enumerate(shown, 1):
        lines += [md_topic(i, t, pillars), ""]
    skipped = [t for t in topics if t["skip"]][:8]
    if skipped:
        lines += ["## Đã loại vì rủi ro", ""] + [f"- {t['label']}: {t['risks'][0][0]}" for t in skipped]
    lines += ["", "Chọn một chủ đề: `python3 .agents/skills/yt-trends/trends.py brief " + jp + " N --slug ten-video`"]
    with open(mp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return jp, mp, shown


def cmd_run(a):
    pillars = [p.strip() for p in a.pillars.split(",") if p.strip()]
    bad = [p for p in pillars if p not in PILLARS]
    if bad:
        sys.exit(f"unknown pillar {bad}; use: {', '.join(PILLARS)}")
    if not a.quiet:
        print("Quét nguồn ...", flush=True)
    signals, status = scan(a)
    if not signals:
        sys.exit("no signals: check the network, or run: trends.py sources")
    topics = cluster(signals)
    # rough order before the (slower) enrichment: multi-source, fresh, pillar-matching first
    for t in topics:
        text = " ".join(s.get("text_full") or s["text"] for s in t["signals"])
        t["pillars"] = classify(text)
        t["_pre"] = len({s["kind"] for s in t["signals"]}) * 3 + len(t["signals"]) + 4 * (max([t["pillars"].get(p, 0) for p in pillars] + [0]) > 0) \
            - 3 * (min(age_hours(s) for s in t["signals"]) > 72)
    topics.sort(key=lambda t: -t["_pre"])
    cand = topics[: a.enrich]
    if not a.quiet:
        print(f"{len(signals)} tín hiệu → {len(topics)} chủ đề; làm giàu dữ liệu cho {len(cand)} chủ đề đầu ...", flush=True)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda t: enrich(t, a), cand))
    for t in cand:
        score(t, pillars)
        t.pop("_pre", None)
    cand.sort(key=lambda t: -t["score"])
    jp, mp, shown = write_report(cand, status, a, pillars)
    if not a.quiet:
        print(f"\nTop {len(shown)}:")
        for i, t in enumerate(shown, 1):
            p = best_pillar(t, pillars)
            print(f"  {i:>2}. {t['score']:>3.0f}  {t['label'][:34]:<34} {p or '-':<9} {len(t['signals'])} tín hiệu, "
                  f"{t['fresh_h']:.0f}h" + (f", {len(t['questions'])} câu hỏi" if t.get("questions") else ""))
        print(f"\nWrote {mp}\n      {jp}")
    if a.notify and shown:
        msg = "; ".join(t["label"] for t in shown[:3])
        subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "Xu hướng hôm nay"'], capture_output=True)
    dead = [k for k, v in status.items() if v[1]]
    if dead and not a.quiet:
        print(f"  nguồn lỗi: {', '.join(dead)} (chạy `trends.py sources` để xem)")


def cmd_show(a):
    d = json.load(open(a.file, encoding="utf-8"))
    ts = [t for t in d["topics"] if not t["skip"]][: a.top]
    for i, t in enumerate(ts, 1):
        print(md_topic(i, t, d["pillars"]) + "\n")


def cmd_sources(a):
    for name, url in FEEDS.items():
        n, items, err = (lambda r: (r[0], r[1], r[2]))(fetch_feed(name, url.format(geo=a.geo)))
        newest = max((s["time"] for s in items if s.get("time")), default=None)
        print(f"  {name:<22} {'OK ' if items and not err else 'LỖI'} {len(items):>3} mục"
              + (f", mới nhất {newest[:16]}" if newest else "") + (f"  {err}" if err else ""))
    print("  suggestqueries.google.com:", "OK" if suggest("lịch sử") else "LỖI")
    print("  wikimedia pageviews:", "OK" if wiki("Việt Nam") else "LỖI")


# ---------------------------------------------------------------- brief

TODO = "(CHƯA VIẾT)"


def cmd_brief(a):
    d = json.load(open(a.file, encoding="utf-8"))
    ts = [t for t in d["topics"] if not t["skip"]]
    if not 1 <= a.n <= len(ts):
        sys.exit(f"N must be 1..{len(ts)}")
    t = ts[a.n - 1]
    p = best_pillar(t, d["pillars"])
    folder = os.path.join(ROOT, "work", a.slug)
    out = os.path.join(folder, "brief.md")
    if os.path.exists(out) and not a.force:
        sys.exit(f"{out} exists. Use --force to overwrite (this erases your angle).")
    os.makedirs(folder, exist_ok=True)
    cov = t.get("yt_all") or []
    qs = t.get("questions") or t.get("suggestions") or []
    L = [f"# Brief: {t['label']}", "",
         f"Ngày: {d['date']} · điểm {t['score']:.0f} · trụ: {p or 'ngoài trụ nội dung'} · mới nhất cách đây {t['fresh_h']:.0f} giờ", "",
         "## Vì sao bây giờ", ""]
    L += [f"- {s['src']}: {s['text']}" + (f" ({s['url']})" if s.get("url") else "") for s in t["signals"][:6]]
    L += ["", f"Cửa sổ: {window(t)}", "", "## Câu hỏi người xem đang gõ", ""]
    L += [f"- {q}" for q in qs[:6]] or ["- (không có gợi ý tìm kiếm)"]
    L += ["", "## Đã có trên YouTube (video của bạn phải khác những cái này)", ""]
    L += [f"- {c['title']}: {fmt(c['views'])} view, {c['channel']}, {c['url']}" for c in cov[:5]] or ["- (chưa thấy video nào)"]
    L += ["", "## Góc nhìn riêng của video này (BẮT BUỘC, 1-2 câu)", "",
          "Điều video này nói mà 3 video trên chưa nói, và vì sao người xem cần nó:", "", TODO, "",
          "## Câu hỏi chính của video (người xem sẽ biết câu trả lời ở phút nào?)", "", TODO, "",
          "## Tôi biết điều này bằng cách nào (nguồn sẽ dùng)", ""]
    w = t.get("wiki")
    if w:
        L.append(f"- Bắt đầu từ [{w['title']}]({w['url']}) (hạng C: chỉ để tìm nguồn gốc), rồi tìm nguồn A/B ở phần chú thích")
    if p:
        L.append(f"- Đọc `{PILLAR_SKILL[p]}/SKILL.md` và `yt-research/SKILL.md`; hướng gợi ý: {PILLAR_FORMAT[p]}")
    L += ["- Nguồn A cần tìm trước khi viết:", f"  - {TODO}", "", "## Rủi ro cần xử lý", ""]
    L += [f"- {r}" for r, _ in t["risks"]] or ["- (không có cờ rủi ro tự động; vẫn chạy yt-policy trước khi đăng)"]
    L += ["", "## Định dạng", "", f"- {TODO} (video 5-10 phút / Short / cả hai)", "", "## Lệnh tiếp theo", "",
          f"1. Viết 'Góc nhìn riêng' và 'Câu hỏi chính' ở trên, rồi `python3 .agents/skills/yt-trends/trends.py brief-check work/{a.slug}/brief.md`",
          "2. `yt-script` viết kịch bản; `yt-research/claims.py extract` + `check`",
          f"3. `yt-story check work/{a.slug}/script.md --title \"...\"` trước khi quay", "4. Tiếp tục theo `yt-pipeline`"]
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    log_idea(t["label"], "briefed", score=t["score"], slug=a.slug)
    print(f"Wrote {out}. Chưa viết kịch bản khi 'Góc nhìn riêng' còn trống.")


def cmd_brief_check(a):
    text = open(a.file, encoding="utf-8").read()
    miss = []
    for head in ("Góc nhìn riêng", "Câu hỏi chính", "Tôi biết điều này bằng cách nào", "Định dạng"):
        m = re.search(r"##\s+" + head + r".*?\n(.*?)(?=\n##\s|\Z)", text, re.S)
        body = m.group(1) if m else ""
        if not m or TODO in body or len(re.sub(r"[-\s*]|Điều video này.*?:|Bắt đầu từ.*", "", body)) < 12:
            miss.append(head)
    angle = re.search(r"##\s+Góc nhìn riêng.*?\n(.*?)(?=\n##\s|\Z)", text, re.S)
    if angle and TODO not in angle.group(1):
        body = re.sub(r"Điều video này nói.*?:", "", angle.group(1)).strip()
        if len(body.split()) < 8:
            miss.append("Góc nhìn riêng (quá ngắn: viết đủ để người khác hiểu khác chỗ nào)")
    if miss:
        print("Brief chưa đủ để viết kịch bản. Còn thiếu:")
        for m in miss:
            print("  - " + m)
        sys.exit(1)
    print("Brief đủ. Có thể viết kịch bản (yt-script).")


# ---------------------------------------------------------------- ledger

LEDGER = os.path.join(ROOT, "ideas.json")


def log_idea(topic, status, **kw):
    data = json.load(open(LEDGER, encoding="utf-8")) if os.path.exists(LEDGER) else []
    today = dt.date.today().isoformat()
    rec = next((r for r in data if r["topic"].lower() == topic.lower()), None)
    if not rec:
        rec = {"topic": topic, "first_seen": today, "history": []}
        data.append(rec)
    rec.update({k: v for k, v in kw.items() if v is not None})
    rec["status"] = status
    rec["history"].append({"date": today, "status": status})
    with open(LEDGER, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def cmd_log(a):
    log_idea(a.topic, a.status, video_id=a.video_id, slug=a.slug, note=a.note, views_28d=a.views_28d)
    print(f"{a.topic}: {a.status}")


def cmd_ledger(a):
    if not os.path.exists(LEDGER):
        sys.exit("no ideas.json yet")
    data = json.load(open(LEDGER, encoding="utf-8"))
    for r in sorted(data, key=lambda r: r["history"][-1]["date"], reverse=True):
        print(f"  {r['history'][-1]['date']}  {r['status']:<10} {r['topic'][:40]:<40}"
              + (f" điểm {r['score']:.0f}" if r.get("score") else "") + (f" · {fmt(r['views_28d'])} view/28 ngày" if r.get("views_28d") else "")
              + (f" · {r['video_id']}" if r.get("video_id") else ""))
    done = [r for r in data if r.get("views_28d") and r.get("score")]
    if len(done) >= 6:
        xs, ys = [r["score"] for r in done], [math.log10(r["views_28d"] + 1) for r in done]
        mx, my = statistics.mean(xs), statistics.mean(ys)
        cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
        print(f"\n  tương quan điểm ↔ log(view): {cov / den:+.2f} trên {len(done)} video "
              "(gần 0 nghĩa là điểm chưa dự đoán được gì với kênh của bạn: chỉnh trọng số trong score())" if den else "")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("run")
    s.add_argument("--geo", default="VN"); s.add_argument("--pillars", default="lịch sử,kinh tế,địa lý,khoa học")
    s.add_argument("--comp", help="comp.json from yt-competitor: adds their recent outlier videos as signals")
    s.add_argument("--top", type=int, default=12); s.add_argument("--enrich", type=int, default=24, help="topics to enrich (slower)")
    s.add_argument("--no-youtube", action="store_true", help="skip YouTube search (faster)")
    s.add_argument("--keep-risky", action="store_true"); s.add_argument("--notify", action="store_true")
    s.add_argument("--quiet", action="store_true")
    s.add_argument("--out", default=os.path.join(ROOT, "work", "trends")); s.set_defaults(fn=cmd_run)
    s = sub.add_parser("show"); s.add_argument("file"); s.add_argument("--top", type=int, default=10); s.set_defaults(fn=cmd_show)
    s = sub.add_parser("sources"); s.add_argument("--geo", default="VN"); s.set_defaults(fn=cmd_sources)
    s = sub.add_parser("brief"); s.add_argument("file"); s.add_argument("n", type=int); s.add_argument("--slug", required=True)
    s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_brief)
    s = sub.add_parser("brief-check"); s.add_argument("file"); s.set_defaults(fn=cmd_brief_check)
    s = sub.add_parser("log"); s.add_argument("topic")
    s.add_argument("--status", required=True, choices=["idea", "briefed", "scripted", "made", "published", "skipped"])
    s.add_argument("--video-id"); s.add_argument("--slug"); s.add_argument("--note"); s.add_argument("--views-28d", type=int)
    s.set_defaults(fn=cmd_log)
    sub.add_parser("ledger").set_defaults(fn=cmd_ledger)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
