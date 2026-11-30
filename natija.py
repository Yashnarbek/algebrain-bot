"""Kun oxirida izohlarni tahlil qilib, to'g'ri javob berganlarni kanalga e'lon qiladi."""
import os
import re
import json
import html
import urllib.request
import urllib.error

API_KEY = os.environ["ANTHROPIC_API_KEY"]
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = os.environ["CHANNEL"]
MODEL = os.environ.get("MODEL") or "claude-sonnet-5-5"
TG = f"https://api.telegram.org/bot{BOT_TOKEN}"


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


# 1. Bugungi post ma'lumoti
if not os.path.exists("bugun.json"):
    raise SystemExit("bugun.json topilmadi – bugun post chiqmagan.")
with open("bugun.json", encoding="utf-8") as f:
    bugun = json.load(f)
import datetime
bugungi_sana = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime("%Y-%m-%d")
if bugun.get("sana") != bugungi_sana:
    print("Bugun hali post chiqmagan – natija e'lon qilinmaydi.")
    raise SystemExit(0)
if bugun.get("e_lon_qilindi"):
    print("Bugungi natijalar allaqachon e'lon qilingan.")
    raise SystemExit(0)
kanal_idlar = set(bugun["xabar_idlar"])

# 2. Muhokama guruhidagi xabarlarni olish
yangilanishlar = post_json(f"{TG}/getUpdates", {"allowed_updates": ["message"], "limit": 100})["result"]
xabarlar = [u["message"] for u in yangilanishlar if "message" in u]
# getUpdates bir martada 100 tagacha beradi – qolganlarini ham olamiz
while len(yangilanishlar) == 100:
    yangilanishlar = post_json(f"{TG}/getUpdates", {"allowed_updates": ["message"], "limit": 100,
                                                     "offset": yangilanishlar[-1]["update_id"] + 1})["result"]
    xabarlar += [u["message"] for u in yangilanishlar if "message" in u]

# Kanal postining guruhdagi nusxasi (izohlar shunga javob sifatida yoziladi)
mavzu_idlar = set()
for x in xabarlar:
    if x.get("is_automatic_forward"):
        asl_id = x.get("forward_from_message_id") or (x.get("forward_origin") or {}).get("message_id")
        if asl_id in kanal_idlar:
            mavzu_idlar.add(x["message_id"])

izohlar = []
for x in xabarlar:
    if x.get("is_automatic_forward"):
        continue
    ota = (x.get("reply_to_message") or {}).get("message_id")
    if x.get("message_thread_id") in mavzu_idlar or ota in mavzu_idlar:
        matn = x.get("text") or x.get("caption") or ""
        if not matn.strip():
            continue
        u = x.get("from") or {}
        if x.get("sender_chat"):
            ism, username = x["sender_chat"].get("title", "Anonim"), x["sender_chat"].get("username")
        else:
            ism = " ".join(filter(None, [u.get("first_name"), u.get("last_name")])) or "Anonim"
            username = u.get("username")
        izohlar.append({"id": len(izohlar), "ism": ism, "username": username,
                        "vaqt": x["date"], "matn": matn[:500]})

print(f"Topilgan izohlar soni: {len(izohlar)}")

# 3. Claude izohlarni tekshiradi
ballar = {}  # odam -> {"ism", "username", "togri": set(), "vaqt"}
if izohlar:
    prompt = f"""Quyida Telegram kanaldagi bugungi post (3 ta savol) va unga yozilgan izohlar berilgan.

POST:
{bugun['post']}

TO'G'RI JAVOBLAR: {bugun.get('javoblar', '')}
YECHIMLAR:
{bugun.get('yechimlar', '')}

IZOHLAR (JSON):
{json.dumps([{"id": i["id"], "matn": i["matn"]} for i in izohlar], ensure_ascii=False)}

Vazifa: har bir izohda qaysi savollarga (1, 2, 3) TO'G'RI javob berilganini aniqla.
- Javob boshqa ko'rinishda yozilgan bo'lsa ham (4, "to'rt", "x=4") qiymati to'g'ri bo'lsa – to'g'ri.
- Izohda raqamlanmagan bitta javob bo'lsa, u qaysi savolning to'g'ri javobiga mos kelsa – o'shanga hisobla.
- Faqat savol, gap yoki noto'g'ri javob – hisoblama.
Faqat JSON qaytar, boshqa hech narsa yozma:
{{"natijalar": [{{"id": 0, "togri": [1, 3]}}, {{"id": 1, "togri": []}}]}}"""
    j = post_json(
        "https://api.anthropic.com/v1/messages",
        {"model": MODEL, "max_tokens": 4000, "messages": [{"role": "user", "content": prompt}]},
        {"x-api-key": API_KEY, "anthropic-version": "2023-06-01"},
    )
    javob = "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")
    m = re.search(r"\{.*\}", javob, re.S)
    tekshiruv = json.loads(m.group(0)).get("natijalar", []) if m else []
    togri_by_id = {t["id"]: {n for n in t.get("togri", []) if n in (1, 2, 3)} for t in tekshiruv}

    # Bir odamning barcha izohlari birlashtiriladi
    for i in sorted(izohlar, key=lambda z: z["vaqt"]):
        kalit = i["username"] or i["ism"]
        odam = ballar.setdefault(kalit, {"ism": i["ism"], "username": i["username"],
                                         "togri": set(), "vaqt": i["vaqt"]})
        odam["togri"] |= togri_by_id.get(i["id"], set())


def royxat(odamlar, chegara=40):
    qatorlar = []
    for o in odamlar[:chegara]:
        nom = html.escape(o["ism"])
        if o["username"]:
            nom += f" (@{o['username']})"
        qatorlar.append(f"• {nom}")
    if len(odamlar) > chegara:
        qatorlar.append(f"• … va yana {len(odamlar) - chegara} kishi")
    return "\n".join(qatorlar)


# 4. Kanalga e'lon
guruhlar = {3: [], 2: [], 1: []}
for o in sorted(ballar.values(), key=lambda z: z["vaqt"]):
    if len(o["togri"]) in guruhlar:
        guruhlar[len(o["togri"])].append(o)

qismlar = ["📢 <b>Bugungi 3 ta savol natijalari</b>"]
if bugun.get("javoblar"):
    qismlar.append(f"✅ <b>To'g'ri javoblar:</b> {html.escape(bugun['javoblar'])}")
if bugun.get("yechimlar"):
    qismlar.append(f"📝 <b>Yechimlar:</b>\n{html.escape(bugun['yechimlar'])}")

sarlavhalar = {3: "🏆 <b>3/3 – hammasini topganlar:</b>",
               2: "🥈 <b>2/3 topganlar:</b>",
               1: "🥉 <b>1/3 topganlar:</b>"}
bor = False
for ball in (3, 2, 1):
    if guruhlar[ball]:
        bor = True
        qismlar.append(sarlavhalar[ball] + "\n" + royxat(guruhlar[ball]))
if bor:
    qismlar.append("Barakalla! 👏 Ertaga yangi savollar – tayyor turing! 💪")
else:
    qismlar.append("🤔 Bugun hech kim to'g'ri javob bermadi. Ertaga omadingizni sinab ko'ring! 💪")
qismlar.append(f"🧠 Algebrain | {CHANNEL}")

e_lon = "\n\n".join(qismlar)
if len(e_lon) <= 4000:
    post_json(f"{TG}/sendMessage", {"chat_id": CHANNEL, "text": e_lon, "parse_mode": "HTML"})
else:  # Telegram chegarasidan uzun – teglarsiz, qisqartirib yuboramiz
    oddiy = html.unescape(re.sub(r"<[^>]+>", "", e_lon))
    post_json(f"{TG}/sendMessage", {"chat_id": CHANNEL, "text": oddiy[:4000]})
print("Natijalar e'lon qilindi ✅")

bugun["e_lon_qilindi"] = True
with open("bugun.json", "w", encoding="utf-8") as f:
    json.dump(bugun, f, ensure_ascii=False, indent=1)
