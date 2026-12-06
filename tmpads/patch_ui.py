p = '/home/user/ads/gp/make_ad_gp.py'
s = open(p).read()
old = "    shot = Image.open(img).convert('RGB')\n    if crop_top:\n        shot = shot.crop((0, int(shot.height * crop_top), shot.width, shot.height))\n"
new = """    if img.endswith('.mp4'):
        fd = img + '_fr'; os.makedirs(fd, exist_ok=True)
        run(['ffmpeg', '-v', 'error', '-y', '-i', img, '-q:v', '2', f'{fd}/%04d.jpg'])
        shots = [Image.open(f'{fd}/{x}').convert('RGB') for x in sorted(os.listdir(fd))]
    else:
        shots = [Image.open(img).convert('RGB')]
    if crop_top:
        shots = [sh_.crop((0, int(sh_.height * crop_top), sh_.width, sh_.height)) for sh_ in shots]
    shot = shots[0]
"""
assert old in s
s = s.replace(old, new)
old2 = "        c2 = card.resize((int(cw * s), int(ch * s)), Image.LANCZOS)\n"
new2 = """        if len(shots) > 1:
            fr = shots[min(i, len(shots) - 1)]
            card = rounded(fr.resize((cw, int(fr.height * cw / fr.width)), Image.LANCZOS), 44)
            if card.height > 1600: card = rounded(card.crop((0, 0, cw, 1600)), 44)
        c2 = card.resize((int(cw * s), int(ch * s)), Image.LANCZOS)
"""
assert old2 in s
s = s.replace(old2, new2)
s = s.replace("s = 0.9 + 0.1 * ease(t / 0.3) + 0.025 * t / dur", "s = (0.9 + 0.1 * ease(t / 0.3) + 0.025 * t / dur) if len(shots) == 1 else (0.94 + 0.06 * ease(t / 0.25))")
open(p, 'w').write(s)
print('patched')
