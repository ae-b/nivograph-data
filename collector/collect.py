"""アメダス(白馬)と Open-Meteo(白馬・八方尾根付近)を取得して data/ に保存する。標準ライブラリのみ。"""
import json, pathlib, sys, urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
STATION = "48141"  # 白馬 703m
POINT = {"name": "白馬 八方尾根付近", "lat": 36.70, "lon": 137.80, "elev": 1800}
SEASON_START = "2026-11-15"  # latest.json に含める今季の開始日
ELEMS = ["temp", "precipitation1h", "snow", "snow1h", "wind", "gust", "sun1h"]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "nivograph-collector"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def amedas(blocks=9):
    latest = datetime.fromisoformat(open_text("https://www.jma.go.jp/bosai/amedas/data/latest_time.txt"))
    out = {}
    t = latest.replace(hour=latest.hour // 3 * 3, minute=0, second=0)
    for i in range(blocks):  # 3時間ブロック（既定9=直近27時間）
        b = t - timedelta(hours=3 * i)
        try:
            d = get(f"https://www.jma.go.jp/bosai/amedas/data/point/{STATION}/{b:%Y%m%d}_{b:%H}.json")
        except Exception as e:
            print("skip", b, e); continue
        for k, v in d.items():
            if not k.endswith("0000"):
                continue  # 毎正時だけ保存
            ts = datetime.strptime(k, "%Y%m%d%H%M%S").replace(tzinfo=JST).isoformat()
            out[ts] = {e: (v[e][0] if e in v and v[e][1] == 0 else None) for e in ELEMS}
    return out

def open_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "nivograph-collector"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode().strip()

def openmeteo():
    p = POINT
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={p['lat']}&longitude={p['lon']}&elevation={p['elev']}"
           "&hourly=temperature_2m,precipitation,snowfall,wind_speed_10m,freezing_level_height"
           "&models=jma_seamless&timezone=Asia%2FTokyo&wind_speed_unit=ms&forecast_days=7")
    return get(url)

def main():
    now = datetime.now(JST)
    hist_path = ROOT / "amedas" / STATION / "hourly.json"
    hist_path.parent.mkdir(parents=True, exist_ok=True)
    hist = json.loads(hist_path.read_text()) if hist_path.exists() else {}
    blocks = int(sys.argv[1]) * 8 if len(sys.argv) > 1 else 9  # 引数=日数（bosaiは約10日分のみ保持）
    hist.update(amedas(blocks))
    hist = dict(sorted(hist.items()))
    hist_path.write_text(json.dumps(hist, ensure_ascii=False, indent=0))

    om = openmeteo()
    om_dir = ROOT / "openmeteo" / "hakuba"
    om_dir.mkdir(parents=True, exist_ok=True)
    (om_dir / f"{now:%Y-%m-%d}.json").write_text(json.dumps(om, ensure_ascii=False))

    cutoff = SEASON_START
    latest = {
        "generated": now.isoformat(timespec="minutes"),
        "amedas": {"station": STATION, "name": "白馬", "alt": 703,
                   "hourly": {k: v for k, v in hist.items() if k >= cutoff}},
        "forecast": {"model": "jma_seamless (Open-Meteo)", **POINT,
                     "hourly": om["hourly"]},
    }
    (ROOT / "latest.json").write_text(json.dumps(latest, ensure_ascii=False, separators=(",", ":")))
    print("ok", now.isoformat(), len(hist), "hours of amedas")

if __name__ == "__main__":
    main()
