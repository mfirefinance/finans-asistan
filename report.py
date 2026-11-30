import os, time, requests, yfinance as yf
from datetime import datetime, timedelta

# ---- Pozisyonlar ----
USD, GRAM = 20000, 64.53
HISSE = {"TUPRS": 465, "TCELL": 1705, "ASELS": 444, "THYAO": 343, "GARAN": 733}
FON = {"ZBJ": 54963, "AFT": 62766}
SON = {"ZBJ": 5.711753, "AFT": 0.792344}  # 30 Kas fiyatları (yedek)

URL = "https://www.tefas.gov.tr/api/funds/fonFiyatBilgiGetir"
HATA, ESKI, eksik, satirlar = {}, [], [], []
toplam, onceki = 0.0, 0.0


def yahoo(sym):
    try:
        h = yf.Ticker(sym).history(period="10d")["Close"].dropna()
        return float(h.iloc[-1]), float(h.iloc[-2])
    except Exception:
        return None


def _tarih_key(x):
    try:
        return float(x)
    except Exception:
        pass
    for f in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(x)[:10], f).timestamp()
        except Exception:
            pass
    return 0.0


def _liste_bul(o):
    """JSON içinde sözlük listesini bulur."""
    if isinstance(o, list) and o and isinstance(o[0], dict):
        return o
    if isinstance(o, dict):
        for v in o.values():
            x = _liste_bul(v)
            if x:
                return x
    return []


def tefas(kod):
    try:
        from curl_cffi import requests as cr
    except Exception as e:
        HATA[kod] = f"curl_cffi yok: {e}"
        return None
    for _ in range(3):
        try:
            r = cr.post(
                URL,
                json={"fonKodu": kod, "dil": "TR", "periyod": 1},
                headers={"Origin": "https://www.tefas.gov.tr",
                         "Referer": "https://www.tefas.gov.tr/"},
                impersonate="chrome", timeout=30)
            if r.status_code != 200:
                HATA[kod] = f"HTTP {r.status_code}"
                time.sleep(10)
                continue
            pts = []
            for d in _liste_bul(r.json()):
                k = {str(a).lower(): b for a, b in d.items()}
                t = next((v for a, v in k.items() if "tarih" in a), None)
                p = next((v for a, v in k.items() if "fiyat" in a), None)
                try:
                    if t is not None and p is not None:
                        pts.append((_tarih_key(t), float(p)))
                except Exception:
                    pass
            if len(pts) < 2:
                HATA[kod] = "Yanıt: " + r.text[:150]
                time.sleep(10)
                continue
            pts.sort()
            return pts[-1][1], pts[-2][1]
        except Exception as e:
            HATA[kod] = f"{type(e).__name__}: {str(e)[:60]}"
            time.sleep(10)
    return None


def ekle(ad, miktar, fiyat, carpan=1.0):
    """fiyat = (simdi, onceki). Değeri TL olarak toplama ekler."""
    global toplam, onceki
    if fiyat is None:
        eksik.append(ad)
        return
    s, o = fiyat
    toplam += miktar * s * carpan
    onceki += miktar * o * carpan
    satirlar.append((ad, s, (s / o - 1) * 100, miktar * s * carpan))


# ---- Veri toplama ----
usd = yahoo("USDTRY=X")
ons = yahoo("GC=F")

if usd:
    ekle("USD (20.000$)", USD, usd)
else:
    eksik.append("USDTRY")

if usd and ons:
    gram = (ons[0] * usd[0] / 31.1035, ons[1] * usd[1] / 31.1035)
    ekle("Gram altın", GRAM, gram)
else:
    eksik.append("Gram altın")

for k, m in HISSE.items():
    ekle(k, m, yahoo(f"{k}.IS"))

for k, m in FON.items():
    f = tefas(k)
    if f is None:
        f = (SON[k], SON[k])
        ESKI.append(k)
    ekle(k, m, f)

# ---- Mesaj ----
msg = [f"📊 Portföy Raporu {datetime.now():%d.%m.%Y}", ""]
for ad, fiyat, yuzde, deger in satirlar:
    ok = "🟢" if yuzde >= 0 else "🔴"
    pay = deger / toplam * 100 if toplam else 0
    msg.append(f"{ok} {ad}: {fiyat:,.2f} ({yuzde:+.2f}%) | pay %{pay:.1f}")

if toplam and onceki:
    fark = toplam - onceki
    msg += ["", f"Toplam: {toplam:,.0f} TL",
            f"Günlük değişim: {fark:+,.0f} TL ({(toplam / onceki - 1) * 100:+.2f}%)"]

if eksik:
    msg += ["", "⚠️ Veri alınamadı: " + ", ".join(eksik)]

if ESKI:
    msg += ["", "ℹ️ TEFAS'tan alınamadı, 30 Kas fiyatı kullanıldı: " + ", ".join(ESKI),
            "Neden: " + str(HATA)]

msg += ["", "Bilgi amaçlıdır, yatırım tavsiyesi değildir."]

r = requests.post(
    f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
    data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": "\n".join(msg)})
print(r.status_code)