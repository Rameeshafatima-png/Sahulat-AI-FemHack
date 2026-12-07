from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]/'docs'/'Sahulat_AI_FemHack_Presentation.pptx'
prs=Presentation(); prs.slide_width= Inches(13.333); prs.slide_height= Inches(7.5)
BG=RGBColor(8,17,15); PANEL=RGBColor(17,31,25); GREEN=RGBColor(184,243,106); MINT=RGBColor(125,224,176); WHITE=RGBColor(237,246,240); MUTED=RGBColor(151,174,160); LINE=RGBColor(43,66,51)

def shape(slide,x,y,w,h,fill=PANEL,line=None,radius=True):
    s=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb=fill; s.line.color.rgb=line or fill
    return s

def text(slide,x,y,w,h,txt,size=16,color=WHITE,bold=False,font='Aptos',align=None):
    box=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)); tf=box.text_frame; tf.clear(); tf.word_wrap=True
    p=tf.paragraphs[0]; p.text=txt; p.font.name=font; p.font.size=Pt(size); p.font.bold=bold; p.font.color.rgb=color
    if align is not None: p.alignment=align
    return box

def base(kicker,title,sub=None):
    s=prs.slides.add_slide(prs.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb=BG
    # small top line and brand
    shape(s,.55,.42,.42,.42,GREEN,GREEN); text(s,.62,.455,.28,.25,'S',16,BG,True)
    text(s,1.08,.44,3,.25,'SAHULAT AI',12,WHITE,True)
    text(s,10.2,.48,2.5,.2,'FEMHACK 2026  /  AI&DS',8,MUTED,True,align=PP_ALIGN.RIGHT)
    text(s,.7,1.18,11.8,.25,kicker.upper(),9,GREEN,True)
    text(s,.7,1.52,12,.65,title,29,WHITE,True,'Aptos Display')
    if sub: text(s,.72,2.2,11.8,.42,sub,12,MUTED)
    # footer
    text(s,.7,7.13,8,.18,'SAYLANI IT × SAHULAT  •  SYNTHETIC DATA PROTOTYPE',7,MUTED)
    text(s,12.1,7.1,.5,.2,f'{len(prs.slides):02d}',8,GREEN,True,align=PP_ALIGN.RIGHT)
    return s

def bullet_card(slide,x,y,w,h,heading,items):
    shape(slide,x,y,w,h); text(slide,x+.22,y+.2,w-.44,.32,heading,14,GREEN,True)
    yy=y+.68
    for item in items:
        text(slide,x+.25,yy,.2,.25,'•',13,GREEN,True)
        text(slide,x+.5,yy,w-.75,.48,item,10,WHITE)
        yy+=.56

# 1
s=base('FINAL-YEAR BUILD  /  OPTION 04','Everyday services. One intelligent concierge.','A multi-agent Sahulat assistant for home services, health appointments, policy support and safe payment requests.')
shape(s,.72,3.05,7.0,2.65,RGBColor(17,37,27),LINE)
text(s,1.05,3.45,6.2,.75,'SAHULAT',38,GREEN,True,'Aptos Display')
text(s,1.08,4.25,5.9,.55,'AI',28,WHITE,True,'Aptos Display')
text(s,1.08,5.0,5.9,.4,'YOUR EVERYDAY SERVICES, IN ONE CONVERSATION',10,MUTED,True)
shape(s,8.15,3.05,4.35,2.65,PANEL,LINE)
text(s,8.5,3.42,3.6,.3,'THE PRODUCT',10,GREEN,True)
text(s,8.5,3.92,3.5,1.35,'Discover  •  Book\nUnderstand  •  Track',20,WHITE,True)
text(s,8.5,5.3,3.4,.2,'Karachi · PKR · English / Roman Urdu',9,MUTED)

#2
s=base('01  /  THE PROBLEM','Everyday services are fragmented.','A household often switches between providers, booking flows, support channels and payment steps.')
bullet_card(s,.75,3.0,3.8,2.8,'CUSTOMER PAIN POINTS',['Finding a trusted local provider','Knowing real availability and pricing','Understanding cancellations and refunds','Keeping booking and payment history together'])
bullet_card(s,4.78,3.0,3.8,2.8,'OUR AUDIENCE',['Karachi households','Home service customers','People seeking health appointments','English, Urdu and Roman Urdu users'])
bullet_card(s,8.8,3.0,3.8,2.8,'PRODUCT PROMISE',['One conversation across services','Grounded answers from Sahulat policies','Explicit confirmation before actions','A persistent record of what happened'])

#3
s=base('02  /  SOLUTION','A concierge with specialist handoffs.','The orchestrator routes requests to domain specialists and safety-aware tools.')
items=[('01','ORCHESTRATOR','Intent routing & session context'),('02','HOME SERVICES','Provider search, availability, booking'),('03','HEALTH','Doctor & wellness appointments'),('04','POLICY & SUPPORT','FAQ retrieval and escalation guidance'),('05','WALLET SAFETY','Simulated charge + spending cap')]
for i,(n,h,d) in enumerate(items):
    y=2.9+i*.68; shape(s,.9,y,11.5,.53,PANEL,LINE); text(s,1.15,y+.1,.45,.25,n,10,GREEN,True); text(s,1.8,y+.09,2.6,.25,h,11,WHITE,True); text(s,5.0,y+.09,6.8,.25,d,10,MUTED)

#4
s=base('03  /  DATA & TECHNOLOGY','Built on the supplied synthetic Sahulat data pack.','The app reads provider, service and slot records instead of inventing provider availability.')
metrics=[('1,200','CUSTOMERS'),('180','PROVIDERS'),('17','SERVICES'),('3,166','AVAILABILITY SLOTS'),('8,073','BOOKINGS'),('5,088','PAYMENTS')]
for i,(v,l) in enumerate(metrics):
    x=.85+(i%3)*4.1; y=2.95+(i//3)*1.35; shape(s,x,y,3.7,1.05,PANEL,LINE); text(s,x+.22,y+.16,3.2,.42,v,25,GREEN,True); text(s,x+.24,y+.68,3.1,.2,l,8,MUTED,True)
text(s,.9,5.9,11.4,.35,'FastAPI  ·  LangGraph routing  ·  SQLite  ·  Responsive web UI  ·  Python / pytest',11,WHITE,True)

#5
s=base('04  /  SAFETY BY DESIGN','Actions are staged. The user stays in control.','A booking, cancellation or simulated wallet charge is never committed by a single ambiguous message.')
steps=[('REQUEST','User describes a need'),('CHECK','Agent verifies source data'),('REVIEW','Details and price range shown'),('CONFIRM','User sends explicit CONFIRM'),('COMMIT','SQLite record is created')]
for i,(h,d) in enumerate(steps):
    x=.72+i*2.52; shape(s,x,3.35,2.22,1.55,PANEL,LINE); text(s,x+.16,3.62,1.9,.25,h,11,GREEN,True,align=PP_ALIGN.CENTER); text(s,x+.16,4.05,1.9,.48,d,9,WHITE,False,align=PP_ALIGN.CENTER)
    if i<4: text(s,x+2.24,3.88,.28,.3,'→',17,GREEN,True,align=PP_ALIGN.CENTER)
shape(s,1.0,5.45,11.3,.62,RGBColor(26,43,30),LINE); text(s,1.25,5.64,10.8,.2,'PKR 10,000 session spend limit  •  No real payments  •  PII-free trace summaries  •  Unsafe request refusal',10,MINT,True,align=PP_ALIGN.CENTER)

#6
s=base('05  /  PRODUCT EXPERIENCE','A polished workspace for the full journey.','Overview, concierge, guided booking, provider directory, bookings, wallet simulation and transparent agent activity. Dark and light themes.')
for i,(h,d) in enumerate([('OVERVIEW','Service snapshot & quick actions'),('AI CONCIERGE','Multi-turn specialist conversation'),('PROVIDERS','Dataset-backed local directory'),('BOOKINGS','Persistent booking history'),('WALLET','Session spend & simulated charges'),('TRACES','Agent steps & tool-call summaries')]):
    x=.8+(i%3)*4.12; y=2.95+(i//3)*1.48; shape(s,x,y,3.7,1.15,PANEL,LINE); text(s,x+.2,y+.2,3.2,.25,h,10,GREEN,True); text(s,x+.2,y+.6,3.2,.3,d,9,WHITE)

#7
s=base('06  /  EVALUATION','Twenty automated checks. All observed passes.','Ten required core scenarios plus eight additional regression and privacy checks.')
shape(s,.85,3.0,3.4,2.25,RGBColor(20,42,28),LINE); text(s,1.15,3.3,2.8,.75,'20 / 20',34,GREEN,True); text(s,1.18,4.18,2.8,.3,'100% PASS RATE',11,WHITE,True); text(s,1.18,4.62,2.8,.2,'10 core + 10 regression',8,MUTED)
bullet_card(s,4.65,3.0,7.8,2.25,'SCENARIOS COVERED',['Policy grounding and payment-failure guidance','Missing information and real availability lookup','Booking/payment confirmation and SQLite persistence','Unsafe request refusal and session spending limit'])
text(s,.9,5.75,11.5,.35,'Results are for the automated test suite; they do not prove production readiness or real-world service reliability.',9,MUTED)

#8
s=base('07  /  IMPACT & NEXT STEPS','One conversation. A safer service journey.','Sahulat AI demonstrates how multi-agent coordination can simplify everyday service access.')
bullet_card(s,.8,2.95,5.7,2.75,'WHAT WORKS TODAY',['Dedicated tool-using specialist agents','Dataset-backed provider and live slot lookup','Grounded policy retrieval','Confirmation gates, spend cap and SQLite history','Visible traces and 18 automated checks'])
bullet_card(s,6.8,2.95,5.7,2.75,'NEXT ITERATIONS',['Real LLM language understanding with guarded tool calls','Human support handoff and provider notifications','Production payment provider integration','Expanded availability and service coverage','Deployment, monitoring and accessibility review'])
text(s,.9,6.05,11.5,.35,'Thank you  ·  FemHack 2026  ·  Saylani IT × Sahulat',14,GREEN,True)

prs.save(OUT)
print(OUT)
