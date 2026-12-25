# -*- coding: utf-8 -*-
"""
一树星光 · Starlight Christmas Tree
---------------------------------------------------------
纯黑舞台上一棵完全由星光粒子聚成的圣诞树：
    · 白/暖金光点沿锥面盘绕成一条连续光带，光带持续流动
    · 停留片刻后整棵树炸散成星尘，再被吸回去重新聚成树形
    · 玻璃质感的球饰 / 树顶四芒星 / 地面金色星海 / 手写体铭文 / 落雪
    · 点击球饰会被戳开，蹦出热可可、姜饼人、蛋糕、礼物等惊喜
依赖：Pillow    pip install pillow
运行：python christmas_tree.py        点球饰开惊喜，点空白处撒星光，Esc 退出
"""

import math
import random
import time
import tkinter as tk

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageTk
except ModuleNotFoundError:
    raise SystemExit(
        "缺少 Pillow 依赖，请先安装：\n"
        "    python -m pip install pillow\n"
        "（网络受限时：python -m pip install pillow "
        "-i https://pypi.tuna.tsinghua.edu.cn/simple）"
    )

W, H = 1100, 700
CX = W // 2
TREE_TOP, TREE_BASE, TREE_HALF = 186, 556, 190

# 纯黑舞台 + 珠光白 + 鎏金
OBSIDIAN = (1, 0, 2)
PEARL = (248, 239, 244)
GOLD = (246, 212, 139)
WARM = (255, 226, 170)
COLD = (206, 226, 255)
SNOW_MIX = ((255, 255, 255), (255, 236, 200), (214, 230, 255))

# 球饰配色：暗色玻璃球体 + 边缘泛光
ORNAMENT_TONES = (
    ((74, 46, 104), (188, 152, 228)),   # 星云紫
    ((104, 32, 58), (234, 142, 172)),   # 酒红
    ((26, 84, 76), (134, 216, 192)),    # 松绿
    ((116, 82, 36), (250, 210, 144)),   # 金棕
    ((34, 58, 110), (142, 178, 246)),   # 深蓝
)

FONT_SCRIPT = "C:/Windows/Fonts/ITCEDSCR.TTF"
FONT_SCRIPT_ALT = "C:/Windows/Fonts/PALSCRI.TTF"
FONT_SERIF = "C:/Windows/Fonts/simsun.ttc"
FONT_UI = "C:/Windows/Fonts/msyh.ttc"

# 动画时间轴（秒）
T_FORM, T_HOLD, T_BURST, T_SCATTER, T_RETURN = 3.0, 6.5, 1.3, 2.4, 2.6


# ----------------------------------------------------------------------
# 基础工具
# ----------------------------------------------------------------------

def mix(c1, c2, t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def radial(size, color, power=2.4):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    c = (size - 1) / 2.0
    inv = 1.0 / c
    for y in range(size):
        dy = (y - c) * inv
        for x in range(size):
            dx = (x - c) * inv
            d2 = dx * dx + dy * dy
            if d2 >= 1.0:
                continue
            px[x, y] = (color[0], color[1], color[2], int(255 * (1.0 - math.sqrt(d2)) ** power))
    return img


def with_alpha(img, k):
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * k)))
    return out


def load_font(paths, size):
    if isinstance(paths, str):
        paths = (paths,)
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


# ----------------------------------------------------------------------
# 静态图层
# ----------------------------------------------------------------------

def build_sky():
    """纯黑夜空：细碎星点 + 少量失焦光斑。"""
    img = Image.new("RGB", (W, H), OBSIDIAN)
    d = ImageDraw.Draw(img, "RGBA")
    # 顶部一层极淡的冷调空气感
    d.ellipse((-260, -560, W + 260, 260), fill=(9, 10, 22, 90))
    d.ellipse((CX - 620, H - 320, CX + 620, H + 340), fill=(16, 12, 18, 80))
    img = img.filter(ImageFilter.GaussianBlur(70))

    rnd = random.Random(7)
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(1150):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        s = rnd.uniform(0.32, 1.05)
        a = rnd.randint(35, 210)
        col = (255, 250, 238) if rnd.random() < 0.72 else (216, 230, 255)
        d.ellipse((x - s, y - s, x + s, y + s), fill=col + (a,))

    bokeh = Image.new("RGB", (W, H), (0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    for _ in range(14):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.uniform(3, 9)
        bd.ellipse((x - r, y - r, x + r, y + r), fill=(64, 58, 50))
    return ImageChops.add(img, bokeh.filter(ImageFilter.GaussianBlur(4)))


def build_ground():
    """地面：树底一大圈暖金星海光晕 + 远处地平线的微光。"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pool = radial(260, (255, 214, 150), 2.0)
    pool = with_alpha(pool, 0.55).resize((int(W * 1.0), 250), Image.BICUBIC)
    layer.alpha_composite(pool, (int(CX - W * 0.5), TREE_BASE - 108))
    halo = radial(200, (255, 196, 130), 2.6)
    halo = with_alpha(halo, 0.5).resize((int(W * 0.5), 150), Image.BICUBIC)
    layer.alpha_composite(halo, (int(CX - W * 0.25), TREE_BASE - 68))
    return layer


def build_haze():
    """预先烘好的锥形光晕：树体本身的体积光，省掉每帧泛光缩放。"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([(CX, TREE_TOP - 40),
               (CX + TREE_HALF * 1.12, TREE_BASE + 16),
               (CX - TREE_HALF * 1.12, TREE_BASE + 16)],
              fill=(255, 208, 148, 40))
    d.ellipse((CX - TREE_HALF * 1.25, TREE_BASE - 170,
               CX + TREE_HALF * 1.25, TREE_BASE + 70), fill=(255, 198, 132, 46))
    layer = layer.filter(ImageFilter.GaussianBlur(58))

    core = radial(240, (255, 238, 204), 2.1)
    core = with_alpha(core, 0.28).resize((int(TREE_HALF * 2.3), int(TREE_HALF * 2.6)),
                                         Image.BICUBIC)
    layer.alpha_composite(core, (int(CX - TREE_HALF * 1.15),
                                 int(TREE_TOP + (TREE_BASE - TREE_TOP) * 0.45
                                     - TREE_HALF * 1.3)))
    return layer


def build_text():
    """手写体铭文（参考站点 Cormorant / Pinyon 的气质）。"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f_script = load_font((FONT_SCRIPT, FONT_SCRIPT_ALT), 48)
    f_cn = load_font(FONT_SERIF, 14)
    f_hint = load_font(FONT_UI, 11)

    title = "Merry Christmas Miss Wang"
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.text((CX, 58), title, font=f_script, fill=(255, 226, 186, 180), anchor="mm")
    layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(6)))
    layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(2)))
    ImageDraw.Draw(layer).text((CX, 58), title, font=f_script,
                               fill=(255, 252, 248, 255), anchor="mm")

    d = ImageDraw.Draw(layer)
    sub = "一 树 星 光 · 圣 诞 快 乐"
    d.text((CX, 108), sub, font=f_cn, fill=(226, 204, 176, 185), anchor="mm")

    d.text((CX, H - 24), "点击球饰有惊喜 · 点空白处撒星光", font=f_hint,
           fill=(196, 176, 156, 130), anchor="mm")
    return layer


def build_vignette():
    small = Image.new("L", (70, 45), 0)
    px = small.load()
    for y in range(45):
        for x in range(70):
            dx = (x - 34.5) / 34.5
            dy = (y - 22.0) / 22.0
            dd = min(1.0, math.hypot(dx, dy) / 1.45)
            px[x, y] = int(160 * max(0.0, dd - 0.52) ** 1.7)
    v = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    v.putalpha(small.resize((W, H), Image.BICUBIC))
    return v


# ----------------------------------------------------------------------
# 精灵：四芒星 / 玻璃球 / 礼物盒
# ----------------------------------------------------------------------

def make_flare(size=220):
    """树顶四芒星：白色核心 + 长短不一的十字光芒。"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = size / 2.0
    img.alpha_composite(with_alpha(radial(size, (255, 246, 224), 3.4), 1.0))
    img.alpha_composite(with_alpha(radial(int(size * 0.46), (255, 255, 255), 2.2), 0.95))

    rays = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(rays)
    for k in range(8):
        ang = k * math.pi / 4.0
        long_ray = k % 2 == 0
        length = c * (0.80 if long_ray else 0.34)
        d.line((c, c, c + math.cos(ang) * length, c + math.sin(ang) * length),
               fill=(255, 244, 214, 170 if long_ray else 90),
               width=3 if long_ray else 2)
    img.alpha_composite(with_alpha(rays.filter(ImageFilter.GaussianBlur(9)), 0.9))
    img.alpha_composite(rays.filter(ImageFilter.GaussianBlur(2)))
    return img


def make_ball(base, rim, size=150):
    """一颗有玻璃光泽的球饰：暗色球体 + 左上高光 + 底缘泛光。"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = size / 2.0

    # 背后的一层柔光
    glow = radial(size, rim, 3.0)
    img.alpha_composite(with_alpha(glow, 0.42))

    core = size * 0.74
    r0 = core / 2.0
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((c - r0, c - r0, c + r0, c + r0), fill=255)

    body = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    steps = int(r0)
    for i in range(steps, 0, -1):
        t = i / steps                     # 1=边缘 0=中心
        off = (1.0 - t) * r0 * 0.30       # 越靠中心越偏左上
        col = mix(mix(rim, (255, 255, 255), 0.55), mix(base, (0, 0, 0), 0.40),
                  t ** 0.50)
        bd.ellipse((c - i - off * 0.5, c - i - off, c + i - off * 0.5, c + i - off),
                   fill=col + (255,))
    img.alpha_composite(Image.composite(body, Image.new("RGBA", (size, size), (0, 0, 0, 0)), mask))

    # 底缘反射光
    rim_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(rim_layer).arc((c - r0 * 0.94, c - r0 * 0.94, c + r0 * 0.94, c + r0 * 0.94),
                                  25, 155, fill=rim + (215,), width=max(2, int(r0 * 0.13)))
    rim_layer = rim_layer.filter(ImageFilter.GaussianBlur(r0 * 0.05))
    img.alpha_composite(Image.composite(rim_layer, Image.new("RGBA", (size, size), (0, 0, 0, 0)), mask))

    # 高光点
    spec = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sd = ImageDraw.Draw(spec)
    sd.ellipse((c - r0 * 0.52, c - r0 * 0.62, c - r0 * 0.06, c - r0 * 0.16),
               fill=(255, 255, 255, 205))
    sd.ellipse((c - r0 * 0.40, c - r0 * 0.52, c - r0 * 0.16, c - r0 * 0.26),
               fill=(255, 255, 255, 255))
    img.alpha_composite(spec.filter(ImageFilter.GaussianBlur(r0 * 0.045)))
    return img


def make_gift(size=64, body=(148, 26, 78), ribbon=(252, 196, 220)):
    """树底小礼物盒：盒身 + 顶面 + 十字缎带 + 蝴蝶结 + 落地阴影。"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = size * 0.16
    top = size * 0.32
    box = (pad, top, size - pad, size - pad * 0.9)
    rw = max(2, int(size * 0.09))

    # 影子
    d.ellipse((pad * 0.4, box[3] - size * 0.05, size - pad * 0.4, box[3] + size * 0.10),
              fill=(0, 0, 0, 120))

    d.rounded_rectangle(box, radius=size * 0.05, fill=body + (255,))
    d.polygon([(box[0], box[1]), (size - pad, box[1]),
               (size - pad * 1.5, box[1] - size * 0.06), (pad * 1.6, box[1] - size * 0.06)],
              fill=mix(body, (255, 255, 255), 0.26) + (255,))
    # 缎带
    d.rectangle((size / 2 - rw / 2, box[1] - size * 0.06,
                 size / 2 + rw / 2, box[3]), fill=ribbon + (255,))
    d.rectangle((box[0], box[1] + size * 0.26, box[2], box[1] + size * 0.26 + rw),
                fill=ribbon + (255,))
    # 蝴蝶结
    d.ellipse((size / 2 - size * 0.18, box[1] - size * 0.05,
               size / 2 - size * 0.01, box[1] + size * 0.11), fill=ribbon + (255,))
    d.ellipse((size / 2 + size * 0.01, box[1] - size * 0.05,
               size / 2 + size * 0.18, box[1] + size * 0.11), fill=ribbon + (255,))
    d.ellipse((size / 2 - size * 0.045, box[1] - size * 0.01,
               size / 2 + size * 0.045, box[1] + size * 0.09), fill=(255, 226, 240) + (255,))

    halo = radial(size, ribbon, 3.0)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(with_alpha(halo, 0.30))
    out.alpha_composite(img)
    return out


# ----------------------------------------------------------------------
# 惊喜精灵：点开球饰后蹦出来的小东西
# ----------------------------------------------------------------------

def _canvas(size=128):
    return Image.new("RGBA", (size, size), (0, 0, 0, 0))


def _glow(img, color, k=0.30):
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(with_alpha(radial(img.size[0], color, 2.8), k))
    out.alpha_composite(img)
    return out


def make_cane(size=128):
    """拐杖糖。"""
    img = _canvas(size)
    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    w = int(size * 0.19)
    md.arc((size * 0.30, size * 0.14, size * 0.86, size * 0.70), 175, 355, fill=255, width=w)
    md.line((size * 0.83, size * 0.40, size * 0.83, size * 0.88), fill=255, width=w)
    img.paste(Image.new("RGBA", (size, size), (255, 252, 246, 255)), (0, 0), mask)

    stripes = _canvas(size)
    sd = ImageDraw.Draw(stripes)
    for i in range(-1, 9):
        x = size * 0.08 + i * size * 0.17
        sd.line([(x, size * 0.98), (x + size * 0.34, size * 0.02)],
                fill=(226, 62, 78, 255), width=int(size * 0.085))
    stripes.putalpha(ImageChops.multiply(stripes.getchannel("A"), mask))
    img.alpha_composite(stripes)
    return _glow(img, (255, 190, 180), 0.22)


def make_gingerbread(size=128):
    """姜饼人。"""
    img = _canvas(size)
    d = ImageDraw.Draw(img)
    body = (154, 96, 56)
    edge = (112, 66, 36)
    d.ellipse((size * 0.33, size * 0.09, size * 0.67, size * 0.43), fill=body, outline=edge, width=2)
    d.rounded_rectangle((size * 0.36, size * 0.36, size * 0.64, size * 0.70),
                        radius=size * 0.10, fill=body, outline=edge, width=2)
    d.rounded_rectangle((size * 0.14, size * 0.38, size * 0.42, size * 0.50),
                        radius=size * 0.06, fill=body, outline=edge, width=2)
    d.rounded_rectangle((size * 0.58, size * 0.38, size * 0.86, size * 0.50),
                        radius=size * 0.06, fill=body, outline=edge, width=2)
    d.rounded_rectangle((size * 0.36, size * 0.62, size * 0.48, size * 0.92),
                        radius=size * 0.05, fill=body, outline=edge, width=2)
    d.rounded_rectangle((size * 0.52, size * 0.62, size * 0.64, size * 0.92),
                        radius=size * 0.05, fill=body, outline=edge, width=2)

    icing = (255, 250, 240)
    d.ellipse((size * 0.40, size * 0.20, size * 0.45, size * 0.25), fill=icing)
    d.ellipse((size * 0.55, size * 0.20, size * 0.60, size * 0.25), fill=icing)
    d.arc((size * 0.43, size * 0.24, size * 0.57, size * 0.34), 20, 160, fill=icing, width=3)
    for bx, by in ((0.47, 0.46), (0.53, 0.54), (0.47, 0.62)):
        d.ellipse((size * bx - 4, size * by - 4, size * bx + 4, size * by + 4), fill=icing)
    return _glow(img, (255, 200, 150), 0.22)


def make_cupcake(size=128):
    """纸杯蛋糕。"""
    img = _canvas(size)
    d = ImageDraw.Draw(img)
    d.polygon([(size * 0.30, size * 0.56), (size * 0.70, size * 0.56),
               (size * 0.63, size * 0.90), (size * 0.37, size * 0.90)],
              fill=(238, 138, 170))
    for i in range(4):
        x = size * (0.36 + i * 0.09)
        d.line((x, size * 0.58, x + size * 0.02, size * 0.88), fill=(255, 196, 216), width=3)

    cream = (255, 248, 238)
    d.ellipse((size * 0.26, size * 0.40, size * 0.50, size * 0.62), fill=cream)
    d.ellipse((size * 0.50, size * 0.40, size * 0.74, size * 0.62), fill=cream)
    d.ellipse((size * 0.34, size * 0.28, size * 0.58, size * 0.50), fill=cream)
    d.ellipse((size * 0.46, size * 0.18, size * 0.66, size * 0.38), fill=cream)
    d.ellipse((size * 0.50, size * 0.16, size * 0.62, size * 0.28), fill=(238, 84, 108))
    d.line((size * 0.56, size * 0.17, size * 0.60, size * 0.10), fill=(120, 168, 96), width=2)
    return _glow(img, (255, 200, 214), 0.24)


def make_cocoa(size=128):
    """热可可。"""
    img = _canvas(size)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((size * 0.26, size * 0.38, size * 0.68, size * 0.88),
                        radius=size * 0.08, fill=(214, 84, 96))
    d.arc((size * 0.62, size * 0.46, size * 0.84, size * 0.74), 300, 60,
          fill=(214, 84, 96), width=int(size * 0.06))
    d.ellipse((size * 0.26, size * 0.30, size * 0.68, size * 0.48), fill=(255, 244, 228))
    d.rounded_rectangle((size * 0.30, size * 0.34, size * 0.42, size * 0.42),
                        radius=3, fill=(255, 255, 255))
    d.rounded_rectangle((size * 0.48, size * 0.35, size * 0.60, size * 0.42),
                        radius=3, fill=(255, 255, 255))
    for ox in (0.34, 0.46, 0.58):
        pts = [(size * ox, size * 0.26)]
        for i in range(1, 5):
            pts.append((size * ox + math.sin(i * 1.4) * size * 0.03, size * (0.26 - i * 0.045)))
        d.line(pts, fill=(255, 248, 240, 130), width=2, joint="curve")
    return _glow(img, (255, 196, 170), 0.24)


def make_lollipop(size=128):
    """棒棒糖。"""
    img = _canvas(size)
    d = ImageDraw.Draw(img)
    d.line((size * 0.50, size * 0.56, size * 0.50, size * 0.94),
           fill=(252, 246, 238), width=int(size * 0.055))
    d.ellipse((size * 0.22, size * 0.06, size * 0.78, size * 0.62), fill=(252, 246, 238))
    for i, r in enumerate((0.24, 0.18, 0.12, 0.06)):
        col = (236, 92, 128) if i % 2 == 0 else (255, 226, 236)
        pad = size * (0.50 - r)
        d.ellipse((pad, size * 0.34 - size * r * 0.8, size - pad, size * 0.34 + size * r * 1.2),
                  outline=col, width=int(size * 0.05))
    return _glow(img, (255, 180, 200), 0.24)


def make_pudding(size=128):
    """布丁/小蛋糕：奶油顶 + 巧克力淋面。"""
    img = _canvas(size)
    d = ImageDraw.Draw(img)
    d.polygon([(size * 0.30, size * 0.40), (size * 0.70, size * 0.40),
               (size * 0.62, size * 0.88), (size * 0.38, size * 0.88)],
              fill=(248, 214, 158))
    d.ellipse((size * 0.28, size * 0.24, size * 0.72, size * 0.50), fill=(255, 250, 242))
    d.ellipse((size * 0.36, size * 0.14, size * 0.64, size * 0.34), fill=(255, 255, 255))
    d.arc((size * 0.42, size * 0.06, size * 0.58, size * 0.18), 200, 340,
          fill=(120, 168, 96), width=3)
    d.ellipse((size * 0.44, size * 0.08, size * 0.56, size * 0.18), fill=(226, 62, 78))
    return _glow(img, (255, 214, 170), 0.24)


# ----------------------------------------------------------------------
# 树
# ----------------------------------------------------------------------

class Tree:
    """只负责状态与渲染，不依赖 tkinter，方便离线出图。"""

    def __init__(self):
        self.sky = build_sky()
        front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        front.alpha_composite(build_ground())
        front.alpha_composite(build_haze())
        front.alpha_composite(build_text())
        front.alpha_composite(build_vignette())
        self.front = front

        self.flare = make_flare()
        self.head_glow = with_alpha(radial(96, (255, 248, 228), 2.0), 0.95)

        # ---------------- 一条连续光带：沿锥面盘绕 ----------------
        self.N = 780
        self.WRAPS = 16.0
        self.path = []
        for k in range(self.N):
            s = k / (self.N - 1)
            self.path.append((s, s * self.WRAPS * math.tau, 1.0 - 0.04 * random.random()))
        self.delay = [p[0] * 2.1 for p in self.path]
        self.size = [random.uniform(0.55, 1.0) for _ in range(self.N)]
        self.jit = [random.uniform(-2.6, 2.6) for _ in range(self.N)]
        self.ox = [0.0] * self.N
        self.oy = [0.0] * self.N
        self.vx = [0.0] * self.N
        self.vy = [0.0] * self.N

        # ---------------- 锥面上的星尘（让树更像"颗粒堆成"） ----------------
        self.dust = []
        for _ in range(1500):
            s = random.random() ** 0.80
            self.dust.append((
                s,
                random.uniform(0, math.tau),
                0.88 + 0.12 * random.random(),
                random.uniform(0.45, 1.25),
                random.uniform(0, math.tau),
                random.uniform(0.5, 2.2),
                random.uniform(-4.0, 7.0),      # 纵向抖动，破掉整齐的底边
            ))

        # ---------------- 地面星海 ----------------
        self.field = []
        for _ in range(460):
            ang = random.uniform(0, math.tau)
            rad = random.random() ** 1.6
            self.field.append((
                CX + math.cos(ang) * rad * 430,
                TREE_BASE - 6 + math.sin(ang) * rad * 62,
                random.uniform(0.4, 1.5),
                random.uniform(0, math.tau),
                random.uniform(0.6, 2.0),
                random.choice((WARM, GOLD, (255, 250, 232))),
            ))

        # ---------------- 球饰 ----------------
        self.balls = []
        spots = ((-2.35, 0.88), (-1.10, 0.76), (0.45, 0.84), (1.85, 0.78),
                 (2.95, 0.86), (-2.80, 0.58), (-0.50, 0.60), (1.10, 0.64),
                 (2.30, 0.54), (-1.90, 0.42), (0.80, 0.40))
        for i, (ang, s) in enumerate(spots):
            base, rim = ORNAMENT_TONES[i % len(ORNAMENT_TONES)]
            self.balls.append({
                "ang": ang,
                "s": s,
                "sprite": make_ball(base, rim),
                "pop": 0.0,
            })

        # ---------------- 点击球饰的惊喜 ----------------
        self.surprises = []
        self.ball_hits = []
        self.f_label = load_font((FONT_SERIF, FONT_UI), 14)
        self.surprise_pool = (
            ("杨枝甘露", make_cocoa()),
            ("水果捞", make_gingerbread()),
            ("蛋糕", make_cupcake()),
            ("卤煮", make_cane()),
            ("QQ糖", make_lollipop()),
            ("甜筒", make_pudding()),
            ("礼物", make_gift(128, (150, 26, 78))),
        )

        # ---------------- 礼物盒 ----------------
        self.gifts = []
        for i in range(5):
            x = CX + random.uniform(-180, 180)
            y = TREE_BASE + random.uniform(-2, 20)
            size = random.randint(26, 36)
            col = random.choice(((148, 26, 78), (170, 34, 92), (128, 22, 68)))
            self.gifts.append((x, y, size, make_gift(size, col)))
        self.gifts.sort(key=lambda g: g[1])

        # ---------------- 雪花 ----------------
        self.snow = []
        for i in range(110):
            layer = i % 3
            self.snow.append({
                "x": random.uniform(0, W),
                "y": random.uniform(0, H),
                "r": [0.7, 1.1, 1.7][layer] * random.uniform(0.8, 1.2),
                "vy": [10, 19, 32][layer] * random.uniform(0.8, 1.2),
                "vx": random.uniform(-7, 7),
                "ph": random.uniform(0, math.tau),
                "a": [70, 105, 145][layer],
            })

        # ---------------- 呼吸亮星 ----------------
        self.twinkles = [{
            "x": random.uniform(0, W),
            "y": random.uniform(0, H * 0.66),
            "ph": random.uniform(0, math.tau),
            "sp": random.uniform(0.7, 2.2),
            "size": random.choice((12, 16, 20)),
        } for _ in range(42)]
        self.twinkle_sprites = {
            size: [with_alpha(radial(size, (255, 244, 222), 2.4), k)
                   for k in (0.14, 0.36, 0.62, 1.0)]
            for size in (12, 16, 20)
        }

        self.fireworks = []

        # ---------------- 动画状态 ----------------
        self.phase = "form"
        self.phase_t = 0.0
        self.rot = 0.0
        self.place_particles()

    # ---------------- 光带状态 ----------------

    def project(self, s, ang0, rr, rot):
        tt = 0.035 + 0.955 * s
        ang = ang0 + rot
        r = TREE_HALF * tt * rr
        return (CX + r * math.cos(ang), TREE_TOP + tt * (TREE_BASE - TREE_TOP), math.sin(ang))

    def place_particles(self):
        for i in range(self.N):
            self.ox[i] = random.uniform(-440, 440)
            self.oy[i] = random.uniform(-340, 320)
            self.vx[i] = 0.0
            self.vy[i] = 0.0

    def burst(self):
        for i in range(self.N):
            s, ang0, rr = self.path[i]
            hx, hy, _ = self.project(s, ang0, rr, self.rot)
            hx += self.ox[i]
            hy += self.oy[i]
            dx = hx - CX
            dy = hy - (TREE_TOP + (TREE_BASE - TREE_TOP) * 0.45)
            dist = math.hypot(dx, dy) + 1e-3
            spd = random.uniform(70, 300)
            self.vx[i] = dx / dist * spd + random.uniform(-50, 50)
            self.vy[i] = dy / dist * spd - random.uniform(30, 130)

    # ---------------- 每帧更新 ----------------

    def update(self, dt, t):
        self.rot += dt * 0.26
        lengths = {"form": T_FORM, "hold": T_HOLD, "burst": T_BURST,
                   "scatter": T_SCATTER, "return": T_RETURN}
        self.phase_t += dt
        if self.phase_t >= lengths[self.phase]:
            self.phase_t -= lengths[self.phase]
            if self.phase == "form":
                self.phase = "hold"
            elif self.phase == "hold":
                self.phase = "burst"
                self.burst()
            elif self.phase == "burst":
                self.phase = "scatter"
            elif self.phase == "scatter":
                self.phase = "return"
            else:
                self.phase = "hold"

        free = self.phase in ("burst", "scatter")
        for b in self.balls:
            if b["pop"] > 0.0:
                b["pop"] = max(0.0, b["pop"] - dt * 1.55)

        for s in self.surprises:
            s["t"] += dt
            s["x"] += s["vx"] * dt
            s["y"] += s["vy"] * dt
            s["vy"] += 30 * dt
            s["vx"] *= 0.99
            s["life"] -= dt / 2.6
        self.surprises = [s for s in self.surprises if s["life"] > 0.0]
        for i in range(self.N):
            if free:
                self.ox[i] += self.vx[i] * dt
                self.oy[i] += self.vy[i] * dt
                self.vy[i] += 62 * dt
                self.vx[i] *= 0.994
            else:
                k = 16.0 if self.phase != "return" else 9.5
                self.vx[i] = (self.vx[i] - self.ox[i] * k * dt) * 0.86
                self.vy[i] = (self.vy[i] - self.oy[i] * k * dt) * 0.86
                self.ox[i] += self.vx[i] * dt
                self.oy[i] += self.vy[i] * dt

    def active(self, i):
        return self.phase != "form" or self.phase_t > self.delay[i]

    # ---------------- 绘制 ----------------

    def draw_tree(self, frame, t):
        light = Image.new("RGB", (W, H), (0, 0, 0))
        d = ImageDraw.Draw(light)

        coords = [None] * self.N
        for i in range(self.N):
            if not self.active(i):
                continue
            s, ang0, rr = self.path[i]
            x, y, z = self.project(s, ang0, rr, self.rot)
            coords[i] = (x + self.ox[i], y + self.oy[i] + self.jit[i], z, s)

        head = self.phase_t / 2.1 if self.phase == "form" else (t * 0.40) % 1.0
        head = min(1.0, head)

        # 锥面星尘：本体亮点 + 一圈更暗的柔光（自带泛光感）
        for s, ang, rr, sz, ph, sp, jdy in self.dust:
            x, y, z = self.project(s, ang, rr, self.rot)
            y += jdy
            depth = 0.28 + 0.72 * (z + 1) * 0.5
            tw = 0.60 + 0.40 * (0.5 + 0.5 * math.sin(t * sp + ph))
            v = depth * tw
            if v < 0.10:
                continue
            rad = sz * (0.85 + 0.45 * depth)
            col = mix((255, 252, 240), WARM, 0.55 * depth)
            c = (int(col[0] * v), int(col[1] * v), int(col[2] * v))
            halo = (c[0] // 6, c[1] // 6, c[2] // 6)
            d.ellipse((x - rad * 2.6, y - rad * 2.6, x + rad * 2.6, y + rad * 2.6), fill=halo)
            d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=c)

        # 螺旋光带：用密集亮点（不画连线，避免出现"线框环"）
        for i in range(self.N):
            p = coords[i]
            if p is None:
                continue
            x, y, z, s = p
            depth = 0.42 + 0.58 * (z + 1) * 0.5
            dist = abs(((s - head + 0.5) % 1.0) - 0.5)
            v = depth * (0.55 + 0.45 * max(0.0, 1.0 - dist / 0.18))
            col = mix((255, 255, 255), WARM, 0.25 + 0.45 * s)
            rad = self.size[i] * (0.70 + 1.10 * v)
            c = (int(col[0] * v), int(col[1] * v), int(col[2] * v))
            d.ellipse((x - rad * 2.2, y - rad * 2.2, x + rad * 2.2, y + rad * 2.2),
                      fill=(c[0] // 5, c[1] // 5, c[2] // 5))
            d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=c)

        # 光带头部
        hx, hy, _ = self.project(0.02 + 0.96 * head, 0.0, 1.0, self.rot)
        hg = self.head_glow
        hs = hg.width // 2
        light.paste(hg, (int(hx) - hs, int(hy) - hs), hg)

        # 地面星海
        for x, y, size, ph, sp, col in self.field:
            b = 0.30 + 0.70 * (0.5 + 0.5 * math.sin(t * sp + ph))
            rad = size * (0.7 + 0.9 * b)
            d.ellipse((x - rad, y - rad, x + rad, y + rad),
                      fill=(int(col[0] * b), int(col[1] * b), int(col[2] * b)))

        self.draw_fireworks(d)

        frame = ImageChops.add(frame, light)

        # 地面倒影
        body = light.crop((int(CX - 190), int(TREE_BASE - 120), int(CX + 190), int(TREE_BASE)))
        refl = (body.transpose(Image.FLIP_TOP_BOTTOM)
                .resize((int(380 * 1.05), 56), Image.BILINEAR)
                .filter(ImageFilter.GaussianBlur(6))
                .point(lambda v: int(v * 0.40)))
        rbox = (int(CX - 190 * 1.05), TREE_BASE - 4, int(CX + 190 * 1.05), TREE_BASE + 52)
        frame.paste(ImageChops.add(frame.crop(rbox), refl), rbox[:2])
        return frame

    def draw_fireworks(self, d):
        for p in self.fireworks:
            x, y, _, _, life, col, size = p
            b = min(1.0, max(0.0, life))
            d.ellipse((x - size, y - size, x + size, y + size),
                      fill=(int(col[0] * b), int(col[1] * b), int(col[2] * b)))

    def draw_balls(self, frame):
        """球饰按深度排序后贴到树上（近的更大更亮）；同时记录点击热区。"""
        items = []
        for b in self.balls:
            x, y, z = self.project(b["s"], b["ang"], 0.94, self.rot)
            items.append((z, x, y, b))
        items.sort(key=lambda it: it[0])
        self.ball_hits = []
        for z, x, y, b in items:
            depth = 0.55 + 0.45 * (z + 1) * 0.5
            pop = b["pop"]
            size = int(64 * depth * (1.0 + 0.55 * pop))
            sprite = b["sprite"]
            sp = sprite.resize((size, size), Image.LANCZOS)
            alpha = 0.55 + 0.45 * depth
            if pop > 0.0:
                alpha *= max(0.0, 1.0 - pop * 0.95)
            if alpha < 0.995:
                sp = with_alpha(sp, alpha)
            frame.paste(sp, (int(x) - size // 2, int(y) - size // 2), sp)
            self.ball_hits.append((x, y, size, b))

    def draw_gifts(self, frame):
        for x, y, size, sprite in self.gifts:
            frame.paste(sprite, (int(x) - size // 2, int(y) - size // 2), sprite)

    def draw_surprises(self, frame):
        """被点开的球里蹦出来的美食 / 礼物。"""
        if not self.surprises:
            return
        d = ImageDraw.Draw(frame, "RGBA")
        for s in self.surprises:
            grow = min(1.0, s["t"] / 0.22)
            a = max(0.0, min(1.0, s["life"] * 1.8))
            size = max(8, int(s["size"] * (0.55 + 0.45 * grow)))
            spr = with_alpha(s["img"].resize((size, size), Image.LANCZOS), a)
            x, y = int(s["x"]), int(s["y"])
            frame.paste(spr, (x - size // 2, y - size // 2), spr)
            d.text((x, y + size * 0.66), s["label"], font=self.f_label,
                   fill=(255, 240, 214, int(230 * a)), anchor="mm",
                   stroke_width=2, stroke_fill=(0, 0, 0, int(140 * a)))

    def open_ball(self, hit):
        """点开一颗球：球炸一下，蹦出一份惊喜 + 火花。"""
        x, y, size, ball = hit
        if ball["pop"] > 0.35:
            return
        ball["pop"] = 1.0
        name, sprite = random.choice(self.surprise_pool)
        self.surprises.append({
            "img": sprite,
            "label": name,
            "x": float(x),
            "y": float(y),
            "vx": random.uniform(-26, 26),
            "vy": random.uniform(-82, -54),
            "life": 1.0,
            "t": 0.0,
            "size": 84,
        })
        for _ in range(30):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(40, 210)
            self.fireworks.append([
                float(x), float(y),
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(0.6, 1.3),
                random.choice((WARM, (255, 250, 236), GOLD)),
                random.uniform(0.9, 2.2),
            ])

    def draw_flare(self, frame, t):
        pulse = 0.55 + 0.45 * math.sin(t * 2.2)
        img = self.flare if pulse > 0.35 else with_alpha(self.flare, 0.78)
        s = img.width // 2
        frame.paste(img, (CX - s, TREE_TOP - s), img)

    def draw_twinkles(self, frame, t):
        for s in self.twinkles:
            v = 0.5 + 0.5 * math.sin(t * s["sp"] + s["ph"])
            if v < 0.3:
                continue
            idx = 0 if v < 0.5 else 1 if v < 0.7 else 2 if v < 0.88 else 3
            sprite = self.twinkle_sprites[s["size"]][idx]
            half = s["size"] // 2
            frame.paste(sprite, (int(s["x"]) - half, int(s["y"]) - half), sprite)

    def draw_snow(self, frame, dt, t):
        d = ImageDraw.Draw(frame, "RGBA")
        for f in self.snow:
            f["y"] += f["vy"] * dt
            f["x"] += (f["vx"] + math.sin(t * 1.2 + f["ph"]) * 11) * dt
            if f["y"] - f["r"] > H:
                f["y"] = -f["r"] - random.uniform(0, 40)
                f["x"] = random.uniform(0, W)
            if f["x"] < -8:
                f["x"] = W + 8
            elif f["x"] > W + 8:
                f["x"] = -8
            r = f["r"]
            d.ellipse((f["x"] - r, f["y"] - r, f["x"] + r, f["y"] + r),
                      fill=(255, 250, 240, f["a"]))

    def step_physics(self, dt):
        alive = []
        for p in self.fireworks:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 95 * dt
            p[2] *= 0.985
            p[4] -= dt
            if p[4] > 0 and -40 < p[0] < W + 40 and -40 < p[1] < H + 40:
                alive.append(p)
        self.fireworks = alive

    def click(self, x, y):
        # 先判断有没有点到球饰（取最近的一颗）
        best = None
        for bx, by, size, ball in self.ball_hits:
            d2 = (x - bx) ** 2 + (y - by) ** 2
            if d2 <= (size * 0.60) ** 2 and (best is None or d2 < best[0]):
                best = (d2, (bx, by, size, ball))
        if best is not None:
            self.open_ball(best[1])
            return

        if self.phase in ("form", "hold", "return"):
            self.phase = "burst"
            self.phase_t = 0.0
            self.burst()
        for _ in range(34):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(30, 200)
            self.fireworks.append([
                float(x), float(y),
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(0.7, 1.4),
                random.choice(SNOW_MIX + (WARM,)),
                random.uniform(0.8, 2.0),
            ])

    # ---------------- 合成一帧 ----------------

    def render(self, t, dt):
        frame = self.sky.copy()
        frame.paste(self.front, (0, 0), self.front)
        frame = self.draw_tree(frame, t)
        self.draw_balls(frame)
        self.draw_gifts(frame)
        self.draw_surprises(frame)
        self.draw_flare(frame, t)
        self.draw_twinkles(frame, t)
        self.draw_snow(frame, dt, t)
        return frame


# ----------------------------------------------------------------------
# 窗口
# ----------------------------------------------------------------------

class App:
    def __init__(self, root):
        self.root = root
        self.tree = Tree()

        self.canvas = tk.Canvas(root, width=W, height=H, highlightthickness=0, bg="#010002")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", lambda e: self.tree.click(e.x, e.y))

        self.photo = ImageTk.PhotoImage(self.tree.render(0.0, 0.0))
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)

        self.t0 = time.time()
        self.last = self.t0
        self.tick()

    def tick(self):
        start = time.time()
        t = start - self.t0
        dt = min(0.08, start - self.last)
        self.last = start

        self.tree.update(dt, t)
        self.tree.step_physics(dt)
        self.photo.paste(self.tree.render(t, dt))

        cost = int((time.time() - start) * 1000)
        self.root.after(max(1, 33 - cost), self.tick)


def main():
    root = tk.Tk()
    root.title("一树星光 · Starlight")
    root.resizable(False, False)
    root.configure(bg="#010002")
    App(root)
    root.bind("<Escape>", lambda _e: root.destroy())
    root.mainloop()


if __name__ == "__main__":
    main()
