# Guncelleme ekrani gorselleri: donen halka (48 kare), ilerleme cubugu, hata simgesi. Zemin siyah ve opak:
# tema motoru kareleri ust uste cizdigi icin saydam kare iz birakir.
import math, os
from PIL import Image, ImageDraw
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'varlik'); S=4
MAVI=(3,129,254); IZ=(26,30,38)
def halka(aci, N=300, kal=20):
    n=N*S; im=Image.new('RGB',(n,n)); d=ImageDraw.Draw(im); k=kal*S; b=[k,k,n-k,n-k]
    d.ellipse(b,outline=IZ,width=k)
    yay=250; adim=2
    for i in range(0,yay,adim):                      # kuyruk -> bas
        t=i/yay; c=tuple(int(IZ[j]+(MAVI[j]-IZ[j])*t**1.4) for j in range(3))
        d.arc(b,aci+i-.6,aci+i+adim+.6,fill=c,width=k)
    r=(n-2*k)/2-k/2; a=math.radians(aci+yay); cx=n/2+r*math.cos(a); cy=n/2+r*math.sin(a)
    d.ellipse([cx-k/2,cy-k/2,cx+k/2,cy+k/2],fill=MAVI)
    return im.resize((N,N),Image.LANCZOS)
F=48
for f in range(F): halka(f*360/F).save(f'{D}/ota_halka{f+1:03d}.png',optimize=True)
def cubuk(renk,ad,w=640,h=10):
    im=Image.new('RGB',(w*S,h*S)); ImageDraw.Draw(im).rounded_rectangle([0,0,w*S-1,h*S-1],h*S//2,fill=renk)
    im.resize((w,h),Image.LANCZOS).save(f'{D}/{ad}.png',optimize=True)
cubuk(IZ,'ota_cubuk_bos'); cubuk(MAVI,'ota_cubuk_dolu')
def dugme(renk,ad,w=860,h=132):
    im=Image.new('RGB',(w*S,h*S)); ImageDraw.Draw(im).rounded_rectangle([0,0,w*S-1,h*S-1],h*S//2,fill=renk)
    im.resize((w,h),Image.LANCZOS).save(f'{D}/{ad}.png',optimize=True)
dugme(MAVI,'ota_dugme_mavi'); dugme((44,46,52),'ota_dugme_gri')
N=220; im=Image.new('RGB',(N*S,N*S)); d=ImageDraw.Draw(im); K=(242,78,78)
d.ellipse([0,0,N*S-1,N*S-1],fill=(52,20,22)); d.rounded_rectangle([100*S,52*S,120*S,132*S],10*S,fill=K); d.ellipse([97*S,146*S,123*S,172*S],fill=K)
im.resize((N,N),Image.LANCZOS).save(f'{D}/ota_hata.png',optimize=True)
print(len(os.listdir(D)),'dosya',sum(os.path.getsize(f'{D}/{x}') for x in os.listdir(D)),'bayt')
