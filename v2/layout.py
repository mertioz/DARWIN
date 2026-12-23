"""Vector figures and French typographic conventions for the lab report."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as Face
from fontTools.varLib.instancer import instantiateVariableFont
import io,re
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parents[1]
W,H=A4;M=46;B=W-2*M
INK='#122824';GREEN='#007665';JADE='#70E2B1';ORANGE='#B54E26';SUB='#435954';GREY='#647570'
BG='#ECF4F0';LINE='#CDDCD6';WHITE='#FFFFFF';PAPER='#FCFDFB';MINT='#C8F6D6'
def fonts():
    for alias,w in [('Body',470),('Strong',740),('Title',640),('Mono',None)]:
        face=Face(ROOT/'host/web'/('manrope.woff2' if w else 'mono.woff2'))
        if w:
            face=instantiateVariableFont(face,{'wght':w},inplace=True)
            for record in face['name'].names:
                if record.nameID in (1,4,6): record.string=('DarwinV2'+alias).encode(record.getEncoding())
        face.flavor=None
        buf=io.BytesIO();face.save(buf);buf.seek(0)
        fm.registerFont(TTFont(alias,buf))
    fm.registerFontFamily('Body',normal='Body',bold='Strong',italic='Body',boldItalic='Strong')
def clean(s):
    return str(s).replace('−','-').replace('’',"'").replace(' ',' ').replace('‑','-').replace('–','-').replace('…','...')
def fmt(x,n=0):
    return f'{x:,.{n}f}'.replace(',',' ').replace('.',',')
def pc(x,n=2):
    return fmt(x,n)+' %'
def delta(x,n=2):
    return ('+' if x>0 else '')+fmt(x,n)
def ci(q):
    return '['+' / '.join(delta(x) for x in q['ci'])+']'
def text_width(s,f,z): return fm.stringWidth(clean(s),f,z)
class Paper:
    def __init__(self,path,stamp):
        fonts()
        self.c=Canvas(str(path),pagesize=A4,pageCompression=1,invariant=1)
        self.c.setTitle('DARWIN V2 | Mesurer ce qui reste après le changement de tâche')
        self.c.setSubject('Recherche cumulative, transfert et conservation sur Raspberry Pi Pico 2 W')
        self.c.setAuthor('Laboratoire DARWIN')
        self.stamp=stamp;self.n=0;self.pages=[];self.y=0;self.missing=set()
    def line(self,x,y,x2,y2,tone=LINE,w=.6):
        self.c.setStrokeColor(HexColor(tone));self.c.setLineWidth(w);self.c.line(x,H-y,x2,H-y2)
    def rect(self,x,y,w,h,tone):
        self.c.setFillColor(HexColor(tone));self.c.rect(x,H-y-h,w,h,stroke=0,fill=1)
    def dot(self,x,y,r,tone):
        self.c.setFillColor(HexColor(tone));self.c.circle(x,H-y,r,stroke=0,fill=1)
    def t(self,x,y,s,z=10,f='Body',color=INK,align='left',limit=None):
        s=clean(s)
        if limit and text_width(s,f,z)>limit:z*=limit/text_width(s,f,z)
        if z<7:raise ValueError((self.n,'too small',s,z))
        width=text_width(s,f,z)
        left=x-(0 if align=='left' else width if align=='right' else width/2)
        assert left>=0 and left+width<W+1,(s,x,width)
        self.c.setFont(f,z);self.c.setFillColor(HexColor(color))
        self.c.drawString(left,H-y,s)
    def para(self,x,y,w,txt,sz=10.6,lead=15.8,tone=INK,paint=True):
        style=ParagraphStyle('p',fontName='Body',fontSize=sz,leading=lead,textColor=HexColor(tone),
                             spaceAfter=0,allowWidows=0,allowOrphans=0,splitLongWords=True)
        s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',escape(clean(txt)))
        p=Paragraph(s,style)
        _,h=p.wrap(w,H)
        if paint:p.drawOn(self.c,x,H-y-h)
        return h
    def p(self,s,size=10.7,gap=12,color=INK):
        self.y+=self.para(M,self.y,B,s,size,size*1.48,color)+gap
    def note(self,s):
        self.y+=4
        h=self.para(M+13,self.y,B-17,s,10.2,15.2,SUB)
        self.line(M,self.y,M,self.y+h,GREEN,2)
        self.y+=h+16
    def h(self,s):
        self.y+=6
        self.t(M,self.y+12,s,13.7,'Strong',INK,limit=B)
        self.y+=23
    def small(self,s):self.p(s,9.3,12,SUB)
    def code(self,s):
        for line in s.splitlines():
            self.t(M,self.y+10,line,9.0,'Mono',GREEN,limit=B);self.y+=15
        self.y+=8
    def new(self,title,sect,intro):
        if self.n:self.finish()
        self.n+=1;self.title=title
        self.c.bookmarkPage('p'+str(self.n)); self.c.addOutlineEntry(clean(title),'p'+str(self.n),level=0)
        self.rect(0,0,W,H,PAPER)
        self.t(M,36,'DARWIN  /  V2',9.4,'Strong')
        self.t(M+91,36,sect.upper(),8.2,'Mono',GREEN,limit=305)
        self.t(W-M,36,'RP2350     2.0.0',8,'Mono',SUB,'right')
        self.line(M,49,W-M,49,INK,1)
        self.t(M-1,93,title,24.3,'Strong',INK,limit=B)
        self.y=111;self.p(intro,11.8,18,SUB)
    def finish(self):
        if self.n!=1:
            self.line(M,789,W-M,789,LINE,.9)
            self.t(M,807,'Expérience du 17 décembre 2026     /     Mesures à '+self.stamp+'     /     Paris',8.4,'Body',GREY)
            self.t(W-M,807,f'{self.n:02}',9.7,'Mono',INK,'right')
        self.pages.append((self.n,round(self.y),self.title))
        if self.y>782:print('OVERFLOW',self.pages[-1])
        self.c.showPage()
    def save(self):
        self.finish();self.c.save()
        print([(i,y) for i,y,s in self.pages])
        assert all(y<=782 for i,y,s in self.pages)
    def table(self,heads,rows,widths,numeric=(),size=9.4,pad=6,emph=()):
        sizes=[B*x/sum(widths) for x in widths];y=self.y+3
        self.line(M,y,W-M,y,INK,.8)
        for i,row in enumerate([heads]+list(rows)):
            assert len(row)==len(sizes)
            face='Strong' if not i or i-1 in emph else 'Body'
            h=max([size*1.35]+[self.para(0,0,sizes[k]-10,str(v),size,size*1.35,paint=False) for k,v in enumerate(row) if k not in numeric])+2*pad
            if i-1 in emph:self.rect(M,y,B,h,BG)
            x=M
            for j,obj in enumerate(row):
                s=clean(obj);tone=INK if i==0 else GREEN if i-1 in emph else SUB
                if j in numeric:
                    self.t(x+sizes[j]-5,y+pad+size,s,size-.3,('Mono' if i else 'Strong'),tone,'right',sizes[j]-9)
                elif face=='Strong' and text_width(s,face,size)<=sizes[j]-9:
                    self.t(x+4,y+size+pad,s,size,face,tone)
                else:self.para(x+4,y+pad,sizes[j]-10,s,size,size*1.35,tone)
                x+=sizes[j]
            y+=h;self.line(M,y,W-M,y,LINE if i else GREY,.55)
        self.y=y+14
    def stats(self,items):
        w=B/len(items);y=self.y
        self.line(M,y,W-M,y,GREEN,1)
        for i,(label,n) in enumerate(items):
            x=M+i*w
            self.t(x,y+30,n,22.2,'Title',GREEN if not i else INK,limit=w-10)
            self.t(x,y+49,label,9.2,'Body',SUB,limit=w-9)
        self.line(M,y+62,W-M,y+62)
        self.y+=79
    def bars(self,items,caption,top=100,unit=' %',width=131):
        y=self.y+2
        self.t(M,y+9,caption,9.3,'Strong')
        x=M+width;bar=B-width-58
        for i,(label,n,color) in enumerate(items):
            yy=y+23+25*i
            self.t(M,yy+9,label,9.3,'Body',SUB,limit=width-5)
            self.rect(x,yy,bar,10,BG)
            self.rect(x,yy,bar*n/top,10,color)
            self.t(W-M,yy+9,fmt(n,2)+unit,9.0,'Mono',color,'right')
        self.y=y+30+25*len(items)
    def plot(self,curves,labels,ticks,title,low,high,h=140,typ='%',where=None):
        y=self.y+14
        self.t(M,y,title,10.2,'Strong')
        y+=23
        x=M+34;w=B-48
        for k in range(5):
            n=low+(high-low)*k/4; yy=y+h-h*k/4
            self.line(x,yy,x+w,yy)
            self.t(x-6,yy+3,fmt(n,1 if (n*10)%10 else 0)+typ,8,'Mono',GREY,'right')
        for data,color in curves:
            pts=[(x+w*i/(len(data)-1),y+h*(high-v)/(high-low)) for i,v in enumerate(data)]
            assert all(low<=v<=high for v in data)
            for a,b in zip(pts,pts[1:]):self.line(*a,*b,color,1.8)
            for a,b in pts:self.dot(a,b,1.7 if len(data)>12 else 2.7,color)
        for i,v in enumerate(ticks):
            if v!='':self.t(x+w*i/(len(ticks)-1),y+h+16,str(v),8.1,'Mono',SUB,'center')
        y+=h+35;x=M
        for i,title in enumerate(labels):
            self.dot(x+3,y-3,3,curves[i][1]);self.t(x+12,y,title,9.1,'Body',SUB)
            x+=text_width(title,'Body',9.1)+35
        self.y=y+18
    def link(self,name,url,detail):
        w=text_width(name,'Strong',10.8)
        self.t(M,self.y+11,name,10.8,'Strong',GREEN,limit=B)
        self.c.linkURL(url,(M,H-self.y-15,M+min(w,B),H-self.y+2),relative=0,thickness=0)
        self.y+=17
        self.p(detail,9.9,12,SUB)
