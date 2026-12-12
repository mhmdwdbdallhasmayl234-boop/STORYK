from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

icon = Path("storyk_native/app/src/main/res/drawable-nodpi/storyk_icon.png")
if not icon.exists():
    raise SystemExit(f"Launcher icon not found: {icon}")

image = cv2.imread(str(icon), cv2.IMREAD_COLOR)
if image is None:
    raise SystemExit("Could not read launcher icon")

# The white four-point AI sparkle occupies this region. Inpaint only the sparkle,
# preserving the gold S, green background and circular outline.
mask = np.zeros(image.shape[:2], dtype=np.uint8)
points = np.array([
    [384, 91], [394, 118], [421, 129], [394, 140],
    [384, 167], [374, 140], [347, 129], [374, 118]
], dtype=np.int32)
cv2.fillPoly(mask, [points], 255)
mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
clean = cv2.inpaint(image, mask, 9, cv2.INPAINT_TELEA)

# Restore the thin circular ring through the former sparkle area.
result = Image.fromarray(cv2.cvtColor(clean, cv2.COLOR_BGR2RGB))
draw = ImageDraw.Draw(result)
draw.arc((108, 74, 404, 370), start=-48, end=-32, fill=(42, 108, 84), width=11)
result.save(icon, format="PNG", optimize=True)

# Fail the build if a bright sparkle-shaped center remains in the former area.
check = np.asarray(result.convert("RGB"))
roi = check[95:164, 350:418]
if int(roi.max()) > 240 and int((roi > 240).all(axis=2).sum()) > 10:
    raise SystemExit("AI sparkle removal verification failed")
print("Launcher icon updated: AI sparkle removed.")
