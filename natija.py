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
togrilar = []
savol_bor = bool(bugun.get("javob")) or "tg-spoiler" in bugun.get("post", "")
if izohlar:
    prompt = f"""Quyida Telegram kanaldagi bugungi post va unga yozilgan izohlar berilgan.

POST:
{bugun['post']}

TO'G'RI JAVOB: {bugun.get('javob') or "(postdagi <tg-spoiler> ichida)"}
YECHIM: {bugun.get('yechim', '')}

IZOHLAR (JSON):
{json.dumps([{"id": i["id"], "matn": i["matn"]} for i in izohlar], ensure_ascii=False)}

Vazifa:
1. Postda javob talab qiladigan masala/savol bormi – aniqla.
2. Har bir izohni tekshir: unda to'g'ri yakuniy javob bormi? Javob boshqa ko'rinishda yozilgan bo'lsa ham
   (masalan 4, "to'rt", "x=4") qiymati to'g'ri bo'lsa – to'g'ri hisobla. Faqat savol yoki gap bo'lsa – hisoblama.
Faqat JSON qaytar, boshqa hech narsa yozma:
{{"savol_bor": true/false, "togri_idlar": [0, 3, ...]}}"""
    j = post_json(
        "https://api.anthropic.com/v1/messages",
        {"model": MODEL, "max_tokens": 1000, "messages": [{"role": "user", "content": prompt}]},
        {"x-api-key": API_KEY, "anthropic-version": "2023-06-01"},
    )
    javob = "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")
    m = re.search(r"\{.*\}", javob, re.S)
    natija = json.loads(m.group(0)) if m else {"savol_bor": True, "togri_idlar": []}
    savol_bor = natija.get("savol_bor", True) or bool(bugun.get("javob"))
    idlar = set(natija.get("togri_idlar", []))
    # Har bir odam bir marta, birinchi to'g'ri javobi vaqti bo'yicha
    korilgan = set()
    for i in sorted(izohlar, key=lambda z: z["vaqt"]):
        kalit = i["username"] or i["ism"]
        if i["id"] in idlar and kalit not in korilgan:
            korilgan.add(kalit)
            togrilar.append(i)

# 4. Kanalga e'lon
if not savol_bor:
    print("Bugungi postda savol yo'q – natija e'lon qilinmaydi.")
else:
    javob_qismi = ""
    if bugun.get("javob"):
        javob_qismi = f"✅ <b>To'g'ri javob:</b> {html.escape(bugun['javob'])}\n\n"
        if bugun.get("yechim"):
            javob_qismi += f"📝 <b>Yechim:</b>\n{html.escape(bugun['yechim'])}\n\n"
    if togrilar:
        qatorlar = []
        medallar = ["🥇", "🥈", "🥉"]
        for n, i in enumerate(togrilar):
            belgi = medallar[n] if n < 3 else f"{n + 1}."
            nom = html.escape(i["ism"])
            if i["username"]:
                nom += f" (@{i['username']})"
            qatorlar.append(f"{belgi} {nom}")
        tabrik = ("🏆 <b>To'g'ri javob berganlar:</b>\n" + "\n".join(qatorlar) +
                  f"\n\nJami: {len(togrilar)} kishi. Barakalla! 👏")
    else:
        tabrik = "🤔 Bugun hech kim to'g'ri javob bermadi. Ertaga omadingizni yana sinab ko'ring!"
    e_lon = ("📢 <b>Bugungi masala natijalari</b>\n\n" + javob_qismi + tabrik +
             "\n\nErtaga yangi masala – tayyor turing! 💪\n\n"
             f"🧠 Algebrain | {CHANNEL}")
    post_json(f"{TG}/sendMessage", {"chat_id": CHANNEL, "text": e_lon, "parse_mode": "HTML"})
    print("Natijalar e'lon qilindi ✅")

bugun["e_lon_qilindi"] = True
with open("bugun.json", "w", encoding="utf-8") as f:
    json.dump(bugun, f, ensure_ascii=False, indent=1)
