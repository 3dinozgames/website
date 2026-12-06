import sys, os, json
sys.path.insert(0, '/home/user/ads')
from make_ad_hf import *  # W,H,FPS,D, intro, endcard, caption_png, run, fit_font, text_c, ease, CIN, GOLD
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

A = '/home/user/ads/gp'
ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS)]


def gp(src, ss, dur, caption, out, flash=True):
    cap = out + '_cap.png'
    caption_png(caption, cap)
    z = 0.06
    vf = (f"[0:v]trim=start={ss}:duration={dur},setpts=PTS-STARTPTS,"
          f"scale=w='trunc({W}*(1+{z}*t/{dur})/2)*2':h=-2:eval=frame,crop={W}:{H},setsar=1"
          + (",fade=t=in:st=0:d=0.15:color=white" if flash else "") + "[v];"
          f"[1:v]format=rgba,fade=t=in:st=0.1:d=0.25:alpha=1,fade=t=out:st={dur-0.3}:d=0.25:alpha=1[c];"
          f"[v][c]overlay=0:0[o]")
    run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-loop', '1', '-t', str(dur), '-i', cap,
         '-filter_complex', vf, '-map', '[o]', '-t', str(dur)] + ENC + [out])


def rounded(im, r):
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    im = im.convert('RGBA'); im.putalpha(m); return im


def ui(img, bg, dur, caption, out, crop_top=0):
    shot = Image.open(img).convert('RGB')
    if crop_top:
        shot = shot.crop((0, int(shot.height * crop_top), shot.width, shot.height))
    base = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(16))).enhance(0.45).convert('RGBA')
    cw = 760
    card = rounded(shot.resize((cw, int(shot.height * cw / shot.width)), Image.LANCZOS), 44)
    ch = card.height
    if ch > 1600:
        card = card.crop((0, 0, cw, 1600)); card = rounded(card, 44); ch = 1600
    sh = Image.new('RGBA', (cw + 80, ch + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 50, cw + 40, ch + 50), 50, fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    ft = fit_font(CIN, caption, 980, 78)
    fdir = out + '_f'; os.makedirs(fdir, exist_ok=True)
    n = int(round(dur * FPS))
    cy = 1050 if caption else 960
    for i in range(n):
        t = i / FPS
        s = 0.9 + 0.1 * ease(t / 0.3) + 0.025 * t / dur
        im = base.copy()
        w2, h2 = int((cw + 80) * s), int((ch + 80) * s)
        im.alpha_composite(sh.resize((w2, h2)), ((W - w2) // 2, int(cy - h2 / 2)))
        c2 = card.resize((int(cw * s), int(ch * s)), Image.LANCZOS)
        im.alpha_composite(c2, ((W - c2.width) // 2, int(cy - c2.height / 2)))
        if caption:
            a = ease((t - 0.05) / 0.25)
            lay = Image.new('RGBA', (W, 230), (0, 0, 0, 0)); d2 = ImageDraw.Draw(lay)
            text_c(d2, 70, caption, ft, GOLD, 7)
            lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
            im.alpha_composite(lay, (0, 40))
        im.convert('RGB').save(f'{fdir}/{i:04d}.jpg', quality=92)
    run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{fdir}/%04d.jpg', '-vf', 'fade=t=in:st=0:d=0.12:color=white'] + ENC + [out])


def silent(src, out):
    run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-an'] + ENC + [out])


def build(name, kicker, title, segs, music):
    pre = f'{A}/{name}'
    first = None
    parts = []
    for k, s in enumerate(segs):
        o = f'{pre}_{k}.mp4'
        if s[0] == 'gp':
            _, src, ss, dur, cap = s
            if first is None:
                first = frame_at(f'{A}/{src}', ss + 0.5, pre + '_first.jpg')
            gp(f'{A}/{src}', ss, dur, cap, o, flash=k > 0)
        else:
            _, img, bgsrc, bgt, dur, cap, ct = s
            bg = frame_at(f'{A}/{bgsrc}', bgt, pre + f'_bg{k}.jpg')
            ui(f'{A}/{img}', bg, dur, cap, o, ct)
        parts.append(o)
    last = frame_at(parts[-1], 0.5, pre + '_last.jpg') if segs[-1][0] == 'ui' else frame_at(f'{A}/{segs[-1][1]}', segs[-1][2] + segs[-1][3] - 0.2, pre + '_last.jpg')
    ia, ec = pre + '_in.mp4', pre + '_end.mp4'
    intro(first, kicker, title, ia + '.a.mp4'); silent(ia + '.a.mp4', ia)
    endcard(last, ec + '.a.mp4'); silent(ec + '.a.mp4', ec)
    allp = [ia] + parts + [ec]
    lst = pre + '_list.txt'
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in allp))
    vj = pre + '_v.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vj])
    total = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', vj]).strip())
    final = f'{A}/{name}.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-i', vj, '-i', music, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
         '-af', f'atrim=0:{total},loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={total-0.9}:d=0.9',
         '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', str(total), final + '.tmp.mp4'])
    os.replace(final + '.tmp.mp4', final)
    print(name, 'ok', round(total, 2))


if __name__ == '__main__':
    cfg = json.loads(open(sys.argv[1]).read())
    build(**cfg)
