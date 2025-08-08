from PIL import Image, ImageDraw
import os

SIZE = 256
BG = (180, 20, 20, 255)
FG = (15, 15, 15, 255)
HILITE = (255, 180, 60, 255)

out_dir = os.path.dirname(os.path.abspath(__file__))
icon_path = os.path.join(out_dir, "icon.png")

img = Image.new("RGBA", (SIZE, SIZE), BG)
d = ImageDraw.Draw(img)

# Outer frame
pad = 18
d.rounded_rectangle((pad, pad, SIZE - pad, SIZE - pad), radius=38, outline=FG, width=14)

# Stylized "D" shape
inner_pad = 56
left = inner_pad
right = SIZE - inner_pad + 30

d.rectangle((left, inner_pad, left + 28, SIZE - inner_pad), fill=FG)
d.ellipse((left + 8, inner_pad + 6, right, SIZE - inner_pad - 6), outline=FG, width=18)

# Accent
d.arc((left + 16, inner_pad + 18, right - 12, SIZE - inner_pad - 18), start=300, end=40, fill=HILITE, width=8)

img.save(icon_path)
print(f"Icon written to: {icon_path}")