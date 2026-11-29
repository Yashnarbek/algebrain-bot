"""Post uchun 1080x1080 rasm (kartochka) yasaydi."""
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
BOLD = FONT_DIR + "DejaVuSans-Bold.ttf"
ODDIY = FONT_DIR + "DejaVuSans.ttf"

# Hafta kunlari uchun rang mavzulari (yuqori rang, pastki rang, urg'u rangi)
RANGLAR = [
    ((20, 30, 80), (60, 20, 110), (255, 200, 60)),    # Dushanba
    ((10, 60, 70), (20, 110, 100), (255, 230, 120)),  # Seshanba
    ((90, 20, 40), (150, 50, 40), (255, 220, 150)),   # Chorshanba
    ((15, 25, 45), (40, 70, 130), (120, 220, 255)),   # Payshanba
    ((30, 70, 30), (20, 120, 90), (255, 255, 160)),   # Juma
    ((60, 30, 90), (180, 60, 120), (255, 210, 240)),  # Shanba
    ((10, 10, 20), (70, 20, 60), (255, 120, 90)),     # Yakshanba
]

BELGILAR = ["x²", "√", "π", "∑", "∞", "a+b", "÷", "×", "=", "y", "%", "∫", "△", "n!", "≠", "±"]


def _font(yol, olcham):
    try:
        return ImageFont.truetype(yol, olcham)
    except OSError:
        return ImageFont.load_default()


def _qatorlarga_bol(draw, matn, font, kenglik):
    qatorlar = []
    for paragraf in matn.split("\n"):
        soz_qator = ""
        for soz in paragraf.split():
            sinov = (soz_qator + " " + soz).strip()
            if draw.textlength(sinov, font=font) <= kenglik:
                soz_qator = sinov
            else:
                if soz_qator:
                    qatorlar.append(soz_qator)
                soz_qator = soz
        if soz_qator:
            qatorlar.append(soz_qator)
    return qatorlar


def yasash(asosiy_matn, yorliq, kanal, hafta_kuni, fayl="post.png"):
    W = H = 1080
    yuqori, past, urgu = RANGLAR[hafta_kuni % 7]

    # Gradient fon
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(yuqori[i] * (1 - t) + past[i] * t) for i in range(3)))

    # Orqa fondagi xira matematik belgilar
    fon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fon)
    for _ in range(28):
        f = _font(BOLD, random.randint(40, 120))
        fd.text((random.randint(-40, W), random.randint(-40, H)), random.choice(BELGILAR),
                font=f, fill=(255, 255, 255, random.randint(14, 32)))
    fon = fon.filter(ImageFilter.GaussianBlur(1.5))
    img = Image.alpha_composite(img.convert("RGBA"), fon)
    d = ImageDraw.Draw(img)

    # Yuqoridagi yorliq (post turi)
    yf = _font(BOLD, 34)
    yorliq = yorliq.upper()
    yk = d.textlength(yorliq, font=yf)
    d.rounded_rectangle([80, 90, 80 + yk + 60, 150], radius=30, fill=urgu)
    d.text((110, 100), yorliq, font=yf, fill=yuqori)

    # Markaziy matn – sig'guncha shriftni kichraytiradi
    kenglik, max_bal = W - 180, 620
    for olcham in range(96, 30, -4):
        f = _font(BOLD, olcham)
        qatorlar = _qatorlarga_bol(d, asosiy_matn, f, kenglik)
        qator_bal = int(olcham * 1.3)
        if len(qatorlar) * qator_bal <= max_bal:
            break
    umumiy = len(qatorlar) * qator_bal
    y = 200 + (max_bal - umumiy) // 2 + 40
    for q in qatorlar:
        qk = d.textlength(q, font=f)
        x = (W - qk) / 2
        d.text((x + 3, y + 3), q, font=f, fill=(0, 0, 0, 120))  # soya
        d.text((x, y), q, font=f, fill=(255, 255, 255))
        y += qator_bal

    # Pastki chiziq va brend
    d.line([(80, 930), (W - 80, 930)], fill=urgu, width=4)
    d.text((80, 955), "ALGEBRAIN", font=_font(BOLD, 52), fill=urgu)
    kf = _font(ODDIY, 34)
    d.text((W - 80 - d.textlength(kanal, font=kf), 970), kanal, font=kf, fill=(230, 230, 230))

    img.convert("RGB").save(fayl, quality=95)
    return fayl


if __name__ == "__main__":
    yasash("Agar x + 1/x = 3 bo'lsa,\nx⁵ + 1/x⁵ = ?", "Haftalik challenge", "@algebrain", 6, "namuna.png")
