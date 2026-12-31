#!/usr/bin/env python3
"""The pictures the spells are painted with (scripts/world3d/spells/, task S5-22): run it, then import.
  python3 -I tools/world3d/spell_textures.py [puff flow fire frost rune ...]     -> assets/world3d/fx/sp_*.png
All are reckoned, nothing is drawn by hand or taken from elsewhere: smoke is a lit volume.
  sp_puff   8 x 4 frames of a cloud that swells and thins out: r = lit from above left, g = lit from within, b = depth, a = cover
  sp_flow   seamless noise: r = soft, g = veins, b = long streaks along v, a = cells
  sp_fire   8 x 4 frames of two flames, the last runs into the first: r, b = heat, g, a = soot
  sp_frost  seamless ice: r = cracks, g = needles of frost, b = clouds in the ice, a = how high it stands
  sp_rune   the circle of the teleport: r = lines, g = signs, b = glow round both, a = rays
"""
import sys, os
import numpy as np
from scipy import ndimage as nd
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'world3d', 'fx')
rng = np.random.default_rng(1231)


def save(name, *chans):
    a = np.clip(np.stack(chans, -1), 0, 1)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, name + '.png'), optimize=True)
    print(name, a.shape, 'means', a.reshape(-1, a.shape[-1]).mean(0).round(3))


def spectral(shape, power, lo=1.0, hi=1e9, stretch=None, seed=0):
    """Seamless noise of any dimension: random waves, long ones stronger. 0 to 1."""
    r = np.random.default_rng(seed)
    f = np.meshgrid(*[np.fft.fftfreq(n) * n for n in shape], indexing='ij')
    if stretch:
        f = [x * s for x, s in zip(f, stretch)]
    k = np.sqrt(sum(x * x for x in f))
    amp = np.where((k >= lo) & (k <= hi), 1.0 / np.maximum(k, 1e-6) ** power, 0.0)
    n = np.fft.ifftn(np.fft.fftn(r.standard_normal(shape)) * amp).real
    n = (n - n.mean()) / n.std()
    return 0.5 + 0.5 * np.tanh(n * 0.75)


def puff():
    N, FR = 96, 32
    ax = np.linspace(-1, 1, N)
    y, x, z = np.meshgrid(-ax, ax, ax, indexing='ij')  # row 0 = top
    r = np.sqrt(x * x + y * y + z * z)
    big = spectral((N, N, N), 2.3, 1, 12, seed=3) - 0.5
    big2 = spectral((N, N, N), 2.3, 1, 12, seed=4) - 0.5
    fine = spectral((N, N, N), 1.7, 5, 40, seed=5) - 0.5
    warp = [spectral((N, N, N), 2.6, 1, 8, seed=s) - 0.5 for s in (6, 7, 8)]
    gx, gy, gz = np.meshgrid(*[np.arange(N, dtype=float)] * 3, indexing='ij')
    sheet = np.zeros((4 * 128, 8 * 128, 4))
    for f in range(FR):
        t = f / (FR - 1)
        rad = 0.42 + 0.30 * t ** 0.55
        a = 7.0 + 16.0 * t
        c = [gx + warp[0] * a, gy + warp[1] * a, gz + warp[2] * a]
        lump = nd.map_coordinates(big * (1 - t) + big2 * t, c, order=1, mode='wrap')
        det = nd.map_coordinates(fine, [c[0] + 9 * t, c[1] - 5 * t, c[2]], order=1, mode='wrap')
        d = (rad - r) / 0.42 + lump * (1.75 + 0.5 * t) + det * (0.7 + 0.9 * t)
        dens = np.clip(d * 1.7 - 1.7 * t ** 1.4, 0, 1) * np.clip((0.96 - r) * 4, 0, 1)
        dens = nd.gaussian_filter(dens, 0.6)
        k = 14.0 / N
        L = np.array([-0.45, 0.80, 0.40])
        L /= np.linalg.norm(L)
        lit = np.zeros_like(dens)  # how much lies between here and the light, by steps along it
        for s in range(1, 13):
            o = L * s * 3.2
            lit += nd.shift(dens, (o[1], -o[0], -o[2]), order=1) * 3.2
        lit = np.exp(-lit * k * 1.1)
        glow = np.exp(-(nd.gaussian_filter(dens, 7) * 3.0)) * 0 + np.exp(-((r / (rad * 0.75)) ** 2) * 1.6)  # a light in the middle, seen through what lies before it
        T = np.ones((N, N))
        col = np.zeros((N, N, 3))
        for i in range(N - 1, -1, -1):  # from the eye inwards
            al = 1 - np.exp(-dens[:, :, i] * k * (1.7 - 0.7 * t))
            for q, v in enumerate((lit, glow, (z + 1) * 0.5)):
                col[:, :, q] += T * al * v[:, :, i]
            T *= 1 - al
        A = 1 - T
        fr = np.dstack([col / np.maximum(A, 1e-4)[..., None], A])
        fr = np.dstack([nd.zoom(fr[..., q], 128 / N, order=1) for q in range(4)])
        sheet[(f // 8) * 128:(f // 8 + 1) * 128, (f % 8) * 128:(f % 8 + 1) * 128] = fr
    save('sp_puff', *[sheet[..., q] for q in range(4)])


def flow():
    n = 256
    soft = spectral((n, n), 1.5, 2, 90, seed=11)
    veins = np.zeros((n, n))
    for i, (lo, hi, w) in enumerate(((2, 9, 1.0), (5, 22, 0.6), (11, 44, 0.35))):
        a = spectral((n, n), 1.5, lo, hi, seed=20 + i)
        veins += w * np.exp(-np.abs(a - 0.5) * (26 - 3 * i))
    veins = np.clip(veins / 1.15, 0, 1)
    streak = spectral((n, n), 1.45, 2, 120, stretch=(4.0, 1.0), seed=31)
    streak = np.clip((streak - 0.5) * 1.25 + 0.5, 0, 1)
    p = rng.random((46, 2)) * n
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.stack([np.hypot((yy - q[0] + n / 2) % n - n / 2, (xx - q[1] + n / 2) % n - n / 2) for q in p])
    d.sort(0)
    save('sp_flow', soft, veins, streak, np.clip((d[1] - d[0]) / 22.0, 0, 1))


def waves(shape, power, lo, hi, stretch, seed):
    """Seamless noise round 0, for what sways."""
    r=np.random.default_rng(seed); ky=np.fft.fftfreq(shape[0])*shape[0]; kx=np.fft.fftfreq(shape[1])*shape[1]
    KX,KY=np.meshgrid(kx,ky); sx,sy=stretch or (1,1); K=np.hypot(KX*sx,KY*sy); K[0,0]=1
    f=np.where((K>=lo)&(K<=hi),K**(-power/2),0)*np.exp(2j*np.pi*r.random(shape)); f[0,0]=0
    a=np.fft.ifft2(f).real; return (a-a.mean())/a.std()


def fire():
    """Two tall flames of 32 pictures that run round without a seam: slender tongues that sway, lick up, taper and tear off. The channels:
    r, b = heat of the one and the other, g, a = their soot. A picture is taller than wide, squeezed into a square."""
    out=[]
    for seed in (3,11):
        r=np.random.default_rng(seed); W=H=256; frames=32
        n1=waves((256, 256), 4.0, 1, 4, (1, 0.8), seed); n2=waves((256,256),4.0,2,10,(1,0.7),seed+1); n3=waves((256,256),2.2,6,60,(1,0.35),seed+2)
        Y,X=np.meshgrid(1-(np.arange(H)+0.5)/H,(np.arange(W)+0.5)/W*2-1,indexing='ij')
        samp=lambda n,x,y: nd.map_coordinates(n,[(y%1.0)*256,(x%1.0)*256],order=1,mode='grid-wrap')
        K=[dict(x=(0.0,-0.17,0.19,-0.30,0.31)[i]+r.uniform(-0.04,0.04),h=h,w=w,ph=r.uniform(0,6.28),sp=int(r.integers(1,3)),lean=r.uniform(-0.18,0.18)) for i,(h,w) in enumerate(((0.96,0.23),(0.74,0.17),(0.64,0.16),(0.42,0.13),(0.36,0.12)))]
        sheet=np.zeros((512,1024,2))
        for f in range(frames):
            t=f/frames; two=2*np.pi
            # the whole body wanders more the higher it is, and the wandering runs upwards
            sway=0.15*Y**1.1*samp(n1,0.5+0.10*X,-Y*0.60+t)+0.085*Y**0.8*samp(n2,X*0.16+0.3,-Y*0.45+2*t)
            x=X-sway; y=Y+0.045*samp(n2,X*0.25+0.7,-Y*0.45+2*t)*Y
            d=np.zeros_like(X)
            for q in K:
                hh=q['h']*(0.84+0.16*np.sin(two*q['sp']*t+q['ph'])+0.08*np.sin(two*3*t+2*q['ph']))
                u=np.clip(y/hh,0,1.2); cx=q['x']*(0.35+0.95*np.clip(u*1.6,0,1)-0.12*u)+q['lean']*u*u
                w=q['w']*(np.clip(1-u,0,1)**0.9)*(0.22+1.18*np.sin(np.clip(u*3.4,0,1.5708)))+0.004
                g=1-np.abs(x-cx)/w; g=np.where(u<1,g,-1)
                e_=np.clip(g,0,1)**0.8*(1-0.66*u); d=np.maximum(d,e_)+0.18*np.minimum(d,e_)
            licks=samp(n3,X*0.42+0.1,-Y*0.50+2*t); big=samp(n2,X*0.33+0.5,-Y*0.42+2*t)
            tear=0.07*licks*(0.2+Y)+0.15*(big-0.25)*np.clip(Y*1.6-0.1,0,1)
            h=np.clip(d*1.12+tear*(d>0.0)-0.04-0.16*np.clip(Y-0.45,0,1),0,1.1)
            # strands of light inside it
            h=h*(0.80+0.24*np.clip(samp(n2,X*0.7+0.4,-Y*0.4+2*t)*0.6+0.5,0,1.3))
            foot=np.clip((Y-0.10*(1-np.exp(-(X/0.16)**2)))/0.20,0,1)**0.8; side=np.clip((1-np.abs(X))/0.12,0,1); top=np.clip((1-Y)/0.08,0,1)
            h=np.clip(h*foot*side*top,0,1); h=np.where(h>0.03,h,0)
            s=np.clip(nd.gaussian_filter(np.roll(h,-26,axis=0),9)*1.3-h,0,1)*np.clip(Y*2-0.5,0,1)*side*top
            o=(f//8)*128,(f%8)*128
            for c,im in enumerate((nd.gaussian_filter(h,0.8),s)): sheet[o[0]:o[0]+128,o[1]:o[1]+128,c]=np.asarray(Image.fromarray(im.astype(np.float32)).resize((128,128),Image.LANCZOS)).clip(0,1)
        out.append(sheet)
    save('sp_fire', out[0][..., 0], out[0][..., 1], out[1][..., 0], np.maximum(out[1][..., 1], 0.004))


def frost():
    n = 512
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    wa, wb = [(spectral((n, n), 1.8, 2, 40, seed=s) - 0.5) for s in (41, 42)]

    def cells(count, warp, seed):
        p = np.random.default_rng(seed).random((count, 2)) * n
        y, x = yy + wa * warp, xx + wb * warp
        d1 = np.full((n, n), 1e9); d2 = d1.copy(); who = np.zeros((n, n), int)
        for i, q in enumerate(p):
            d = np.hypot((y - q[0] + n / 2) % n - n / 2, (x - q[1] + n / 2) % n - n / 2)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d)); who = np.where(m, i, who); d1 = np.where(m, d, d1)
        return d2 - d1, who
    e1, w1 = cells(24, 46, 43)
    e2, w2 = cells(110, 26, 44)
    e3, _ = cells(420, 14, 45)
    pick = np.random.default_rng(46).random(200)
    cracks = np.exp(-e1 / 1.5) + 0.42 * np.exp(-e1 / 9.0) + (0.75 * np.exp(-e2 / 1.1) + 0.16 * np.exp(-e2 / 5.0)) * (pick[w2] > 0.35) + 0.22 * np.exp(-e3 / 0.9)
    # needles: noise drawn out along a direction that turns from cell to cell
    need = np.zeros((n, n))
    for i in range(12):
        a = np.pi * i / 12
        f = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing='ij')
        al = f[0] * np.sin(a) + f[1] * np.cos(a); ac = -f[0] * np.cos(a) + f[1] * np.sin(a)
        amp = np.exp(-(al / 9.0) ** 2) * np.exp(-((np.abs(ac) - 34) / 26.0) ** 2)
        s = np.fft.ifft2(np.fft.fft2(np.random.default_rng(60 + i).standard_normal((n, n))) * amp).real
        s = np.clip(s / s.std() * 0.55, 0, 1.6)
        need = np.where(w2 % 12 == i, s, need)
    need = nd.gaussian_filter(need, 0.5, mode='wrap') * (0.35 + 0.65 * spectral((n, n), 1.8, 2, 20, seed=47))
    cloud = spectral((n, n), 1.7, 2, 60, seed=48)
    high = nd.gaussian_filter(np.clip(e2 / 14.0, 0, 1), 1.2, mode='wrap') * 0.55 + 0.25 * cloud + 0.2 * np.clip(need, 0, 1)
    save('sp_frost', np.clip(cracks, 0, 1), np.clip(need, 0, 1), cloud, high)


def rune():
    n, S = 512, 4
    N = n * S
    from PIL import ImageDraw
    r = np.random.default_rng(77)

    def canvas():
        im = Image.new('L', (N, N), 0)
        return im, ImageDraw.Draw(im)
    c = N / 2
    P = lambda a, q: (c + np.cos(a) * q * c, c + np.sin(a) * q * c)
    li, dl = canvas()

    def ring(q, w):
        dl.ellipse([c - q * c, c - q * c, c + q * c, c + q * c], outline=255, width=int(w * S))
    ring(0.97, 3.0); ring(0.935, 1.2); ring(0.745, 1.2); ring(0.72, 2.6); ring(0.33, 2.0); ring(0.30, 1.0)
    for k, q in ((7, 0.72),):  # a star of seven points, drawn in one stroke
        for i in range(k):
            for step, w in ((3, 1.6), (2, 1.0)):
                dl.line([P(i * 2 * np.pi / k - np.pi / 2, q), P((i + step) * 2 * np.pi / k - np.pi / 2, q)], fill=255, width=int(w * S))
    for i in range(7):
        a = i * 2 * np.pi / 7 - np.pi / 2
        x, y = P(a, 0.72); q = 0.052 * c
        dl.ellipse([x - q, y - q, x + q, y + q], fill=0, outline=255, width=int(1.8 * S))
    for i in range(84):
        a = i * 2 * np.pi / 84
        dl.line([P(a, 0.935), P(a, 0.955 if i % 3 else 0.905)], fill=255, width=int(1.2 * S))
    si, ds = canvas()
    for i in range(28):  # signs of our own: a stem and a few strokes
        a = (i + 0.5) * 2 * np.pi / 28
        def at(u, v):
            q = 0.835 + v * 0.052
            return P(a + u * 0.052 / 0.835, q)
        w = int(2.6 * S)
        ds.line([at(0, -1), at(0, 1)], fill=255, width=w)
        for _ in range(r.integers(2, 4)):
            s = r.choice([-1, 1]); v0 = r.choice([-0.8, -0.2, 0.4, 0.9]); v1 = v0 + r.choice([-0.6, 0.0, 0.6])
            ds.line([at(0, v0), at(s * 1.0, np.clip(v1, -1, 1))], fill=255, width=w)
        if r.random() < 0.4:
            x, y = at(r.choice([-1, 1]) * 0.9, r.choice([-0.9, 0.9])); q = 2.2 * S
            ds.ellipse([x - q, y - q, x + q, y + q], fill=255)
    li, si = [np.asarray(m.resize((n, n), Image.LANCZOS), float) / 255 for m in (li, si)]
    glow = nd.gaussian_filter(li + si, 5) * 1.9 + nd.gaussian_filter(li + si, 14) * 1.3
    yy, xx = np.mgrid[0:n, 0:n] / (n / 2) - 1
    a = np.arctan2(yy, xx); q = np.hypot(xx, yy)
    rays = np.zeros((n, n))
    for i in range(46):
        a0, w = r.random() * 6.283 - np.pi, 0.008 + 0.03 * r.random()
        d = np.abs((a - a0 + np.pi) % (2 * np.pi) - np.pi)
        rays += (0.3 + 0.7 * r.random()) * np.exp(-(d / w) ** 2) * np.clip(1 - q / (0.5 + 0.5 * r.random()), 0, 1)
    save('sp_rune', li, si, glow, np.clip(rays, 0, 1))


for what in sys.argv[1:] or ['puff', 'flow', 'fire', 'frost', 'rune']:
    globals()[what]()
