import os, requests
r = requests.post(
    f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
    data={"chat_id": os.environ["TELEGRAM_CHAT_ID"],
          "text": "Merhaba! Finans asistanı çalışıyor ✅"},
)
print(r.status_code)
