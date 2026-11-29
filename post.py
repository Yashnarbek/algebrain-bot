import os
import re
import json
import random
import datetime
import urllib.request
import urllib.error

API_KEY = os.environ["ANTHROPIC_API_KEY"]
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = os.environ["CHANNEL"]  # masalan: @algebrain
MODEL = os.environ.get("MODEL") or "claude-sonnet-5-5"
TARIX_FAYL = "tarix.txt"  # oldingi postlar ro'yxati (takrorlanmasligi uchun)

# Toshkent vaqti (UTC+5)
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5)))

# Hafta kuni bo'yicha post turi va har biri uchun mavzular banki
KUNLAR = [
    ("algebraik masala (javobi yashirin)",  # Dushanba
     ["chiziqli tenglama", "tenglamalar sistemasi", "kvadrat tenglama", "Viyet teoremasi",
      "qisqa ko'paytirish formulalari", "modulli tenglama", "daraja xossalari",
      "kasr ifodalarni soddalashtirish", "parametrli tenglama", "tengsizlik"]),
    ("'Miya mashqi' – mantiqiy jumboq (javobi yashirin)",  # Seshanba
     ["rost-yolg'onchilar", "tortish va tarozi", "sonli ketma-ketlik qonuniyati", "gugurt cho'plari",
      "yosh haqidagi jumboq", "soat va kalendar", "kombinatorika (nechta usul)", "Dirixle prinsipi",
      "shaxmat taxtasi", "raqamli rebus"]),
    ("tipik xato tahlili – o'quvchilar ko'p adashadigan joy va to'g'ri yechim",  # Chorshanba
     ["(a+b)² ni a²+b² deb yozish", "manfiy sonni kvadratga ko'tarish", "kasrlarni qo'shish",
      "qavs oldidagi minus", "tenglamani noma'lumga bo'lib yuborish", "foizni noto'g'ri hisoblash",
      "ildiz ostidan chiqarish", "amallar tartibi", "tengsizlikni manfiy songa ko'paytirish",
      "nolga bo'lish"]),
    ("olimpiada uslubidagi masala (javobi yashirin)",  # Payshanba
     ["bo'linish va qoldiqlar", "oxirgi raqamni topish", "juft-toqlik", "eng katta/eng kichik qiymat",
      "raqamlar yig'indisi", "tub sonlar", "EKUB va EKUK", "invariant", "tenglama butun sonlarda",
      "teskari yurish usuli"]),
    ("tezkor hisoblash yoki algebraik lifehack (formulaning ma'nosi bilan)",  # Juma
     ["11 ga ko'paytirish", "5 bilan tugagan sonni kvadratga ko'tarish", "100 ga yaqin sonlarni ko'paytirish",
      "kvadratlar ayirmasi orqali hisoblash", "9 ga bo'linish belgisi", "foizlarni tez hisoblash",
      "25 ga ko'paytirish", "ketma-ket sonlar yig'indisi (Gauss)", "kasrlarni tez taqqoslash",
      "ikki xonali sonlarni ko'paytirish"]),
    ("hayotdagi algebra (foiz, pul, tezlik, nisbat)",  # Shanba
     ["chegirma va narx", "bank omonati foizi", "harakat masalasi", "ish unumdorligi",
      "aralashma va eritma", "retsept va proporsiya", "telefon tarifi tanlash", "taksi narxi",
      "sport natijalari statistikasi", "vaqt rejalashtirish"]),
    ("haftalik challenge – biroz qiyinroq masala (javobi yashirin)",  # Yakshanba
     ["simmetrik ifodalar", "funksional tenglama", "yig'indini hisoblash (teleskopik)",
      "irratsional tenglama", "ikki noma'lumli butun sonli tenglama", "progressiya",
      "eng katta qiymat (tengsizlik orqali)", "kombinatorika", "geometriya va algebra",
      "qoldiqlar va daraja"]),
]
post_turi, mavzular = KUNLAR[now.weekday()]
mavzu = random.choice(mavzular)
daraja = random.choice(["5–6-sinf", "7–8-sinf", "9–11-sinf"])

# Oldingi postlar (oxirgi 40 tasi)
tarix = []
if os.path.exists(TARIX_FAYL):
    with open(TARIX_FAYL, encoding="utf-8") as f:
        tarix = [q.strip() for q in f if q.strip()][-40:]
tarix_matni = "\n".join(f"- {q}" for q in tarix) if tarix else "(hali yo'q)"

PROMPT = f"""Sen tajribali matematika o'qituvchisi va "Algebrain" Telegram kanalining muallifisan.
Kanal g'oyasi: algebra va mantiq orqali miyani charxlash – yodlash emas, fikrlash.
Auditoriya: 5–11-sinf o'quvchilari, abituriyentlar, ota-onalar va o'qituvchilar.

Bugungi sana: {now.strftime('%Y-%m-%d')}
Bugungi post turi: {post_turi}
Bugungi mavzu: {mavzu}
Qiyinlik darajasi: {daraja}

Oldingi postlar (bularni va ularga o'xshash masalalarni TAKRORLAMA, yangi g'oya o'ylab top):
{tarix_matni}

Talablar:
1. Faqat o'zbek tilida (lotin yozuvida), xatosiz yoz.
2. Uzunligi: 80–150 so'z.
3. Boshida qiziqtiruvchi bitta jumla va mos emoji bo'lsin.
4. Masala bo'lsa, javobni (va qisqa yechimni) bitta <tg-spoiler>...</tg-spoiler> ichiga yoz va uni albatta </tg-spoiler> bilan yop. Spoiler ichida boshqa teg (<b> va h.k.) ishlatma.
5. Hisoblarni ikki marta tekshir: javob 100% to'g'ri bo'lishi shart.
6. Darajalarni x², x³ ko'rinishida yoz. LaTeX, ** va # belgilarini ishlatma. Qalin yozuv uchun faqat <b>...</b> ishlat. < va > belgilarini matematik belgi sifatida ishlatma, o'rniga "kichik", "katta" so'zlarini yoz.
7. Oxirida obunachiga savol yoki chaqiriq ber (masalan: "Javobingizni izohlarda yozing 👇").
8. Post oxirgi qatori: 🧠 Algebrain | {CHANNEL}
9. Postdan keyin, ALOHIDA qatorda, shunday yoz: ###MAVZU: <bu post masalasining 10–15 so'zli qisqa tavsifi>
10. Boshqa hech qanday izoh yoki kirish so'zi qo'shma."""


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

# Mavzu qatorini ajratib olish (kanalga chiqmaydi)
qisqa = f"{post_turi} – {mavzu}"
m = re.search(r"###\s*MAVZU:\s*(.+)", matn)
if m:
    qisqa = m.group(1).strip()
    matn = matn[:m.start()].strip()
print("MAVZU:", mavzu, "| DARAJA:", daraja)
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

# 3. Tarixga yozib qo'yish
with open(TARIX_FAYL, "a", encoding="utf-8") as f:
    f.write(f"{now.strftime('%Y-%m-%d')}: {qisqa}\n")

print("Post kanalga joylandi ✅")
