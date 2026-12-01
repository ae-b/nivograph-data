"""気象庁「過去の気象データ検索」(etrn) から白馬の毎時値を取り込み、hourly.json に足す。
使い方: python collector/backfill.py 2026-11-15 2026-11-30
bosai 由来の値がある時刻は上書きしない（突風などを持っているため）。etrn には突風がない。"""
import html, json, pathlib, re, sys, urllib.request
from datetime import date, datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "amedas" / "48141" / "hourly.json"
URL = "https://www.data.jma.go.jp/stats/etrn/view/hourly_a1.php?prec_no=48&block_no=0396&year={y}&month={m}&day={d}&view="

def num(s, zero_dash=True):
    s = s.strip().rstrip(")]").strip()
    if s in ("--",) and zero_dash: return 0.0
    try: return float(s)
    except ValueError: return None

def day(d):
    req = urllib.request.Request(URL.format(y=d.year, m=d.month, d=d.day), headers={"User-Agent": "nivograph-collector"})
    s = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    t = re.search(r'(?s)<table id="tablefix1".*?</table>', s).group(0)
    out = {}
    for r in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", t):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"(?s)<td[^>]*>(.*?)</td>", r)]
        if len(c) < 11 or not c[0].isdigit(): continue
        ts = (datetime(d.year, d.month, d.day, tzinfo=JST) + timedelta(hours=int(c[0]))).isoformat()
        out[ts] = {"temp": num(c[2], False), "precipitation1h": num(c[1]), "snow": num(c[10]),
                   "snow1h": num(c[9]), "wind": num(c[6], False), "gust": None, "sun1h": num(c[8])}
    return out

def main(a, b):
    hist = json.loads(PATH.read_text()) if PATH.exists() else {}
    d, end, added = date.fromisoformat(a), date.fromisoformat(b), 0
    while d <= end:
        for k, v in day(d).items():
            if k not in hist: hist[k] = v; added += 1
        d += timedelta(days=1)
    PATH.write_text(json.dumps(dict(sorted(hist.items())), ensure_ascii=False, indent=0))
    print("added", added, "total", len(hist))

if __name__ == "__main__":
    main(*sys.argv[1:3])
