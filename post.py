import os
import re
import json
import random
import datetime
import urllib.request
import urllib.error
import uuid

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
YORLIQLAR = ["Algebraik masala", "Miya mashqi", "Tipik xato", "Olimpiada masalasi",
             "Tezkor hisoblash", "Hayotdagi algebra", "Haftalik challenge"]
post_turi, mavzular = KUNLAR[now.weekday()]
yorliq = YORLIQLAR[now.weekday()]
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
4. Masala yoki savol bo'lsa, postda JAVOB HAM, YECHIM HAM, ISHORA HAM BO'LMASIN – o'quvchilar o'zlari yechib, izohda javob yozishsin. Javob va yechim kechqurun alohida e'lon qilinadi.
5. Hisoblarni ikki marta tekshir: javob 100% to'g'ri bo'lishi shart.
6. Darajalarni x², x³ ko'rinishida yoz. LaTeX, ** va # belgilarini ishlatma. Qalin yozuv uchun faqat <b>...</b> ishlat. < va > belgilarini matematik belgi sifatida ishlatma, o'rniga "kichik", "katta" so'zlarini yoz.
7. Oxirida chaqiriq ber (masalan: "Javobingizni izohlarda yozing 👇 To'g'ri javob va yechim – bugun kechqurun!").
8. Post oxirgi qatori: 🧠 Algebrain | {CHANNEL}
9. Postdan keyin (masala bo'lsa) ALOHIDA qatorda: ###JAVOB: <faqat yakuniy javob>
   Keyingi qatorda: ###YECHIM: <3–6 qatorli qisqa, tushunarli yechim; teg ishlatma>
   Masala bo'lmasa, bu ikki qatorni yozma.
10. Keyin ALOHIDA qatorda: ###RASM: <rasmga yoziladigan asosiy matn – masala sharti yoki asosiy formula, 90 belgidan oshmasin, emoji va tegsiz, javobni oshkor qilmasin>
11. Oxirida ALOHIDA qatorda: ###MAVZU: <bu post masalasining 10–15 so'zli qisqa tavsifi>
12. Boshqa hech qanday izoh yoki kirish so'zi qo'shma."""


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
def bolim(nom):
    """###NOM: dan keyingi matnni keyingi ### gacha oladi."""
    b = re.search(rf"###\s*{nom}:\s*(.*?)(?=\n\s*###|\Z)", matn, re.S)
    return b.group(1).strip() if b else ""


qisqa = bolim("MAVZU") or f"{post_turi} – {mavzu}"
rasm_matni = bolim("RASM") or mavzu
javob_matni = bolim("JAVOB")
yechim_matni = bolim("YECHIM")
birinchi = re.search(r"###\s*(JAVOB|YECHIM|RASM|MAVZU):", matn)
if birinchi:
    matn = matn[:birinchi.start()].strip()

# Ehtiyot chorasi: postda yashirin javob qolgan bo'lsa – olib tashlaymiz
for sp in re.findall(r"<tg-spoiler>(.*?)</tg-spoiler>", matn, re.S):
    if not javob_matni:
        javob_matni = sp.strip()
matn = re.sub(r"<tg-spoiler>.*?(</tg-spoiler>|$)", "", matn, flags=re.S).strip()
print("JAVOB:", javob_matni)
print("YECHIM:", yechim_matni)

# Yopilmay qolgan teglarni yopish
for teg in ("tg-spoiler", "b"):
    ochiq = matn.count(f"<{teg}>") - matn.count(f"</{teg}>")
    if ochiq > 0:
        matn += f"</{teg}>" * ochiq

# 2. Rasm yasash
rasm = None
try:
    import rasm as rasm_modul
    rasm = rasm_modul.yasash(rasm_matni, yorliq, CHANNEL, now.weekday())
except Exception as e:
    print("Rasm yasalmadi, faqat matn yuboriladi:", e)


def rasm_yuborish(fayl, izoh=None, html=True):
    """Telegram'ga rasm yuboradi (multipart/form-data)."""
    chegara = uuid.uuid4().hex
    maydonlar = {"chat_id": CHANNEL}
    if izoh:
        maydonlar["caption"] = izoh
        if html:
            maydonlar["parse_mode"] = "HTML"
    tana = b""
    for k, v in maydonlar.items():
        tana += f"--{chegara}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8")
    with open(fayl, "rb") as f:
        tana += (f"--{chegara}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"post.png\"\r\n"
                 "Content-Type: image/png\r\n\r\n").encode("utf-8") + f.read() + b"\r\n"
    tana += f"--{chegara}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto", data=tana,
        headers={"content-type": f"multipart/form-data; boundary={chegara}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"XATO {e.code}: {e.read().decode('utf-8')}")


def matn_yuborish(t):
    tg_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        return post_json(tg_url, {"chat_id": CHANNEL, "text": t, "parse_mode": "HTML"})
    except SystemExit as e:
        if "parse entities" not in str(e):
            raise
        print("HTML bilan yuborilmadi, oddiy matn sifatida yuborilmoqda:", e)
        return post_json(tg_url, {"chat_id": CHANNEL, "text": re.sub(r"</?(b|i|u|tg-spoiler)>", "", t)})


# 3. Kanalga joylash
javoblar = []
korinadigan_uzunlik = len(re.sub(r"<[^>]+>", "", matn))
if rasm and korinadigan_uzunlik <= 1000:
    # Rasm + matn bitta postda (izoh sifatida)
    try:
        javoblar.append(rasm_yuborish(rasm, matn))
    except SystemExit as e:
        if "parse entities" not in str(e):
            raise
        print("HTML bilan yuborilmadi, oddiy matn sifatida yuborilmoqda:", e)
        javoblar.append(rasm_yuborish(rasm, re.sub(r"</?(b|i|u|tg-spoiler)>", "", matn), html=False))
elif rasm:
    # Matn uzun – avval rasm, keyin matn
    javoblar.append(rasm_yuborish(rasm))
    javoblar.append(matn_yuborish(matn))
else:
    javoblar.append(matn_yuborish(matn))

# Kechki natijalar uchun bugungi post ma'lumotini saqlash
xabar_idlar = [j["result"]["message_id"] for j in javoblar if j and j.get("ok")]
with open("bugun.json", "w", encoding="utf-8") as f:
    json.dump({"sana": now.strftime("%Y-%m-%d"), "xabar_idlar": xabar_idlar,
               "post": matn, "javob": javob_matni, "yechim": yechim_matni,
               "e_lon_qilindi": False}, f, ensure_ascii=False, indent=1)

# 4. Tarixga yozib qo'yish
with open(TARIX_FAYL, "a", encoding="utf-8") as f:
    f.write(f"{now.strftime('%Y-%m-%d')}: {qisqa}\n")

print("Post kanalga joylandi ✅")
