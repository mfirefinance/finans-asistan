import os, requests, yfinance as yf

LISTE = """AEFES AKBNK AKSA AKSEN ALARK ALFAS ARCLK ASELS ASTOR BIMAS BRSAN BRYAT
BTCIM CCOLA CIMSA CWENE DOAS DOHOL ECILC EGEEN EKGYO ENJSA ENKAI EREGL EUPWR
FROTO GARAN GENIL GESAN GUBRF HALKB HEKTS ISCTR ISGYO KCAER KCHOL KONTR KOZAA
KOZAL KRDMD MAVI MGROS MIATK ODAS OTKAR OYAKC PETKM PGSUS SAHOL SASA SISE
SKBNK SMRTG SOKM TAVHL TCELL THYAO TKFEN TOASO TSKB TTKOM TTRAK TUKAS TUPRS
TURSG ULKER VAKBN VESTL YKBNK ZOREN""".split()

veri = yf.download([t + ".IS" for t in LISTE], period="9mo", group_by="ticker",
                   auto_adjust=True, progress=False, threads=True)
endeks = yf.Ticker("XU100.IS").history(period="9mo")["Close"].dropna()
end_getiri = endeks.iloc[-1] / endeks.iloc[-21] - 1

adaylar = []
for t in LISTE:
    try:
        df = veri[t + ".IS"].dropna()
        if len(df) < 70:
            continue
        c, v = df["Close"], df["Volume"]
        son = float(c.iloc[-1])
        gun = (son / float(c.iloc[-2]) - 1) * 100
        hacim = float(v.iloc[-1] / v.iloc[-21:-1].mean())
        zirve = float(c.iloc[-61:-1].max())
        kirilim = son > zirve
        rs = (son / float(c.iloc[-21]) - 1) - end_getiri

        puan, neden = 0, []
        if kirilim:
            puan += 2
            neden.append("3 aylık zirve kırıldı")
        if hacim >= 3:
            puan += 2
            neden.append(f"hacim {hacim:.1f}x")
        elif hacim >= 2:
            puan += 1
            neden.append(f"hacim {hacim:.1f}x")
        if rs > 0.05:
            puan += 1
            neden.append(f"endekse göre %{rs*100:.0f} güçlü (1 ay)")
        if gun < 0.5:
            puan -= 2  # yükselmeyen hisseyi eleyelim
        if puan >= 3:
            bozulur = zirve if kirilim else float(c.iloc[-11:].min())
            adaylar.append((puan, t, son, gun, neden, bozulur))
    except Exception:
        continue

adaylar.sort(reverse=True)
msg = ["🔎 BIST100 Çıkış Adayları", ""]
if not adaylar:
    msg.append("Bugün güçlü sinyal veren aday yok.")
for puan, t, son, gun, neden, bozulur in adaylar[:5]:
    msg.append(f"{t}: {son:.2f} ({gun:+.1f}%)")
    msg.append("  " + ", ".join(neden))
    msg.append(f"  Sinyal bozulur: {bozulur:.2f} altı")
    msg.append("")
msg.append("Teknik tarama sonucudur, KAP haberi dahil değil. Yatırım tavsiyesi değildir.")

requests.post(
    f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
    data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": "\n".join(msg)})