import os, time, requests, yfinance as yf
from datetime import datetime, timedelta

# ---- Pozisyonlar ----
USD, GRAM = 20000, 64.53
HISSE = {"TUPRS": 465, "TCELL": 1705, "ASELS": 444, "THYAO": 343, "GARAN": 733}
FON = {"ZBJ": 54963, "AFT": 62766}
SON = {"ZBJ": 5.711753, "AFT": 0.792344}  # 30 Kas fiyatları (yedek)

HATA, ESKI, eksik, satirlar = {}, [], [], []
toplam, onceki = 0.0, 0.0


def yahoo(sym):
    try:
        h = yf.Ticker(sym).history(period="10d")["Close"].dropna()
        return float(h.iloc[-1]), float(h.iloc[-2])
    except Exception:
        return None


def tefas(kod):
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "X-Requested-With": "XMLHttpRequest",
        "Origin": "https://www.tefas.gov.tr",
        "Referer": "https://www.tefas.gov.tr/TarihselVeriler.aspx"})
    for _ in range(3):
        try:
            s.get("https://www.tefas.gov.tr/TarihselVeriler.aspx", timeout=20)
            bit = datetime.now()
            bas = bit - timedelta(days=10)
            r = s.post("https://www.tefas.gov.tr/api/DB/BindHistoryInfo",
                       data={"fontip": "YAT", "fonkod": kod,
                             "bastarih": bas.strftime("%d.%m.%Y"),
                             "bittarih": bit.strftime("%d.%m.%Y")},
                       timeout=25)
            if r.status_code != 200:
                HATA[kod] = f"HTTP {r.status_code}"
                time.sleep(3)
                continue
            d = sorted(r.json()["data"], key=lambda x: int(x["TARIH"]))
            return float(d[-1]["FIYAT"]), float(d[-2]["FIYAT"])
        except Exception as e:
            HATA[kod] = f"{type(e).__name__}: {str(e)[:50]}"
            time.sleep(3)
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