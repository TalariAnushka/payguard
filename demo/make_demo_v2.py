#!/usr/bin/env python3
"""PayGuard premium vertical phone-app demo (1080x1920)."""
import math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H,FPS,DUR=1080,1920,30,40
OUT=os.path.dirname(os.path.abspath(__file__))
FB="/usr/share/fonts/truetype/noto/NotoSansDisplay-Bold.ttf"
FX="/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf"
FR="/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
FM="/usr/share/fonts/truetype/noto/NotoSansDisplay-Medium.ttf"
def font(p,s): return ImageFont.truetype(p,s)
def clamp(x,a=0,b=1): return max(a,min(b,x))
def ease(x): x=clamp(x); return 1-(1-x)**3
def eio(x): x=clamp(x); return x*x*(3-2*x)
def lerp(a,b,t): return a+(b-a)*t
def seg(t,a,b): return clamp((t-a)/(b-a))

# ---------- background ----------
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
base=np.zeros((H,W,3),np.float32)
top=np.array([7,10,24],np.float32); bot=np.array([16,10,34],np.float32)
for c in range(3): base[:,:,c]=top[c]+(bot[c]-top[c])*(yy/H)
def glow(cx,cy,r,col,amp):
    d=np.exp(-(((xx-cx)**2+(yy-cy)**2)/(2*r*r)))
    for c in range(3): base[:,:,c]+=d*col[c]*amp
glow(180,260,520,(38,64,180),.55); glow(950,620,560,(110,48,190),.42)
glow(540,1780,620,(10,120,130),.30); glow(900,150,360,(30,150,180),.28)
BG=Image.fromarray(np.clip(base,0,255).astype(np.uint8))
# faint dot grid
d=ImageDraw.Draw(BG,'RGBA')
for gx in range(60,W,72):
    for gy in range(60,H,72): d.ellipse([gx-2,gy-2,gx+2,gy+2],fill=(255,255,255,14))

WHITE=(245,248,255); MUT=(158,170,199); DIM=(110,122,152)
BLUE=(79,124,255); VIO=(147,97,255); MINT=(46,230,168); AMBER=(255,183,77); RED=(255,92,108)
CARD=(255,255,255,13); LINE=(255,255,255,28)

def rr(dr,box,r,**kw): dr.rounded_rectangle(box,radius=r,**kw)
def txt(dr,xy,s,f,fill=WHITE,anchor="mm",spacing=6): dr.text(xy,s,font=f,fill=fill,anchor=anchor,spacing=spacing)
def wrap(dr,s,f,maxw):
    words=s.split(); lines=[]; cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if dr.textlength(t,font=f)<=maxw: cur=t
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines

def gradient_pill(size,c1,c2):
    w,h=size; arr=np.zeros((h,w,4),np.uint8)
    for c in range(3): arr[:,:,c]=np.linspace(c1[c],c2[c],w)[None,:]
    arr[:,:,3]=255
    im=Image.fromarray(arr); mask=Image.new('L',size,0)
    ImageDraw.Draw(mask).rounded_rectangle([0,0,w-1,h-1],radius=h//2,fill=255)
    im.putalpha(mask); return im
PAYBTN=gradient_pill((560,112),(59,110,255),(139,92,246))
KILLBTN=gradient_pill((560,104),(255,92,108),(255,130,80))

def finger(im,cx,cy,press=0,alpha=255):
    """Stylised fingertip: soft disc + ring ripple when pressing."""
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov)
    if press>0:
        r=46+90*press; a=int(150*(1-press))
        dr.ellipse([cx-r,cy-r,cx+r,cy+r],outline=(255,255,255,a),width=5)
        r2=30+55*press
        dr.ellipse([cx-r2,cy-r2,cx+r2,cy+r2],outline=(160,190,255,int(120*(1-press))),width=4)
    # fingertip
    for r,a in [(58,40),(46,70),(36,120)]:
        dr.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(255,220,200,a))
    dr.ellipse([cx-30,cy-30,cx+30,cy+30],fill=(255,226,205,235))
    dr.ellipse([cx-17,cy-24,cx+17,cy+8],fill=(255,242,232,255))  # nail
    if alpha<255:
        ov.putalpha(ov.getchannel('A').point(lambda v:int(v*alpha/255)))
    im.alpha_composite(ov)

def check(dr,cx,cy,r,col=MINT,prog=1):
    dr.ellipse([cx-r,cy-r,cx+r,cy+r],fill=col+(255,))
    pts=[(cx-r*.45,cy+r*.02),(cx-r*.12,cy+r*.38),(cx+r*.5,cy-r*.36)]
    if prog>=1: dr.line(pts,fill=(6,30,24,255),width=max(7,r//5),joint='curve')
    elif prog>0:
        p=pts[0]; q=pts[1] if prog<.5 else pts[2]
        tt=prog*2 if prog<.5 else (prog-.5)*2
        if prog>=.5: dr.line([pts[0],pts[1]],fill=(6,30,24,255),width=max(7,r//5))
        dr.line([p,(lerp(p[0],q[0],tt),lerp(p[1],q[1],tt))],fill=(6,30,24,255),width=max(7,r//5))

def spinner(dr,cx,cy,r,t,col=BLUE):
    for i in range(12):
        a=t*5.2+i*math.pi/6; al=int(40+200*(i/11))
        x,y=cx+r*math.cos(a),cy+r*math.sin(a)
        dr.ellipse([x-9,y-9,x+9,y+9],fill=col+(al,))

# phone geometry
PX,PY,PW,PH=160,205,760,1510
SX,SY,SW,SH=PX+22,PY+22,PW-44,PH-44

def phone_frame(im,dy=0,shake=0):
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov)
    x,y=PX+shake,PY+dy
    # shadow
    sh=Image.new('RGBA',(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sh)
    sd.rounded_rectangle([x+6,y+34,x+PW-6,y+PH+30],radius=92,fill=(0,0,0,190))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(38)))
    rr(dr,[x,y,x+PW,y+PH],92,fill=(24,28,44,255),outline=(255,255,255,70),width=3)
    rr(dr,[x+10,y+10,x+PW-10,y+PH-10],84,fill=(11,16,32,255))
    # screen clip content drawn separately, then island + status
    im.alpha_composite(ov)
    return x,y

def screen_layer():
    return Image.new('RGBA',(SW,SH),(0,0,0,0))

def paste_screen(im,layer,dy=0,shake=0):
    mask=Image.new('L',(SW,SH),0)
    ImageDraw.Draw(mask).rounded_rectangle([0,0,SW-1,SH-1],radius=72,fill=255)
    layer.putalpha(Image.composite(layer.getchannel('A'),Image.new('L',(SW,SH),0),mask))
    im.alpha_composite(layer,(SX+shake,SY+dy))
    dr=ImageDraw.Draw(im)
    # dynamic island
    cx=W//2; rr(dr,[cx-105,SY+dy+26,cx+105,SY+dy+72],23,fill=(0,0,0,255))
    dr.ellipse([cx+62,SY+dy+38,cx+82,SY+dy+58],fill=(30,42,70,255))
    # home bar
    rr(dr,[cx-90,SY+dy+SH-34,cx+90,SY+dy+SH-24],5,fill=(255,255,255,110))

def statusbar(dr,t="9:41"):
    txt(dr,(86,52),t,font(FB,30),WHITE)
    for i in range(4): rr(dr,[SW-190+i*17,58-i*7,SW-180+i*17,66],3,fill=WHITE+(255,))
    rr(dr,[SW-108,42,SW-48,66],8,outline=WHITE+(200,),width=3)
    rr(dr,[SW-103,47,SW-66,61],5,fill=WHITE+(255,))

def app_header(dr,title="PayGuard",sub=None):
    statusbar(dr)
    # logo mark
    rr(dr,[44,104,116,176],24,fill=BLUE+(255,))
    dr.polygon([(80,120),(98,128),(98,148),(80,164),(62,148),(62,128)],fill=(255,255,255,255))
    txt(dr,(80,141),"✓",font(FB,34),(59,110,255))
    txt(dr,(140,128),title,font(FX,44),WHITE,anchor="lm")
    if sub: txt(dr,(140,166),sub,font(FR,27),MUT,anchor="lm")
    # live dot
    dr.ellipse([SW-128,124,SW-106,146],fill=MINT+(255,))
    txt(dr,(SW-92,136),"LIVE",font(FB,26),MINT,anchor="lm")

def amount_card(dr,y=225,amount="₹500",label="AMOUNT TO PAY",merchant="Aroma Coffee · Bengaluru"):
    rr(dr,[44,y,SW-44,y+300],40,fill=CARD,outline=LINE,width=2)
    txt(dr,(SW//2,y+62),label,font(FB,25),DIM)
    txt(dr,(SW//2,y+150),amount,font(FX,104),WHITE)
    txt(dr,(SW//2,y+238),merchant,font(FR,30),MUT)

def method_row(dr,y=560,selected=True):
    rr(dr,[44,y,SW-44,y+128],34,fill=CARD,outline=(BLUE+(160,)) if selected else LINE,width=3 if selected else 2)
    rr(dr,[76,y+32,140,y+96],18,fill=(255,255,255,235))
    txt(dr,(108,y+65),"UPI",font(FX,27),(30,40,90))
    txt(dr,(168,y+46),"UPI",font(FB,36),WHITE,anchor="lm")
    txt(dr,(168,y+88),"anushka@okbank",font(FR,27),MUT,anchor="lm")
    dr.ellipse([SW-126,y+42,SW-82,y+86],outline=BLUE+(255,),width=4)
    if selected: dr.ellipse([SW-114,y+54,SW-94,y+74],fill=BLUE+(255,))

def pay_button(im,dr,y=760,label="Pay  ₹500",scale=1,btn=None,alpha=255):
    btn=btn or PAYBTN
    w,h=int(560*scale),int(btn.height*scale)
    b=btn.resize((w,h),Image.LANCZOS)
    if alpha<255: b.putalpha(b.getchannel('A').point(lambda v:int(v*alpha/255)))
    im.alpha_composite(b,((SW-w)//2,y))
    txt(dr,(SW//2,y+h//2),label,font(FB,42),(255,255,255,alpha))
    return y+h//2

def caption(im,main,sub,alpha):
    if alpha<=0: return
    dr=ImageDraw.Draw(im)
    a=int(255*alpha)
    txt(dr,(W//2,1792),main,font(FX,52),WHITE+(a,))
    if sub: txt(dr,(W//2,1858),sub,font(FR,32),MUT+(a,))

CAPTIONS=[
 (0,4.2,"Pay ₹500.","One tap."),
 (4.2,7.2,"App freezes.","Processing…"),
 (7.2,10.2,"Tap again.","Same request."),
 (10.2,13.6,"Duplicate blocked.","Charged exactly once."),
 (13.6,16.8,"Now, kill the server.","Mid-payment."),
 (16.8,20.6,"Server crashed.","Bank may have charged."),
 (20.6,24.2,"UNKNOWN.","Never marked FAILED."),
 (24.2,28.6,"Recovery checks the bank.","Same payment ID."),
 (28.6,31.2,"Recovered.","Charged exactly once."),
]

def frame(t):
    im=BG.convert('RGBA')
    # top brand
    dr=ImageDraw.Draw(im)
    top_a=ease(seg(t,0,0.8))
    txt(dr,(W//2,92),"PAYGUARD",font(FB,34),(190,205,255,int(255*top_a)))
    # phone entrance
    dy=int(lerp(260,0,ease(seg(t,0,1.1))))
    shake=0
    if 17.0<t<17.7: shake=int(10*math.sin((t-17)*55)*math.exp(-(t-17)*6))
    if 5.6<t<6.2: shake=int(3*math.sin((t-5.6)*70))  # freeze jitter
    phone_frame(im,dy,shake)
    sc=screen_layer(); s=ImageDraw.Draw(sc)

    if t<13.6:
        # ---- checkout ----
        app_header(s,sub="Secure checkout")
        amount_card(s)
        method_row(s,560)
        # idempotency chip
        rr(s,[44,724,SW-44,812],28,fill=(46,230,168,18),outline=(46,230,168,70),width=2)
        txt(s,(SW//2,768),"Idempotency-Key  ·  pg_9f31c2",font(FM,28),MINT)
        processing = 3.6<=t<10.4
        press1=seg(t,3.1,3.6); press2=seg(t,8.2,8.7)
        scale=1-0.035*math.sin(math.pi*clamp(press1)) if t<4.4 else 1-0.035*math.sin(math.pi*clamp(press2)) if t>7.6 else 1
        by=pay_button(sc,s,860,"Processing…" if processing else "Pay  ₹500",scale)
        if processing:
            # spinner inside button left
            spinner(s,SW//2-205,by,26,t,(255,255,255))
            # progress shimmer that stalls (freeze)
            p=ease(seg(t,3.7,5.4))*0.62
            rr(s,[120,1030,SW-120,1046],8,fill=(255,255,255,30))
            if p>0.02: rr(s,[120,1030,120+max(20,(SW-240)*p),1046],8,fill=AMBER+(255,) if t>5.6 else BLUE+(255,))
            txt(s,(SW//2,1105),"Do not close the app" if t<5.6 else "Still processing…",font(FR,29),AMBER if t>5.6 else MUT)
        else:
            txt(s,(SW//2,1045),"256-bit encrypted  ·  RBI compliant",font(FR,26),DIM)
        # order details fill
        rr(s,[44,1160,SW-44,1360],36,fill=CARD,outline=LINE,width=2)
        for j,(k,v) in enumerate([("Order","#AR-2841"),("Merchant","Aroma Coffee"),("You pay","₹500.00")]):
            yy2=1212+j*56
            txt(s,(84,yy2),k,font(FR,28),MUT,anchor="lm")
            txt(s,(SW-84,yy2),v,font(FB,29),WHITE,anchor="rm")
        # duplicate blocked sheet
        if t>=9.4:
            a=eio(seg(t,9.4,10.1)); sy=int(lerp(SH,SH-560,a))
            sh=Image.new('RGBA',(SW,SH),(0,0,0,0)); sd=ImageDraw.Draw(sh)
            sd.rectangle([0,0,SW,SH],fill=(4,6,16,int(150*a)))
            sc.alpha_composite(sh)
            rr(s,[28,sy,SW-28,sy+560],48,fill=(20,27,48,255),outline=LINE,width=2)
            rr(s,[SW//2-46,sy+26,SW//2+46,sy+38],6,fill=(255,255,255,70))
            check(s,SW//2,sy+140,62,MINT,ease(seg(t,10.0,10.7)))
            txt(s,(SW//2,sy+248),"Duplicate blocked",font(FX,52),WHITE)
            txt(s,(SW//2,sy+308),"Same Idempotency-Key received again.",font(FR,30),MUT)
            rr(s,[84,sy+356,SW-84,sy+470],30,fill=CARD,outline=LINE,width=2)
            txt(s,(116,sy+413),"Charged",font(FR,30),MUT,anchor="lm")
            txt(s,(SW-116,sy+413),"₹500  ×  1",font(FX,42),MINT,anchor="rm")
        paste_screen(im,sc,dy,shake)
        # finger taps (screen coords -> canvas)
        def tap(cx,cy,t0):
            # approach then press
            ap=eio(seg(t,t0-0.9,t0)); pr=seg(t,t0,t0+0.45)
            fx=lerp(cx+190,cx,ap); fy=lerp(cy+260,cy,ap)
            alpha=int(255*seg(t,t0-0.9,t0-0.55)*(1-seg(t,t0+0.55,t0+0.95)))
            if alpha>0: finger(im,SX+fx,SY+dy+fy,pr,alpha)
        if t<5: tap(SW//2,916,3.35)
        elif 7<t<10.2: tap(SW//2,916,8.45)

    elif t<31.2:
        # ---- kill server / unknown / recovery ----
        app_header(s,sub="Payment reliability")
        if t<16.8:
            amount_card(s,amount="₹500",label="NEW PAYMENT",merchant="Aroma Coffee · Bengaluru")
            rr(s,[44,560,SW-44,700],34,fill=(255,92,108,16),outline=(255,92,108,80),width=2)
            txt(s,(SW//2,605),"CHAOS TEST",font(FB,26),RED)
            txt(s,(SW//2,655),"Crash the server mid-payment",font(FR,30),MUT)
            press=seg(t,15.3,15.8); scale=1-0.035*math.sin(math.pi*clamp(press))
            pay_button(sc,s,760,"Kill server",scale,btn=KILLBTN)
            txt(s,(SW//2,940),"Watch it recover. No double charge.",font(FR,29),DIM)
            rr(s,[44,1010,SW-44,1210],36,fill=CARD,outline=LINE,width=2)
            for j,(k,v) in enumerate([("Server","payguard-api-1"),("Bank","FakeBank · live"),("Ledger","Balanced")]):
                yy2=1062+j*56
                txt(s,(84,yy2),k,font(FR,28),MUT,anchor="lm")
                txt(s,(SW-84,yy2),v,font(FB,29),MINT if v=="Balanced" else WHITE,anchor="rm")
            paste_screen(im,sc,dy,shake)
            ap=eio(seg(t,14.4,15.3)); pr=seg(t,15.3,15.75)
            alpha=int(255*seg(t,14.4,14.8)*(1-seg(t,15.85,16.25)))
            if alpha>0: finger(im,SX+lerp(SW//2+190,SW//2,ap),SY+dy+lerp(1072,812,ap),pr,alpha)
        elif t<20.6:
            # crashed
            a=ease(seg(t,16.8,17.4))
            rr(s,[44,240,SW-44,640],44,fill=(255,92,108,18),outline=(255,92,108,90),width=2)
            s.polygon([(SW//2,300),(SW//2+62,410),(SW//2-62,410)],outline=RED+(255,),width=8)
            txt(s,(SW//2,378),"!",font(FX,64),RED)
            txt(s,(SW//2,478),"Connection lost",font(FX,54),WHITE)
            txt(s,(SW//2,545),"Server crashed after the bank charge.",font(FR,30),MUT)
            # flow nodes
            nodes=[("Shop app",MINT),("PayGuard",RED),("Bank",AMBER)]
            for i,(n,c) in enumerate(nodes):
                cx=140+i*218; cy=800
                dr_=s
                dr_.ellipse([cx-58,cy-58,cx+58,cy+58],fill=c+(255,) if i!=1 else (60,24,34,255),outline=c+(255,),width=4)
                txt(s,(cx,cy),"₹",font(FX,46),(8,20,18)) if i==2 else (s.line([cx-20,cy-20,cx+20,cy+20],fill=WHITE+(255,),width=9),s.line([cx+20,cy-20,cx-20,cy+20],fill=WHITE+(255,),width=9)) if i==1 else check(s,cx,cy,34,MINT,1)
                txt(s,(cx,cy+104),n,font(FB,29),WHITE)
                if i<2:
                    x1,x2=cx+66,cx+152
                    for x in range(x1,x2,18): s.line([x,cy,x+10,cy],fill=(255,255,255,90),width=5)
            txt(s,(SW//2,1015),"Did the bank take the money?",font(FB,36),AMBER)
            txt(s,(SW//2,1072),"We don't know yet.",font(FR,30),MUT)
            paste_screen(im,sc,dy,shake)
        elif t<24.2:
            a=ease(seg(t,20.6,21.2))
            rr(s,[44,250,SW-44,760],44,fill=(255,183,77,16),outline=(255,183,77,90),width=2)
            # pulsing amber ring
            pr=78+10*math.sin(t*4)
            s.ellipse([SW//2-pr,430-pr,SW//2+pr,430+pr],outline=AMBER+(255,),width=7)
            txt(s,(SW//2,430),"?",font(FX,92),AMBER)
            txt(s,(SW//2,580),"UNKNOWN",font(FX,64),AMBER)
            txt(s,(SW//2,655),"Not FAILED. The bank may have charged.",font(FR,30),MUT)
            rows=[("Payment ID","pay_7K2X9"),("Amount","₹500"),("Status","UNKNOWN")]
            y=830
            for k,v in rows:
                rr(s,[44,y,SW-44,y+104],28,fill=CARD,outline=LINE,width=2)
                txt(s,(84,y+52),k,font(FR,30),MUT,anchor="lm")
                txt(s,(SW-84,y+52),v,font(FB,32),AMBER if v=="UNKNOWN" else WHITE,anchor="rm")
                y+=128
            paste_screen(im,sc,dy,shake)
        elif t<28.6:
            txt(s,(SW//2,285),"Recovering",font(FX,58),WHITE)
            txt(s,(SW//2,350),"Asking the bank, same payment ID.",font(FR,30),MUT)
            spinner(s,SW//2,500,58,t,BLUE)
            steps=[("Found stuck payment","pay_7K2X9",24.6),("Asked bank","same ID, no new charge",25.6),
                   ("Bank confirmed","₹500 charged once",26.6),("Ledger balanced","debit = credit",27.5)]
            y=650
            for title,sub,t0 in steps:
                done=t>=t0+0.5; active=t0<=t<t0+0.5
                a=ease(seg(t,t0,t0+0.4))
                if a<=0: y+=150; continue
                rr(s,[44,y,SW-44,y+126],32,fill=CARD,outline=(MINT+(120,)) if done else LINE,width=2)
                if done: check(s,112,y+63,32,MINT,1)
                elif active: spinner(s,112,y+63,26,t,BLUE)
                txt(s,(172,y+44),title,font(FB,34),WHITE,anchor="lm")
                txt(s,(172,y+88),sub,font(FR,27),MUT,anchor="lm")
                y+=150
            paste_screen(im,sc,dy,shake)
        else:
            a=ease(seg(t,28.6,29.3))
            # success rings
            for i in range(3):
                r=110+i*54+8*math.sin(t*3-i)
                s.ellipse([SW//2-r,470-r,SW//2+r,470+r],outline=MINT+(int(70-18*i),),width=3)
            check(s,SW//2,470,92,MINT,ease(seg(t,28.8,29.6)))
            txt(s,(SW//2,665),"Payment successful",font(FX,56),WHITE)
            txt(s,(SW//2,730),"Recovered after crash.",font(FR,31),MUT)
            rr(s,[44,810,SW-44,960],36,fill=CARD,outline=LINE,width=2)
            txt(s,(84,885),"Charged",font(FR,31),MUT,anchor="lm")
            txt(s,(SW-84,885),"₹500  ×  1",font(FX,46),MINT,anchor="rm")
            rr(s,[44,990,SW-44,1090],30,fill=(46,230,168,18),outline=(46,230,168,70),width=2)
            txt(s,(SW//2,1040),"Double charges:  0",font(FB,34),MINT)
            paste_screen(im,sc,dy,shake)

    else:
        # ---- chaos proof + end card inside phone ----
        if t<36.2:
            app_header(s,sub="Chaos test")
            p=eio(seg(t,31.4,34.6)); n=int(20000*p)
            txt(s,(SW//2,330),"PAYMENTS TESTED",font(FB,27),DIM)
            txt(s,(SW//2,455),f"{n:,}",font(FX,118),WHITE)
            # progress ring-ish bar
            rr(s,[84,560,SW-84,584],12,fill=(255,255,255,28))
            if p>0.02: rr(s,[84,560,84+max(26,(SW-168)*p),584],12,fill=MINT+(255,))
            txt(s,(SW//2,690),"DOUBLE CHARGES",font(FB,27),DIM)
            txt(s,(SW//2,815),"0",font(FX,150),MINT)
            stats=[("Duplicates","20%"),("Crash after charge","5%"),("Tests","9 / 9"),("Ledger","Balanced")]
            for i,(k,v) in enumerate(stats):
                x=44+(i%2)*((SW-88)//2+14); y=960+(i//2)*170; w=(SW-88)//2-7
                rr(s,[x,y,x+w,y+146],32,fill=CARD,outline=LINE,width=2)
                txt(s,(x+w//2,y+48),v,font(FX,42),WHITE)
                txt(s,(x+w//2,y+104),k,font(FR,25),MUT)
            paste_screen(im,sc,dy,shake)
            caption(im,"20,000 payments.","Zero double charges.",ease(seg(t,34.4,35.0))*(1-seg(t,35.9,36.2)))
            return im.convert('RGB')
        else:
            a=ease(seg(t,36.2,37.0))
            # logo
            rr(s,[SW//2-62,300,SW//2+62,424],34,fill=BLUE+(255,))
            s.polygon([(SW//2,326),(SW//2+34,340),(SW//2+34,376),(SW//2,404),(SW//2-34,376),(SW//2-34,340)],fill=(255,255,255,255))
            txt(s,(SW//2,366),"✓",font(FB,52),(59,110,255))
            txt(s,(SW//2,520),"PayGuard",font(FX,78),WHITE)
            txt(s,(SW//2,600),"Pay once. Never twice.",font(FR,36),MUT)
            txt(s,(SW//2,760),"Anushka Talari",font(FX,50),WHITE)
            txt(s,(SW//2,822),"Software Developer · AI/ML Engineer",font(FR,29),MUT)
            # stack chips
            for row,y in [(["Java","Spring Boot","Postgres"],900),(["Redis","Kafka"],982)]:
                widths=[s.textlength(c,font=font(FB,27))+52 for c in row]
                total=sum(widths)+16*(len(row)-1); x=(SW-total)//2
                for c,w in zip(row,widths):
                    rr(s,[x,y,x+w,y+64],32,fill=CARD,outline=LINE,width=2)
                    txt(s,(x+w/2,y+33),c,font(FB,27),WHITE); x+=w+16
            rr(s,[84,1090,SW-84,1206],34,fill=(255,255,255,16),outline=LINE,width=2)
            txt(s,(SW//2,1148),"github.com/TalariAnushka/payguard",font(FM,29),WHITE)
            paste_screen(im,sc,dy,shake)
            return im.convert('RGB')

    # captions
    for a,b,main,sub in CAPTIONS:
        if a<=t<b:
            alpha=ease(seg(t,a,a+0.35))*(1-seg(t,b-0.3,b))
            caption(im,main,sub,alpha); break
    return im.convert('RGB')

def main():
    mp4=os.path.join(OUT,"payguard-demo-v2.mp4")
    cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
         "-r",str(FPS),"-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",
         "-crf","18","-preset","medium","-movflags","+faststart",mp4]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    thumbs={}
    for i in range(FPS*DUR):
        t=i/FPS; fr=frame(t)
        proc.stdin.write(fr.tobytes())
        for tt in [1.5,3.4,6.0,8.6,11.5,15.6,18.5,22.5,26.5,30.0,35.2,38.5]:
            if abs(t-tt)<1/(2*FPS): thumbs[tt]=fr.copy()
    proc.stdin.close(); proc.wait()
    # contact sheet for verification
    cols=4; tw,th=360,640
    sheet=Image.new('RGB',(cols*tw,3*th),(10,10,16))
    for idx,tt in enumerate(sorted(thumbs)):
        sheet.paste(thumbs[tt].resize((tw,th),Image.LANCZOS),((idx%cols)*tw,(idx//cols)*th))
    sheet.save("/tmp/payguard-v2-contact.png")
    thumbs[35.2].save(os.path.join(OUT,"thumbnail-v2.png"))
    # GIF 540x960, 12fps
    gif=os.path.join(OUT,"payguard-demo-v2.gif")
    subprocess.run(["ffmpeg","-y","-i",mp4,"-vf",
        "fps=12,scale=540:960:flags=lanczos,split[a][b];[a]palettegen=max_colors=160[p];[b][p]paletteuse=dither=bayer",
        gif],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    print(mp4,gif)

if __name__=="__main__":
    main()
