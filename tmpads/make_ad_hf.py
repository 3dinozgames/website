import sys, subprocess, json, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H, FPS = 1080, 1920, 30
D = '/home/user/ads'
UP = '/mnt/user-data/uploads/Projeler/spin-gladiators-app'
LOGO = Image.open(f'{D}/logo.webp').convert('RGBA')
ICON = Image.open(f'{D}/icon.png').convert('RGBA')
AS = Image.open(f'{D}/as.png').convert('RGBA')
GP = Image.open(f'{D}/gp.png').convert('RGBA')
CIN = f'{D}/cinzel.woff'
LIL = f'{D}/lilita.woff'
GOLD = (255, 205, 80)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-1500:]); raise SystemExit(1)
    return r.stdout


def frame_at(src, t, out):
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', src, '-frames:v', '1', '-vf', f'scale={W}:{H}', out])
    return Image.open(out).convert('RGB')


def text_c(dr, y, s, font, fill, stroke=6, sc=(20, 10, 4)):
    w = dr.textlength(s, font=font)
    dr.text(((W - w) / 2, y), s, font=font, fill=fill, stroke_width=stroke, stroke_fill=sc)


def fit_font(path, s, maxw, size):
    while size > 20:
        f = ImageFont.truetype(path, size)
        if ImageDraw.Draw(Image.new('RGB', (1, 1))).textlength(s, font=f) <= maxw:
            return f
        size -= 4
    return ImageFont.truetype(path, size)


def paste_c(base, im, cy, w):
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    base.alpha_composite(im, ((W - im.width) // 2, int(cy - im.height / 2)))
    return im.height


def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def intro(bg, kicker, title, out, dur=1.5):
    """bg: first clip frame. logo pops in, kicker + title rise."""
    base = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(10))).enhance(0.55).convert('RGBA')
    fdir = f'{out}_f'; os.makedirs(fdir, exist_ok=True)
    n = int(dur * FPS)
    fk = fit_font(CIN, kicker, 900, 58)
    ft = fit_font(CIN, title, 960, 104)
    for i in range(n):
        t = i / FPS
        im = base.copy()
        # vignette glow
        s = 0.6 + 0.4 * ease(t / 0.45)
        paste_c(im, LOGO, 640, int(860 * s))
        dr = ImageDraw.Draw(im)
        a = ease((t - 0.35) / 0.4)
        if a > 0:
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(lay)
            dy = int((1 - a) * 40)
            text_c(d2, 1080 + dy, kicker, fk, GOLD, 4)
            text_c(d2, 1170 + dy, title, ft, (255, 248, 230), 7)
            lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
            im.alpha_composite(lay)
        im.convert('RGB').save(f'{fdir}/{i:04d}.jpg', quality=92)
    tmp = out + '.tmp.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{fdir}/%04d.jpg', '-f', 'lavfi', '-t', str(dur), '-i', 'anullsrc=r=48000:cl=stereo',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', tmp])
    os.replace(tmp, out)


def endcard(bg, out, dur=2.5):
    base = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(18))).enhance(0.5).convert('RGBA')
    fdir = f'{out}_f'; os.makedirs(fdir, exist_ok=True)
    n = int(dur * FPS)
    fp = ImageFont.truetype(LIL, 92)
    for i in range(n):
        t = i / FPS
        im = base.copy()
        paste_c(im, LOGO, 520, int(820 * (0.85 + 0.15 * ease(t / 0.35))))
        a = ease((t - 0.15) / 0.35)
        ic = ICON.resize((300, 300), Image.LANCZOS)
        m = Image.new('L', (300, 300), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 299, 299), 66, fill=255)
        ic.putalpha(m)
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        lay.alpha_composite(ic, ((W - 300) // 2, 830))
        d2 = ImageDraw.Draw(lay)
        parts = [('PLAY ', (255, 255, 255)), ('FREE', GOLD), (' NOW', (255, 255, 255))]
        tw = sum(d2.textlength(p, font=fp) for p, _ in parts); x = (W - tw) / 2
        for p, c in parts:
            d2.text((x, 1190), p, font=fp, fill=c, stroke_width=6, stroke_fill=(20, 10, 4)); x += d2.textlength(p, font=fp)
        bw = 420
        a1 = AS.resize((bw, int(AS.height * bw / AS.width)), Image.LANCZOS)
        g1 = GP.resize((bw, int(GP.height * bw / GP.width)), Image.LANCZOS)
        hh = max(a1.height, g1.height)
        lay.alpha_composite(a1, (W // 2 - bw - 20, 1360 + (hh - a1.height) // 2))
        lay.alpha_composite(g1, (W // 2 + 20, 1360 + (hh - g1.height) // 2))
        lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
        im.alpha_composite(lay)
        im.convert('RGB').save(f'{fdir}/{i:04d}.jpg', quality=92)
    tmp = out + '.tmp.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{fdir}/%04d.jpg', '-f', 'lavfi', '-t', str(dur), '-i', 'anullsrc=r=48000:cl=stereo',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', tmp])
    os.replace(tmp, out)


def caption_png(text, out):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    f = fit_font(CIN, text, 960, 84)
    text_c(dr, 1580, text, f, (255, 248, 230), 7)
    im.save(out)


def body(src, caption, out, dur=11.0, cap_until=3.2):
    cap = out + '_cap.png'; caption_png(caption, cap)
    tmp = out + '.tmp.mp4'
    vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1[v];"
          f"[1:v]format=rgba,fade=t=in:st=0.2:d=0.3:alpha=1,fade=t=out:st={cap_until-0.3}:d=0.3:alpha=1[c];"
          f"[v][c]overlay=0:0:enable='lte(t,{cap_until})'[o]")
    run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-loop', '1', '-t', str(dur), '-i', cap, '-filter_complex', vf, '-map', '[o]', '-map', '0:a?',
         '-t', str(dur), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', tmp])
    os.replace(tmp, out)


def build(name, src, kicker, title, caption):
    pre = f'{D}/{name}'
    dur = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src]).strip())
    bd = min(11.0, dur)
    f0 = frame_at(src, 0.05, pre + '_first.jpg')
    fl = frame_at(src, max(0, bd - 0.2), pre + '_last.jpg')
    intro(f0, kicker, title, pre + '_a.mp4')
    body(src, caption, pre + '_b.mp4', bd)
    endcard(fl, pre + '_c.mp4')
    lst = pre + '_list.txt'
    open(lst, 'w').write(''.join(f"file '{pre}_{k}.mp4'\n" for k in 'abc'))
    joined = pre + '_joined.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', joined])
    # gentle audio: normalise loudness, fade out at the end
    total = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', joined]).strip())
    final = f'{D}/{name}.mp4'; tmp = final + '.tmp.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-i', joined, '-c:v', 'copy', '-af', f'loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={total-1.2}:d=1.2', '-c:a', 'aac', '-b:a', '192k', tmp])
    os.replace(tmp, final)
    print(name, 'ok', round(total, 2))


if __name__ == '__main__':
    cfg = json.loads(sys.argv[1])
    build(**cfg)
