# SPDX-License-Identifier: MIT
"""Column-width vector drawings for the ACM two-column reading edition."""
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from experiment import example,BASE
import subprocess

C=HexColor
teal='#006E67'
rust='#B6512B'
ink='#182D3B'
muted='#536877'
line='#CFDADC'
faint='#E6EEEE'
for style,f in [('Reg','Regular'),('Bold','Bold')]:
    path=subprocess.check_output(['kpsewhich','OpenSans-'+f+'.ttf'],text=True).strip()
    pdfmetrics.registerFont(TTFont(style,path))

def start(name,h):
    global c
    out=BASE.parent/'figures-twocolumn'
    out.mkdir(exist_ok=True)
    c=canvas.Canvas(str(out/(name+'.pdf')),pagesize=(240,h),invariant=1)
    c.setTitle(name.capitalize())
def label(x,y,t,size=9,color=ink,side='l',bold=False):
    c.setFont('Bold' if bold else 'Reg',size)
    c.setFillColor(C(color))
    {'l':c.drawString,'r':c.drawRightString,'c':c.drawCentredString}[side](x,y,t)
def rect(x,y,w,h,color):
    c.setFillColor(C(color));c.rect(x,y,w,h,fill=1,stroke=0)
def stroke(x,y,X,Y,color=line,width=.4,dash=False):
    c.setStrokeColor(C(color));c.setLineWidth(width)
    c.setDash([2,2] if dash else [])
    c.line(x,y,X,Y);c.setDash([])
def curve(points,color,width=1.8):
    p=c.beginPath();p.moveTo(*points[0])
    for x,y in points[1:]:p.lineTo(x,y)
    c.setStrokeColor(C(color));c.setLineWidth(width);c.drawPath(p)
def point(x,y,color):
    c.setFillColor(C(color));c.setStrokeColor(C('#ffffff'));c.setLineWidth(.9)
    c.circle(x,y,1.9,fill=1,stroke=1)

start('frontier',116)
label(0,109,'A   Recovered work',7.6,ink,bold=True)
label(128,109,'B   Second launch',7.6,ink,bold=True)
label(0,98,'Expected service (s)',6.6,muted)
label(128,98,'First duration (s) at 1% risk',6.6,muted)
stroke(121,3,121,115,line,.5)
x=lambda t:15+48*t
y=lambda t:22+.655*t
for n in [0,25,50,75,100]:
    label(12,y(n)-2,str(n),6.3,muted,'r')
    stroke(15,y(n),x(2),y(n))
for n in [0,.5,1,1.5,2]:
    label(x(n),12,('%g'%n)+'%',6.15,muted,'c')
stroke(x(1),22,x(1),y(100),muted,.55,True)
eps=sorted([i/100 for i in range(201)]+[.5832,.868968])
for idx,col,txt in [(2,rust,'Count'),(0,teal,'Optimal')]:
    curve([(x(e),y(example(round(e/100,9))[idx])) for e in eps],col,1.25)
    v=example(.01)[idx];point(x(1),y(v),col)
    label(x(1)+2.4,y(v)+(4.1 if idx==0 else -10.4),txt+'  %.2f'%v,6.1,col,'l',True)
label(60,1.8,'Risk of delay over 60 s',6.5,muted,'c')
for i,(l,r,frac,desc) in enumerate([('24','26',1,'Launch'),('84','86',(example(.01)[4]-84)/2,'Stop above 84.036'),('169','171',1,'Launch')]):
    base=83-27*i
    label(128,base,l+' to '+r,6.55,ink,'l',True)
    label(239,base,desc,6.45,teal if frac==1 else rust,'r',True)
    rect(128,base-11,111,6.5,rust)
    rect(128,base-11,111*frac,6.5,teal)
label(128,1.8,'Each bar spans two seconds.',6.5,muted)
c.save()

start('timing',92)
label(0,84,'Same extra jobs',7.7,ink,'l',True)
label(239,84,'Time from first decision (s)',6.6,muted,'r')
x=lambda t:52+.9*t
for t in [0,80,100,160,200]:
    stroke(x(t),11,x(t),68,line,.45,True)
    label(x(t),2,str(t),6.25,muted,'c')
label(0,57,'Spare slot',6.95,ink,'l',True)
rect(x(0),53,x(80)-x(0)-.7,12,teal)
rect(x(80),53,x(200)-x(80),12,ink)
label(x(40),57,'Job 1',6.65,'#ffffff','c',True)
label(x(140),57,'Job 2',6.65,'#ffffff','c',True)
for ypos,t,desc,color in [(38,115,'Early rescue',teal),(19,190,'Late rescue',rust)]:
    label(0,ypos-2,desc,6.9,ink,'l',True)
    rect(x(0),ypos-4,x(100)-x(0),8,faint)
    rect(x(100),ypos-4,x(t)-x(100),8,color)
    point(x(t),ypos,color)
    if t==115:label(x(t)+4,ypos-2,'15 s delay',6.4,color,'l',True)
    else:label(x(t)-5,ypos-2,'90 s delay',6.4,'#ffffff','r',True)
stroke(x(100),11,x(100),68,teal,.65)
stroke(x(160),11,x(160),14,rust,.65,True)
stroke(x(160),24,x(160),68,rust,.65,True)
label(x(100),70,'Opening',6.4,teal,'c',True)
label(x(160),70,'Limit',6.4,rust,'c',True)
c.save()

# Adjacent points are equally spaced in log sample count.
import csv
from statistics import mean
with (BASE/'validation.csv').open(newline='') as src:
    rows=list(csv.DictReader(src))
sizes=[250,1000,4000,16000]
start('validation',116)
for offset,field,title,ticks,scale,ref,ref_label in [
    (0,'true_work','A   Mean service (s)',[0,10,20,30,40],1,27.24543,'Oracle'),
    (122,'true_risk','B   Mean long-delay risk',[0,.5,1,1.5,2],100,1,'Limit')]:
    label(offset+1,108,title,7.6,ink,'l',True)
    x=lambda i:offset+18+29*i
    y=lambda z:24+70*z/ticks[-1]
    for n in ticks:
        label(offset+15,y(n)-2,('%g'%n)+('%' if offset else ''),6.25,muted,'r')
        stroke(x(0),y(n),x(3)+4,y(n))
    stroke(x(0),y(ref),x(3)+4,y(ref),muted,.6,True)
    label(x(0)+1,y(ref)-7,ref_label,6.0,muted,'l',True)
    for i,n in enumerate(sizes):
        label(x(i),13,f'{n:,}',6.15,muted,'c')
    for method,col,caption in [('raw',rust,'Raw'),('certified',teal,'Certified')]:
        vals=[scale*mean(float(r[field]) for r in rows if r['method']==method and int(r['episodes'])==n) for n in sizes]
        curve([(x(i),y(v)) for i,v in enumerate(vals)],col,1.1)
        for i,v in enumerate(vals):point(x(i),y(v),col)
        a=0 if not offset else 1
        label(x(a)+2,y(vals[a])+(4 if method=='raw' else -9),caption,6.4,col,'l',True)
    label(offset+61,1.8,'Independent validation episodes',6.2,muted,'c')
stroke(119,3,119,115,line,.5)
c.save()
