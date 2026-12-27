import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
W,H=1040,1500; r=np.random.default_rng(26)
def blur(a,s): return np.asarray(Image.fromarray(np.uint8(np.clip(a*40+128,0,255))).filter(ImageFilter.GaussianBlur(s)),float)/40-3.2
n=r.normal(size=(H,W)); mott=blur(n*3,14); mott/=mott.std(); fine=blur(n,0.7); fine/=fine.std()
im=Image.new('L',(W*2,H*2),128); d=ImageDraw.Draw(im)
for _ in range(5200):
    x,y=r.uniform(0,W*2),r.uniform(0,H*2); a=r.uniform(0,6.28); L=r.uniform(14,60); c=r.uniform(-.35,.35)
    pts=[(x,y)]
    for k in range(5): a+=c; x+=np.cos(a)*L/5; y+=np.sin(a)*L/5; pts.append((x,y))
    d.line(pts,fill=int(128+r.choice([-1,1],p=[.62,.38])*r.uniform(18,60)),width=int(r.integers(1,3)))
fib=np.asarray(im.resize((W,H),Image.LANCZOS),float)-128
v=fine*6+mott*1.6+fib*0.55
# alpha texture: dark where v<0, light where v>0, so no blend mode is needed on the panel
out=np.zeros((H,W,4),np.uint8); dk=v<0
out[dk,:3]=(62,46,24); out[~dk,:3]=(255,252,240)
out[...,3]=np.clip(np.abs(v)*1.7,0,80)
Image.fromarray(out).save(sys.argv[1],optimize=True)
