# Builds full_edl.json (cuts, subtitles from word timings, titles) and vo_plan.json for the mixer.
import json, textwrap
K='assets/clips/'; O='out/'; P='out/ph/'
def C(src,a,b,grad=True): return {'src':src,'in':a,'out':b,'grad':grad}
cuts=[C(O+'shot_ad.mp4',0,2.6),C(K+'hook_man.mp4',2.0,5.0),C(O+'shot_title.mp4',0,1.6,False),
 C(K+'kitchen.mp4',0,5.0),C(O+'shot_book.mp4',0,3.0),
 C(P+'campus.mp4',0,6.0),C(P+'workshop.mp4',0,7.2),C(P+'train.mp4',0,7.4),
 C(P+'cafe.mp4',0,2.8),C(P+'bus.mp4',0,2.2),C(P+'park.mp4',0,2.2),
 C(O+'phone.mp4',0,17.6,False),C(O+'shot_ad.mp4',0.4,3.0),C(P+'duo.mp4',0,4.4),C(O+'endcard.mp4',0,5.0,False)]
vo=[('hook_a',0.2),('l1_problem',7.6),('l2_uni',15.6),('m1_ausb',21.5),('l3_spec',28.7),('l4_rehook',36.0),
    ('m2_uzbek',43.2),('l5_levels',47.6),('m3_words',52.4),('l6_daily',56.6),('m4_dream',60.8),('l7_today',63.9)]
PHONE=(43.0,60.6)
subs=[]
for name,t0 in vo:
    try: words=json.load(open(f'assets/vo/{name}.words.json'))
    except FileNotFoundError: words=None
    if name=='hook_a':
        words=[{'text':w,'start':s,'end':e} for w,s,e in [('Germaniyada',.16,.8),('sizni',1.04,1.28),('kutayotgan',1.32,1.84),('ish',1.92,2.08),('bor.',2.16,2.68),('Faqat',3.04,3.52),('bitta',3.63,3.84),('shart',3.88,4.08),('bilan.',4.16,4.64)]]
    words=[w for w in words if not w['text'].startswith('[') and w['text'] not in ('...','…')]
    # group into sentences / chunks of <= 6 words
    sents=[]; cur=[]
    for w in words:
        cur.append(w)
        if w['text'][-1] in '.?!': sents.append(cur); cur=[]
    if cur: sents.append(cur)
    groups=[]
    for st in sents:
        L=len(' '.join(w['text'] for w in st))
        if L<=50: groups.append(st); continue
        acc=0; k=0
        for k,w in enumerate(st):
            acc+=len(w['text'])+1
            if acc>=L/2: break
        groups+= [st[:k+1],st[k+1:]]
    for g in groups:
        text=' '.join(w['text'] for w in g)
        if len(text)>24: text='\n'.join(textwrap.wrap(text,max(22,len(text)//2+4),break_on_hyphens=False))
        a=t0+g[0]['start']; b=t0+g[-1]['end']+0.25
        s={'text':text,'t0':round(a,2),'t1':round(b,2)}
        if PHONE[0]<=a<PHONE[1]: s['y']=1700
        subs.append(s)
# keep subtitles from overlapping
for i in range(len(subs)-1):
    if subs[i]['t1']>subs[i+1]['t0']-0.05: subs[i]['t1']=subs[i+1]['t0']-0.05
G=[244,196,84]
titles=[{'text':'Tanish holatmi?','t0':13.4,'t1':15.15,'y':960,'size':92},
 {'text':'1 · Taʼlim','t0':15.4,'t1':21.0,'color':G},{'text':'2 · Kasb','t0':21.4,'t1':28.2,'color':G},
 {'text':'3 · Imkoniyat','t0':28.6,'t1':35.6,'color':G},
 {'text':'LERNIFY','t0':38.8,'t1':42.9,'y':900,'size':150},
 {'text':'✓','t0':61.4,'t1':63.15,'x':900,'y':975,'size':150,'color':G,'font':'dejavu'}]
json.dump({'cuts':cuts,'subs':subs,'titles':titles},open('full_edl.json','w'),ensure_ascii=False,indent=1)
json.dump(vo,open('vo_plan.json','w'))
tot=sum(c['out']-c['in'] for c in cuts); print('total',round(tot,2)); [print(s) for s in subs]
