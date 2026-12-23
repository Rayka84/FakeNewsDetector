from PIL import Image, ImageDraw
SIZES = [16, 24, 32, 48, 64, 128, 256]

def render(size):
    s = 1024
    img = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 40, s - 40, s - 40), radius=200, fill=(18, 62, 120, 255))
    d.rounded_rectangle((40, 40, s - 40, s - 40), radius=200, outline=(90, 160, 230, 255), width=18)
    d.ellipse((190, 190, 650, 650), outline=(255, 255, 255, 255), width=70)
    d.line((600, 600, 820, 820), fill=(255, 255, 255, 255), width=90)
    d.ellipse((620, 620, 720, 720), fill=(60, 200, 130, 255))
    d.line((300, 420, 380, 500, 530, 330), fill=(60, 200, 130, 255), width=60, joint='curve')
    return img.resize((size, size), Image.LANCZOS)
if __name__ == '__main__':
    import os
    os.makedirs('assets', exist_ok=True)
    big = render(256)
    big.save('assets/app_icon.png')
    big.save('assets/app_icon.ico', sizes=[(s, s) for s in SIZES])
    print('assets/app_icon.ico')
