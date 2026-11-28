import os
import re
import json
import datetime
import urllib.request
import urllib.error

API_KEY = os.environ["ANTHROPIC_API_KEY"]
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = os.environ["CHANNEL"]  # masalan: @algebrain
MODEL = os.environ.get("MODEL") or "claude-sonnet-5-5"

# Toshkent vaqti (UTC+5)
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5)))

KUNLAR = [
    "algebraik masala (tenglama yoki ifoda, javobi yashirin)",                            # Dushanba
    "'Miya mashqi' – mantiqiy jumboq (javobi yashirin)",                                  # Seshanba
    "tipik xato tahlili – o'quvchilar ko'p adashadigan joy va to'g'ri yechim",            # Chorshanba
    "olimpiada uslubidagi masala (javobi yashirin)",                                      # Payshanba
    "tezkor hisoblash yoki algebraik lifehack (formulaning ma'nosi bilan)",               # Juma
    "hayotdagi algebra (foiz, pul, tezlik, nisbat)",                                      # Shanba
    "haftalik challenge – biroz qiyinroq masala (javobi yashirin)",                       # Yakshanba
]
post_turi = KUNLAR[now.weekday()]

PROMPT = f"""Sen tajribali matematika o'qituvchisi va "Algebrain" Telegram kanalining muallifisan.
Kanal g'oyasi: algebra va mantiq orqali miyani charxlash – yodlash emas, fikrlash.
Auditoriya: 5–11-sinf o'quvchilari, abituriyentlar, ota-onalar va o'qituvchilar.

Bugungi sana: {now.strftime('%Y-%m-%d')}
Bugungi post turi: {post_turi}

Talablar:
1. Faqat o'zbek tilida (lotin yozuvida), xatosiz yoz.
2. Uzunligi: 80–150 so'z.
3. Boshida qiziqtiruvchi bitta jumla va mos emoji bo'lsin.
4. Masala bo'lsa, javobni (va qisqa yechimni) bitta <tg-spoiler>...</tg-spoiler> ichiga yoz va uni albatta </tg-spoiler> bilan yop. Spoiler ichida boshqa teg (<b> va h.k.) ishlatma.
5. Hisoblarni ikki marta tekshir: javob 100% to'g'ri bo'lishi shart.
6. Darajalarni x², x³ ko'rinishida yoz. LaTeX, ** va # belgilarini ishlatma. Qalin yozuv uchun faqat <b>...</b> ishlat. < va > belgilarini matematik belgi sifatida ishlatma, o'rniga "kichik", "katta" so'zlarini yoz.
7. Oxirida obunachiga savol yoki chaqiriq ber (masalan: "Javobingizni izohlarda yozing 👇").
8. Eng oxirgi qatorda: 🧠 Algebrain | {CHANNEL}
9. Faqat post matnini yoz: hech qanday izoh yoki kirish so'zi qo'shma."""


def post_json(url, payload, headers=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"content-type": "application/json", **(headers or {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"XATO {e.code}: {e.read().decode('utf-8')}")


# 1. Claude post yozadi
javob = post_json(
    "https://api.anthropic.com/v1/messages",
    {
        "model": MODEL,
        "max_tokens": 2500,
        "messages": [{"role": "user", "content": PROMPT}],
    },
    {"x-api-key": API_KEY, "anthropic-version": "2023-06-01"},
)
matn = "".join(b.get("text", "") for b in javob["content"] if b.get("type") == "text").strip()
print("POST MATNI:\n", matn)

# Yopilmay qolgan teglarni yopish
for teg in ("tg-spoiler", "b"):
    ochiq = matn.count(f"<{teg}>") - matn.count(f"</{teg}>")
    if ochiq > 0:
        matn += f"</{teg}>" * ochiq

# 2. Bot kanalga joylaydi
tg_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
try:
    post_json(tg_url, {"chat_id": CHANNEL, "text": matn, "parse_mode": "HTML"})
except SystemExit as e:
    if "parse entities" not in str(e):
        raise  # boshqa xato (masalan, bot admin emas) – to'xtatamiz
    # HTML xato bo'lsa, teglarsiz oddiy matn sifatida yuboradi
    print("HTML bilan yuborilmadi, oddiy matn sifatida yuborilmoqda:", e)
    oddiy = re.sub(r"</?(b|i|u|tg-spoiler)>", "", matn)
    post_json(tg_url, {"chat_id": CHANNEL, "text": oddiy})

print("Post kanalga joylandi ✅")
