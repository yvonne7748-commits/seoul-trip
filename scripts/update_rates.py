#!/usr/bin/env python3
"""抓臺灣銀行牌告匯率 CSV，輸出 rates.json。
賣出價 = max(現金賣出, 即期賣出)；欄位位置依表頭判斷，不寫死。"""
import csv, io, json, sys, urllib.request, datetime

URL = "https://rate.bot.com.tw/xrt/flcsv/0/day"
WANT = ["KRW", "USD"]

def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (seoul-trip rates bot)"})
    raw = urllib.request.urlopen(req, timeout=30).read()
    for enc in ("utf-8-sig", "big5"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    raise RuntimeError("cannot decode CSV")

def num(x):
    try:
        v = float(str(x).strip())
        return v if v > 0 else 0.0
    except ValueError:
        return 0.0

def parse(text):
    rows = list(csv.reader(io.StringIO(text)))
    head = [c.strip() for c in rows[0]]
    cash = [i for i, c in enumerate(head) if c == "現金"]
    spot = [i for i, c in enumerate(head) if c == "即期"]
    if len(cash) < 2 or len(spot) < 2:
        raise RuntimeError("unexpected header: %r" % head)
    out = {}
    for r in rows[1:]:
        if not r:
            continue
        cur = r[0].strip().upper()
        if cur in WANT:
            c, s = num(r[cash[1]]), num(r[spot[1]])
            out[cur] = {"sell": max(c, s), "cash": c, "spot": s}
    return out

def main():
    rates = parse(fetch())
    miss = [c for c in WANT if not rates.get(c, {}).get("sell")]
    if miss:
        sys.exit("missing sell rate: %s" % miss)
    tw = datetime.timezone(datetime.timedelta(hours=8))
    doc = {"source": "臺灣銀行牌告匯率（賣出，現金／即期取較高）",
           "updated": datetime.datetime.now(tw).strftime("%Y-%m-%d %H:%M"),
           "rates": rates}
    with open("rates.json", "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(json.dumps(doc, ensure_ascii=False))

main()
