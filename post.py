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
TARIX_FAYL = "tarix.txt"  # oldingi savollar ro'yxati (takrorlanmasligi uchun)

# Toshkent vaqti (UTC+5)
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5)))
bugun_sana = now.strftime("%Y-%m-%d")

# Bugun post allaqachon chiqqan bo'lsa – qayta chiqarmaymiz (qo'lda ishga tushirish bundan mustasno)
if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and os.path.exists("bugun.json"):
    with open("bugun.json", encoding="utf-8") as f:
        if json.load(f).get("sana") == bugun_sana:
            print("Bugungi post allaqachon chiqqan ✅")
            raise SystemExit(0)

# Mavzular banki – har kuni har bir savol uchun tasodifiy mavzu tanlanadi
MANTIQ = ["rost-yolg'onchilar", "tarozi va tortish", "sonli ketma-ketlik qonuniyati", "gugurt cho'plari",
          "yosh haqidagi jumboq", "soat va kalendar", "kombinatorika (nechta usul)", "Dirixle prinsipi",
          "shaxmat taxtasi", "raqamli rebus", "daryodan o'tish", "qutilar va sharlar", "kim qayerda o'tiradi",
          "sehrli kvadrat", "ko'rinmas hiyla (aldamchi savol)"]
SINF_5_6 = ["kasrlar", "o'nli kasrlar", "foiz", "EKUB va EKUK", "bo'linish belgilari", "harakat masalasi",
            "perimetr va yuza", "tenglama", "nisbat va proporsiya", "manfiy sonlar", "o'rta arifmetik",
            "ish unumdorligi", "pul va narx masalasi", "burchaklar", "raqamlar bilan hiyla"]
SINF_7_8 = ["chiziqli tenglama", "tenglamalar sistemasi", "qisqa ko'paytirish formulalari", "daraja xossalari",
            "ko'phadlar", "chiziqli funksiya", "kvadrat ildiz", "kvadrat tenglama", "Pifagor teoremasi",
            "uchburchak burchaklari", "modul", "tengsizlik", "foiz va aralashma", "o'xshash uchburchaklar",
            "algebraik kasrlar"]
mavzu1, mavzu2, mavzu3 = random.choice(MANTIQ), random.choice(SINF_5_6), random.choice(SINF_7_8)

# Oldingi savollar (oxirgi 30 kun)
tarix = []
if os.path.exists(TARIX_FAYL):
    with open(TARIX_FAYL, encoding="utf-8") as f:
        tarix = [q.strip() for q in f if q.strip()][-30:]
tarix_matni = "\n".join(f"- {q}" for q in tarix) if tarix else "(hali yo'q)"

PROMPT = f"""Sen tajribali matematika o'qituvchisi va "Algebrain" Telegram kanalining muallifisan.
Kanal g'oyasi: algebra va mantiq orqali miyani charxlash – yodlash emas, fikrlash.

Bugungi sana: {bugun_sana}
Bugun bitta postda 3 ta savol bo'ladi:
1) Mantiqiy savol – mavzu: {mavzu1}
2) 5–6-sinflar uchun savol – mavzu: {mavzu2}
3) 7–8-sinflar uchun savol – mavzu: {mavzu3}

Oldingi kunlardagi savollar (bularni va ularga o'xshashlarini TAKRORLAMA):
{tarix_matni}

Post tuzilishi:
- Boshida qiziqtiruvchi bitta jumla va emoji.
- Savollar shunday belgilansin:
  🧩 <b>1. Mantiqiy savol</b>
  📘 <b>2. 5–6-sinflar uchun</b>
  📗 <b>3. 7–8-sinflar uchun</b>
- Savollardan keyin: "✍️ Javoblarni izohda shunday yozing: 1) ... 2) ... 3) ..." va "Natijalar – bugun kechqurun!"
- Keyin ulashishga undovchi, o'quvchining g'ururini qitiqlovchi, chaqiruvchi 1–2 jumla. Har kuni yangicha yoz. Uslub namunalari:
  "Bu savollarni matematika o'qiyotgan do'stingizga yuboring – qani, u ham yecha olarmikan? 😏"
  "Sinfdoshingizga jo'nating. Qani, sizdan aqllimikan? 🤔"
  "O'zingizni eng zo'r deb o'ylaysizmi? Do'stlaringizga yuborib, tekshirib ko'ring! 🔥"
- Eng oxirgi qatorda: 🧠 Algebrain | {CHANNEL}

Talablar:
1. Faqat o'zbek tilida (lotin yozuvida), xatosiz yoz.
2. Har bir savol qisqa va aniq (1–3 jumla), javobi bitta aniq son yoki so'z bo'lsin.
3. Postda JAVOB HAM, YECHIM HAM, ISHORA HAM BO'LMASIN.
4. Har bir savolni o'zing yechib, javobni ikki marta tekshir – 100% to'g'ri bo'lishi shart.
5. Darajalarni x², x³ ko'rinishida yoz. LaTeX, ** va # belgilarini ishlatma. Qalin yozuv uchun faqat <b>...</b>.
   < va > belgilarini matematik belgi sifatida ishlatma ("kichik", "katta" deb yoz).
6. Postdan keyin, har biri ALOHIDA qatorda (bular kanalga chiqmaydi):
###JAVOBLAR: 1) <javob> 2) <javob> 3) <javob>
###YECHIMLAR:
1) <1–3 qatorli qisqa yechim>
2) <1–3 qatorli qisqa yechim>
3) <1–3 qatorli qisqa yechim>
###RASM: <rasmga yoziladigan qisqa chaqiruvchi jumla, 60 belgidan oshmasin, emoji va tegsiz, masalan: "Bugun 3 ta savol. Nechtasini yecha olasan?">
###MAVZU: <3 ta savolning juda qisqa tavsifi, bitta qatorda>
7. Boshqa hech qanday izoh yoki kirish so'zi qo'shma."""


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
    {"model": MODEL, "max_tokens": 4000, "messages": [{"role": "user", "content": PROMPT}]},
    {"x-api-key": API_KEY, "anthropic-version": "2023-06-01"},
)
matn = "".join(b.get("text", "") for b in javob["content"] if b.get("type") == "text").strip()


def bolim(nom):
    """###NOM: dan keyingi matnni keyingi ### gacha oladi."""
    b = re.search(rf"###\s*{nom}:\s*(.*?)(?=\n\s*###|\Z)", matn, re.S)
    return b.group(1).strip() if b else ""


javoblar_matni = bolim("JAVOBLAR")
yechimlar_matni = bolim("YECHIMLAR")
rasm_matni = bolim("RASM") or "Bugun 3 ta savol. Nechtasini yecha olasan?"
qisqa = bolim("MAVZU") or f"{mavzu1}; {mavzu2}; {mavzu3}"
birinchi = re.search(r"###\s*(JAVOBLAR|YECHIMLAR|RASM|MAVZU):", matn)
if birinchi:
    matn = matn[:birinchi.start()].strip()

# Ehtiyot chorasi: postda yashirin javob qolgan bo'lsa – olib tashlaymiz
matn = re.sub(r"<tg-spoiler>.*?(</tg-spoiler>|$)", "", matn, flags=re.S).strip()
for teg in ("b",):
    ochiq = matn.count(f"<{teg}>") - matn.count(f"</{teg}>")
    if ochiq > 0:
        matn += f"</{teg}>" * ochiq

print("POST MATNI:\n", matn)
print("JAVOBLAR:", javoblar_matni)
print("YECHIMLAR:\n", yechimlar_matni)
if not javoblar_matni:
    print("⚠️ Diqqat: javoblar topilmadi – kechki natija to'liq bo'lmasligi mumkin.")

# 2. Rasm yasash
rasm = None
try:
    import rasm as rasm_modul
    rasm = rasm_modul.yasash(rasm_matni, "Kunlik 3 savol", CHANNEL, now.weekday())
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
        return post_json(tg_url, {"chat_id": CHANNEL, "text": re.sub(r"</?(b|i|u)>", "", t)})


# 3. Kanalga joylash
natijalar = []
korinadigan_uzunlik = len(re.sub(r"<[^>]+>", "", matn))
if rasm and korinadigan_uzunlik <= 1000:
    # Rasm + matn bitta postda (izoh sifatida)
    try:
        natijalar.append(rasm_yuborish(rasm, matn))
    except SystemExit as e:
        if "parse entities" not in str(e):
            raise
        natijalar.append(rasm_yuborish(rasm, re.sub(r"</?(b|i|u)>", "", matn), html=False))
elif rasm:
    # Matn uzun – avval rasm, keyin matn
    natijalar.append(rasm_yuborish(rasm))
    natijalar.append(matn_yuborish(matn))
else:
    natijalar.append(matn_yuborish(matn))

# Kechki natijalar uchun bugungi post ma'lumotini saqlash
xabar_idlar = [j["result"]["message_id"] for j in natijalar if j and j.get("ok")]
with open("bugun.json", "w", encoding="utf-8") as f:
    json.dump({"sana": bugun_sana, "xabar_idlar": xabar_idlar, "post": matn,
               "javoblar": javoblar_matni, "yechimlar": yechimlar_matni,
               "e_lon_qilindi": False}, f, ensure_ascii=False, indent=1)

# 4. Tarixga yozib qo'yish
with open(TARIX_FAYL, "a", encoding="utf-8") as f:
    f.write(f"{bugun_sana}: {qisqa}\n")

print("Post kanalga joylandi ✅")
