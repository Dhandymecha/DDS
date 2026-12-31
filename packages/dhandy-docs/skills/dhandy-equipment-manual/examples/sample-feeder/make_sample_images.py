# 예제용 그림 3장을 만든다. 지어낸 설비의 단순한 스케치이며 실제 설비와 관계없다.
import pathlib
from PIL import Image, ImageDraw
out = pathlib.Path(__file__).resolve().parent
S = 2
def canvas():
    im = Image.new("RGB", (1600, 700), "#F7F7F7"); return im, ImageDraw.Draw(im)
def gantry(d, tray=True):
    d.rectangle([160, 600, 1240, 640], fill="#DFE3E8", outline="#555", width=4)          # 바닥 프레임
    d.rectangle([240, 200, 290, 600], fill="#DFE3E8", outline="#555", width=4)           # 기둥
    d.rectangle([1110, 200, 1160, 600], fill="#DFE3E8", outline="#555", width=4)
    d.rectangle([200, 150, 1200, 205], fill="#DFE3E8", outline="#555", width=4)          # 빔(이송축)
    d.rectangle([600, 120, 760, 235], fill="#C9D0D8", outline="#555", width=4)           # 캐리지
    d.rectangle([665, 235, 695, 420], fill="#C9D0D8", outline="#555", width=4)           # 승강 실린더
    d.polygon([(630, 420), (730, 420), (730, 450), (710, 450), (710, 500), (690, 500), (690, 450), (670, 450), (670, 500), (650, 500), (650, 450), (630, 450)], fill="#DFE3E8", outline="#555")
    if tray:
        d.rectangle([560, 520, 800, 600], fill="#F4C9A3", outline="#555", width=4)       # 트레이
im, d = canvas(); gantry(d)
d.rectangle([20, 560, 300, 600], fill="#C9D0D8", outline="#555", width=4)
for x in (50, 110, 170, 230):
    d.ellipse([x, 566, x + 28, 594], fill="white", outline="#555", width=3)
d.rectangle([60, 520, 120, 560], fill="#F4C9A3", outline="#555", width=3)
d.rectangle([1300, 60, 1540, 140], outline="#999", width=3, fill="white")
for i, x in enumerate((1312, 1384, 1456)):
    d.rectangle([x, 76, x + 60, 124], outline="#999", width=3, fill="#D9630B" if i == 1 else "white")
im.save(out / "전체배치.png")
im, d = canvas(); gantry(d); im.save(out / "이송모듈.png")
im, d = canvas(); d.rectangle([160, 300, 1440, 380], fill="#DFE3E8", outline="#555", width=4); d.rectangle([640, 250, 900, 430], fill="#C9D0D8", outline="#555", width=4); d.ellipse([740, 320, 800, 380], fill="white", outline="#555", width=4)
im.save(out / "점검위치.png")

# 지어낸 HMI 화면 두 장, 컨베이어 스케치, 안전 장치 위치 스케치
def hmi(title, rows):
    im = Image.new("RGB", (1600, 900), "#EDEDED"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1600, 70], fill="#222"); d.text((30, 25), title, fill="white")
    for i, (t, on) in enumerate(rows):
        y = 130 + i * 110
        d.rectangle([80, y, 700, y + 80], fill="#D9630B" if on else "white", outline="#555", width=3); d.text((110, y + 32), t, fill="white" if on else "#111")
    return im
hmi("MANUAL", [("HOME", True), ("GRIPPER OPEN", False), ("GRIPPER CLOSE", False)]).save(out / "수동화면.png")
hmi("ALARM", [("A101", False), ("A201", False)]).save(out / "알람화면.png")
im, d = canvas(); d.rectangle([160, 300, 1440, 380], fill="#DFE3E8", outline="#555", width=4)
for x in (260, 520, 780, 1040, 1300):
    d.ellipse([x - 20, 320, x + 20, 360], fill="white", outline="#555", width=3)
d.rectangle([1250, 230, 1330, 300], fill="#F4C9A3", outline="#555", width=3)
im.save(out / "투입컨베이어.png")
im, d = canvas(); gantry(d); d.ellipse([1180, 90, 1260, 170], fill="#C00", outline="#555", width=4)
d.rectangle([140, 140, 160, 600], fill="#9BD", outline="#555", width=3)
im.save(out / "안전장치위치.png")
