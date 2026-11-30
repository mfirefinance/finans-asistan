import os, requests, yfinance as yf
from datetime import datetime, timedelta

# Pozisyonlar (miktar)
USD, GRAM = 20000, 64.53
HISSE = {"TUPRS": 465, "TCELL": 1705, "ASELS": 444, "THYAO": 343, "GARAN": 733}
FON = {"ZBJ": 54963, "AFT": 62766}

def yahoo(sym):
    try:
        h = yf.Ticker(sym).history(period="10d")["Close"].dropna()
        return float(h.iloc[-1]), float(h.iloc[-2])
    except Exception:
        return None

def tefas(kod):
    try:
        bit = datetime.now()
        bas = bit - timedelta(days=10)
        r = requests.post(
            "https://www.tefas.gov.tr/api/DB/BindHistoryInfo",
            data={"fontip": "YAT", "fonkod": kod,
                  "bastarih": bas.strftime("%d.%m.%Y"),
                  "bittarih": bit.strftime("%d.%m.%Y")},
            headers={"User-Agent": "Mozilla/5.0",
                     "Referer": "https://www.tefas.gov.tr/TarihselVeriler.aspx"},
            timeout=25)
        d = sorted(r.json()["data"], key=lambda x: str(x["TARIH"]))
        return float(d[-1]["FIYAT"]), float(d[-2]["FIYAT"])
    except Exception:
        return None

satirlar, eksik = [], []
toplam, onceki = 0.0, 0.0

def ekle(ad, miktar, fiyat, ceviri=1.0, ceviri_onceki=None):
    """fiyat=(simdi, onceki); TL değeri hesaplar."""
    global toplam, onceki
    if fiyat is None:
        eksik.append(ad)
        return
    s, o = fiyat
    c0 = ceviri_onceki if ceviri_onceki is not None else ceviri
    deger, deger_o = miktar * s * ceviri, miktar * o * c0
    toplam += deger
    onceki += deger_o
    satirlar.append((ad, s, (s / o - 1) * 100, deger))

usd = yahoo("USDTRY=X")
ons = yahoo("GC=F")

if usd:
    ekle("USDTRY (20.000$)", USD, usd)
if usd and ons:
    gram = (ons[0] * usd[0] / 31.1035, ons[1] * usd[1] / 31.1035)
    ekle("Gram altın", GRAM, gram)
else:
    eksik.append("Gram altın")

for k, m in HISSE.items():
    ekle(k, m, yahoo(f"{k}.IS"))
for k, m in FON.items():
    ekle(k, m, tefas(k))

msg = [f"📊 Portföy Raporu {datetime.now():%d.%m.%Y}", ""]
for ad, fiyat, yuzde, deger in satirlar:
    ok = "🟢" if yuzde >= 0 else "🔴"
    pay = deger / toplam * 100 if toplam else 0
    msg.append(f"{ok} {ad}: {fiyat:,.2f} ({yuzde:+.2f}%) | pay %{pay:.1f}")
if toplam:
    fark = toplam - onceki
    msg += ["", f"Toplam: {toplam:,.0f} TL",
            f"Günlük değişim: {fark:+,.0f} TL ({(toplam/onceki-1)*100:+.2f}%)"]
if eksik:
    msg += ["", "⚠️ Veri alınamadı: " + ", ".join(eksik)]
msg += ["", "Bilgi amaçlıdır, yatırım tavsiyesi değildir."]

requests.post(
    f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
    data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": "\n".join(msg)})