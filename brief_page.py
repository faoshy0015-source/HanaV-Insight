"""One A4 page, rendered locally with the deployment's Korean fonts."""
from io import BytesIO
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont


@lru_cache(maxsize=64)
def font(size,bold):
    for path,index in [
        ("/usr/share/fonts/truetype/nanum/NanumGothic"+("Bold" if bold else "")+".ttf",0),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-"+("Bold" if bold else "Regular")+".ttc",1)]:
        if Path(path).exists():
            return ImageFont.truetype(path,size,index=index)
    raise OSError("Korean fonts required")


def render(d,lines):
    im=Image.new("RGB",(1240,1754),"white")
    canvas=ImageDraw.Draw(im)
    ink="#102F42";muted="#476375";accent="#98400E";red="#B73339";blue="#1D5FA8"
    def color(v):
        return red if v>0 else blue if v<0 else muted
    def box(x,y,w,h,bg,r=16):
        canvas.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=bg)
    def label(x,y,s,size=27,c=ink,b=True,align="l",width=1120):
        f=font(size,b)
        while f.getlength(s)>width and size>17:
            size-=1
            f=font(size,b)
        if f.getlength(s)>width:
            raise ValueError("표시 문구를 줄여 주세요.")
        canvas.text((x,y),s,font=f,fill=c,anchor=align+"m")
    def para(y,s,width=1110,x=62,rows=3):
        for size in range(29,22,-1):
            f=font(size,False)
            out=[""]
            for word in s.split():
                if f.getlength(word)>width:
                    raise ValueError("긴 단어를 나눠 주세요.")
                line=(out[-1]+" "+word).strip()
                if f.getlength(line)>width:
                    out.append(word)
                else:
                    out[-1]=line
            if len(out)<=rows:
                for j,line in enumerate(out):
                    label(x,y+j*41,line,size,ink,False,width=width)
                return
        raise ValueError("문장을 줄여 주세요.")
    def section(y,num,name):
        label(60,y,num,24,accent)
        label(110,y,name,32)
    box(0,0,1240,233,ink,0)
    box(60,46,10,28,"#FFAC72",1)
    label(88,60,"MARKET INSIGHT     /     Market Letter",26,"#FFCA9E")
    label(1180,60,d["stamp"]+"  KST  ·  "+d.get("time_label","조회"),23,"white",True,"r")
    label(58,150,lines[0],51,"white",width=1120)
    for j,(name,v,p,t) in enumerate(d["indices"]):
        x=60+570*j
        box(x,262,550,130,"#F0F5F7")
        label(x+24,296,name,24,muted)
        label(x+524,296,t,22,muted,False,"r")
        label(x+24,351,v,38,width=311)
        label(x+524,351,f"{p:+.2f}%",36,color(p),True,"r")
    n=sum(d["breadth"])
    x=60
    for j,(s,v,c) in enumerate(zip(["상승","보합","하락"],d["breadth"],[red,muted,blue])):
        w=round(1120*v/n)
        if w: box(x,432,w,14,c,0)
        x+=w
        label(60+560*j,483,f"{s}  {v:,}",25,c,True,["l","m","r"][j])
    section(558,"01","시장 흐름")
    label(1180,558,f"집계  {n:,}종목",23,muted,False,"r")
    para(615,lines[1])
    section(773,"02",d["theme_label"])
    for j,(name,v) in enumerate(d["themes"][:8]):
        x=60+284*(j%4);y=818+120*(j//4)
        bg=("#B73339" if v>=2 else "#1D5FA8") if abs(v)>=2 else (
            "#FDEBE8" if v>0 else "#E5F0FC" if v<0 else "#EFF3F5")
        box(x,y,268,108,bg)
        label(x+134,y+31,name,24,"white" if abs(v)>=2 else ink,True,"m",248)
        label(x+134,y+76,f"{v:+.2f}%",32,"white" if abs(v)>=2 else color(v),True,"m")
    if not d["themes"]:
        label(60,910,"테마별 집계 자료가 부족합니다.",25,muted)
    label(60,1094,d["stock_label"],25,accent)
    for j,(name,v) in enumerate(d["stocks"][:6]):
        x=60+382*(j%3);y=1141+43*(j//3)
        label(x,y,name,24,ink,True,"l",205)
        label(x+345,y,f"{v:+.2f}%",24,color(v),True,"r")
    para(1246,lines[2])
    box(60,1385,1120,199,"#FFF0E3")
    label(91,1425,"03    다음 관전 포인트",29,accent)
    para(1481,lines[3],1050,91)
    label(60,1630,"자료   "+d["source"],21,muted)
    label(60,1670,d["note"],21,muted,False)
    label(60,1710,"정보 제공용 자료입니다. 시세는 지연될 수 있으며, 특정 종목의 매매를 권유하지 않습니다.",21,muted,False)
    png=BytesIO();pdf=BytesIO()
    im.save(png,"PNG")
    im.save(pdf,"PDF",resolution=150,quality=95)
    return png.getvalue(),pdf.getvalue()
