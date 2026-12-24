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
    section(750,"02","시장 배경과 영향")
    macro=d.get("macro",[])
    if macro:
        label(1180,750,"전 거래일 대비 · 시각은 한국시간",21,muted,False,"r")
        width=1140//len(macro)
        for j,q in enumerate(macro):
            x=60+width*j
            box(x,789,width-20,145,"#F2F5F7")
            label(x+16,819,q["name"],23,ink)
            label(x+16,866,q["level"],30,ink,True,"l",width-48)
            label(x+16,908,q["delta"],21,color(q["change"]),True,"l",110)
            label(x+width-34,908,q["time"],18,muted,False,"r",117)
        para(968,lines[2],rows=4)
    else:
        para(812,lines[2],rows=4)
        label(60,1000,"해외 지표의 최신 시세가 확인되지 않아 국내 시세로만 비교했습니다.",23,muted,False)
    if d.get("themes"):
        label(60,1153,"테마별 중앙값",22,muted)
        for j,(name,v) in enumerate(d["themes"][:4]):
            x=237+239*j
            box(x,1128,224,54,"#FDEBE8" if v>0 else "#E5F0FC" if v<0 else "#EFF3F5",10)
            label(x+112,1155,f"{name}  {v:+.2f}%",22,color(v),True,"m",210)
    box(60,1210,1120,380,"#FFF0E3")
    label(91,1254,"03    오늘 남은 일정과 내일의 체크포인트",29,accent)
    label(1145,1254,"한국시간 기준",21,accent,True,"r")
    events=d.get("events",[])
    if events:
        for j,(clock,name,watch,origin) in enumerate(events[:3]):
            y=1314+j*46
            label(91,y,clock,23,accent,True,"l",192)
            label(298,y,name,24,ink,True,"l",326)
            label(648,y,watch,22,muted,False,"l",495)
    else:
        label(91,1340,"수집한 일정 중 남은 주요 발표가 없습니다. 추가 공지는 별도로 확인하세요." if not d.get("missing")
              else "일부 일정 조회가 지연되어 주요 발표 여부를 확인할 수 없습니다.",24,muted,False,width=1050)
    canvas.line((91,1445,1148,1445),fill="#EDCDB7",width=2)
    para(1478,lines[3],1050,91)
    sources=d["source"]+(" · Yahoo Finance" if macro else "")
    origins=list(dict.fromkeys(e[3] for e in events))
    if origins:
        sources+="   /   일정  "+", ".join(origins)
    if d.get("missing"):
        sources+="   /   조회 불가  "+", ".join(d["missing"])
    label(60,1625,"자료   "+sources,20,muted)
    label(60,1667,"마켓맵 자체 테마 중 거래대금 상위 8개 내 등락률 중앙값 상위 4개 · 일정 변경 및 시세 지연 가능",20,muted,False)
    label(60,1710,"정보 제공용 자료입니다. 시세는 지연될 수 있으며, 특정 종목의 매매를 권유하지 않습니다.",21,muted,False)
    png=BytesIO();pdf=BytesIO()
    im.save(png,"PNG")
    im.save(pdf,"PDF",resolution=150,quality=95)
    return png.getvalue(),pdf.getvalue()
