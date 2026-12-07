import numpy as np, pandas as pd, matplotlib, os, sys
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patches, matplotlib.transforms
D='data/'
d=pd.concat([pd.read_csv(D+f'usgs/q{y}.csv') for y in (1976,1986,1996,2006,2016)]).drop_duplicates('id'); d['t']=pd.to_datetime(d.time)
d['fy']=d.t.dt.year+(d.t.dt.dayofyear-1)/365.25
d=d.sort_values('fy').reset_index(drop=True)
dw=d   # wide box: all dots drawn
d=dw[(dw.latitude>=3.5)&(dw.latitude<=22)&(dw.longitude>=115.6)&(dw.longitude<=128.5)].reset_index(drop=True)   # PH box: stats, chart, labels
Z=np.load('dem.npz'); G=Z['G']; hs=Z['hs']; glat=Z['lat']; glon=Z['lon']
BG=np.array([0x0a,0x0c,0x11])/255
GLO,GLA=np.meshgrid(glon,glat)
notph=((GLA<7.45)&(GLO<119.35))|((GLO>126.4)&(GLA<6.0))|(GLA>21.3)|((GLA<4.7)&(GLO>124.8))
land=(G>0)&~notph
l=0.105+0.06*hs
base=np.zeros(G.shape+(4,))
base[...,0]=l*0.97; base[...,1]=l*1.0; base[...,2]=l*1.12; base[...,3]=land.astype(float)
FG='#ece8df'; MUTED='#8d929b'; FOOT='#6a6f78'; BGH='#0e1014'
def dcol(dep):
    return np.where(dep<70,0,np.where(dep<300,1,2))
PAL=np.array([[1.0,0.72,0.30],[1.0,0.40,0.45],[0.70,0.62,1.0]])
yrs=np.arange(1976,2027)
d['E']=10**(1.5*d.mag)
ep=d.groupby(d.t.dt.year).size().reindex(yrs,fill_value=0).astype(float)
BIG={1976:("Moro Gulf · M7.9 (1976)",-0.45,'right',0.0),1990:("Luzon · M7.7 (1990)",0.45,'left',0.0),
     2023:("Hinatuan\nM7.6 (2023)",0.5,'left',0.25),2026:("Off Mindanao\nM7.8 (2026)",0.5,'left',-0.15),
     2012:("Off Samar\nM7.6 (2012)",0.45,'left',0.0),2010:("580 km deep · M7.6 (2010)",-0.45,'right',0.35),1989:None}
big=d[d.mag>=7.6].copy()
VOLC=np.array([(17.311,121.104),(19.523,121.940),(14.07,121.48),(11.558,124.513),(12.770,124.05),(10.287,125.221),(18.222,122.123),(18.83,121.860),(19.077,122.202),(9.203,124.673),(20.469,122.010),(13.658,123.38),(6.013,121.057),(10.412,123.132),(7.382,126.047),(7.647,124.32),(6.37,125.07),(13.257,123.685),(6.113,124.892),(7.877,125.068),(15.13,120.35),(7.70,124.50),(14.12,121.30),(19.534,121.917),(14.002,120.993)])  # active volcanoes (PHIVOLCS list via Wikipedia)
labels=[("Manila",120.98,14.60,'r'),("Cebu",123.89,10.32,'l'),("Davao",125.61,7.07,'l'),("Baguio",120.59,16.41,'r'),("Mayon",123.685,13.257,'l'),("Taal",120.993,14.002,'r'),("Pinatubo",120.35,15.13,'l'),("Kanlaon",123.132,10.412,'r')]
T0,T1=1976.0,2026.93
W,H=1080,1350; DPI=100
X=dw.longitude.values; Y=dw.latitude.values; M=dw.mag.values; FY=dw.fy.values; C=PAL[dcol(dw.depth.values)]
FYd=d.fy.values
S0=(1.7*1.8**(M-4.5))**2
EVENTS=[(1976.62,("Aug · M7.9 earthquake","Moro Gulf, Mindanao","Tsunami; thousands killed")),
        (1990.54,("Jul · M7.7 earthquake","Central Luzon","Baguio buildings collapsed; 1,600+ killed")),
        (1991.45,("Jun · Pinatubo eruption","Zambales","2nd-largest eruption of the 1900s")),
        (2013.79,("Oct · M7.1 earthquake","Bohol","Old churches collapsed; 200+ killed")),
        (2023.92,("Dec · M7.6 earthquake","Off Hinatuan, Surigao del Sur","Tsunami warning; M6.9 aftershock next day")),
        (2026.43,("Jun · M7.8 earthquake","Off southern Mindanao","Tsunami waves on the first day of school"))]
def caption(t):
    c=("","","")
    for y,txt in EVENTS:
        if y<=t<=y+0.45 or (y<=t and int(y)==int(min(t,2026.99))):
            c=txt
            if int(min(t,2026.99))!=int(y): c=(txt[0].replace(" · ",f" {int(y)} · ",1),)+txt[1:]
    return c
# timeline: N frames over T0..T1; quiet years play fast, time slows around each event
ERUPT_EXTRA=[1993.09,2018.04,2020.03,2023.44,2024.43]   # Mayon 1993, Mayon 2018, Taal 2020, Mayon 2023, Kanlaon 2024 (chart markers only)
N,HOLD=780,105
_g=np.linspace(T0,T1,20001)
_w=1+sum(9.0*np.exp(-((_g-(e+0.15))/0.22)**2) for e,_ in EVENTS)
_c=np.cumsum(_w); _c=(_c-_c[0])/(_c[-1]-_c[0])
TS=np.r_[np.interp(np.linspace(0,1,N),_c,_g),[T1+0.7]*HOLD]
FE=np.searchsorted(TS[:N],FY)          # frame where each quake appears
RIP=(M>=6.0)&(Y>=3.5)&(Y<=22)&(X>=115.6)&(X<=128.5)                             # quakes that send out a ripple
CAPS=[caption(t) for t in TS[:N]]
RUN_S=np.zeros(N,int); RUN_E=np.zeros(N,int)
for i in range(N):
    RUN_S[i]=RUN_S[i-1] if i and CAPS[i]==CAPS[i-1] else i
for i in range(N-1,-1,-1):
    RUN_E[i]=RUN_E[i+1] if i<N-1 and CAPS[i]==CAPS[i+1] else i
EVF=[(int(np.searchsorted(TS[:N],e)),float(txt[0].split('M')[-1].split()[0]) if ' M' in txt[0] else 7.5) for e,txt in EVENTS]
EVF+=[(int(np.searchsorted(TS[:N],r.fy)),float(r.mag)) for _,r in d[(d.mag>=7.6)].iterrows() if r.t.year in (2010,2012)]   # labelled M7.6 quakes without a slowdown
EVF+=[(int(np.searchsorted(TS[:N],e)),7.3) for e in ERUPT_EXTRA]   # quick shakes for the other eruptions
def shake(i,dur=10):   # pixel offset of the map: ~0.33 s tremor at each major event, bigger quakes shake harder
    dx=dy=0.0
    for f,m in EVF:
        k=i-f
        if 0<=k<dur:
            amp=(6+8*(m-7.0))*(1-k/dur)**1.5
            r=np.random.default_rng(f*1000+k).normal(size=2)
            dx+=amp*np.clip(r[0],-1.6,1.6); dy+=amp*0.6*np.clip(r[1],-1.6,1.6)
    return dx,dy
def ease(x): x=float(np.clip(x,0,1)); return 1-(1-x)**3
ICONS={nm:plt.imread(f'icons/{nm}.png') for nm in ['brand-x','brand-linkedin','brand-instagram']}
_dist=np.minimum.reduce([Y+5,27-Y,132-X,X-111])
EF=np.clip(_dist/1.0,0,1); EF=EF*EF*(3-2*EF)
_od=np.clip(np.maximum.reduce([4.5-Y,Y-21.3,116.5-X,X-127.5,np.zeros_like(Y)])/2.5,0,1)   # outside PH: fade over 2.5 deg
EF=EF*(1-0.8*_od*_od*(3-2*_od))   # dots fade out over 1.2 deg before the data/view edge
L45=dict(W=1080,H=1350,xlim=(112.46,130.06),ylim=(1.26,23.26),title=(0.958,"Fifty years of earthquakes in the Philippines",28),sub=(0.918,14),
    year=(0.88,64),card=[0.80,0.776,0.755,0.734,0.713],card2=[0.80,0.776,0.745,0.724,0.703],cardfs=(15,13),scrims=[(0.0,0.10,True),(0.86,0.14,False)],chart=[0.64,0.79,0.31,0.075],ckx=0.64,
    ck=[0,0.731,0.710,0.716,0.692],leg=(0.60,0.024,0.02,1.0),foot=(0.038,0.022),handle=True)
# 9:16 layout safe for both Reels and TikTok: text between 270 px from the top and 670 px from the bottom,
# clear of the right-hand button column; the map and dots run under the app UI
LIG=dict(W=1080,H=1920,xlim=(112.55,129.73),ylim=(-4.17,26.41),title=(0.858,"Fifty years of earthquakes\nin the Philippines",30),sub=(0.807,15),
    year=(0.786,68),card=[0.722,0.705,0.691,0.677,0.663],card2=[0.722,0.705,0.684,0.670,0.656],cardfs=(16,14),scrims=[(0.0,0.33,True),(0.80,0.20,False)],chart=[0.64,0.752,0.31,0.062],ckx=0.64,
    ck=[0,0.709,0.694,0.695,0.678],leg=(0.568,0.0145,0.012,0.9),legx=0.05,foot=(0.215,0.209),handle=False,
    big={2012:("Off Samar\nM7.6 (2012)",-0.45,'right',0.0),2023:("Hinatuan\nM7.6 (2023)",-0.5,'right',0.0),2026:("Off Mindanao\nM7.8 (2026)",0.5,'left',0.35)})
import json as _json
FJ=_json.load(open('faults.json')); FAULTS='both'; TSU=True; SLAB=True
_ru=[x for x in _json.load(open(D+'runups.json'))['items'] if x.get('year') and x['year']>=1976 and x.get('doubtful')!='y' and x.get('latitude') is not None]
SL=[]
import glob as _g
for _f in sorted(_g.glob(D+'slab2/*_contours.in')):
    _cur=None
    for _ln in open(_f):
        if _ln.startswith('>'):
            if _cur: SL.append((_z,np.array(_cur)))
            _z=-float(_ln.split()[1]); _cur=[]
        else:
            _p=_ln.split(); _cur.append([float(_p[0])%360,float(_p[1])])
    if _cur: SL.append((_z,np.array(_cur)))
SL=[(z,c) for z,c in SL if z%100==0 or z==60]
SLMAX={}
for z,c in SL: SLMAX[z]=max(SLMAX.get(z,0),len(c))
RU=np.array([[x['longitude'],x['latitude'],x['year']+((x.get('month') or 6)-0.5)/12] for x in _ru])
ERUPT={'Pinatubo':[1991.45],'Mayon':[1993.09,2018.04,2023.44],'Taal':[2020.03],'Kanlaon':[2024.43]}   # labelled eruptions (same dates as the chart markers)
def _cl(c):
    c=np.array(c,float); o=(c[:,1]<4)|(c[:,1]>21.2)|(c[:,0]<117.6)|(c[:,0]>128.3); c[o]=np.nan; return c
def frame(t,path,final=False,fi=None,L=None):
    L=L or L45
    if fi is None: fi=int(np.searchsorted(TS[:N],t))
    fr=fi; fi=min(fi,N-1)   # fr counts hold frames too
    fig=plt.figure(figsize=(L['W']/DPI,L['H']/DPI),dpi=DPI,facecolor=BGH)
    ax=fig.add_axes([0.0,0.0,1.0,1.0]); ax.set_facecolor(BGH)
    ax.imshow(base,extent=[glon[0],glon[-1],glat[-1],glat[0]],interpolation='nearest',aspect='equal')
    _dx,_dy=shake(fr)
    _sx=(L['xlim'][1]-L['xlim'][0])/L['W']; _sy=(L['ylim'][1]-L['ylim'][0])/L['H']
    ax.set_xlim(L['xlim'][0]-_dx*_sx,L['xlim'][1]-_dx*_sx); ax.set_ylim(L['ylim'][0]+_dy*_sy,L['ylim'][1]+_dy*_sy)
    if FAULTS:
        if FAULTS=='both':
            for c,_ in FJ['gem']: c=_cl(c); ax.plot(c[:,0],c[:,1],color='#b8bec9',lw=0.7,alpha=0.35,solid_capstyle='round')
        for c,_ in FJ['pb']: c=_cl(c); ax.plot(c[:,0],c[:,1],color='#c9ccd2',lw=1.3,alpha=0.45,ls=(0,(4,2.5)))
        for nm,x_,y_,r_ in [("Manila Trench",118.45,15.6,82),("Philippine Trench",127.35,8.2,-75)]+([("Philippine Fault",125.45,11.35,-58)] if FAULTS=='both' else []):
            ax.text(x_,y_,nm,color=MUTED,fontsize=12,style='italic',rotation=r_,ha='center',va='center',alpha=0.9)
    m=FY<=t; age=t-FY[m]
    flash=np.clip(1-(fi-FE[m])/12,0,1)
    a=(0.24+0.72*flash)*EF[m]
    s=S0[m]*(1+2.5*flash**2)
    col=np.c_[C[m]*(1-0.5*flash[:,None])+0.5*flash[:,None],a]
    o_=np.argsort(M[m])
    ax.scatter(X[m][o_],Y[m][o_],s=s[o_],c=col[o_],linewidths=0)
    if SLAB:
        for z,c in SL:
            k=0 if z<70 else (1 if z<300 else 2)
            ax.plot(c[:,0],c[:,1],color=PAL[k],lw=1.0,alpha=0.55,ls=(0,(1,2)),zorder=3)
            j=len(c)//2
            if len(c)==SLMAX[z]: ax.text(c[j,0],c[j,1],f"{int(z)}",color=PAL[k],fontsize=9.5,alpha=0.6,ha='center',va='center',zorder=4)
    if TSU:
        rm=RU[:,2]<=t
        ex=np.clip(np.maximum.reduce([4.5-RU[rm,1],RU[rm,1]-21.3,116.5-RU[rm,0],RU[rm,0]-127.5,np.zeros(rm.sum())])/2.5,0,1)
        ax.scatter(RU[rm,0],RU[rm,1],s=13,marker='D',facecolors='none',edgecolors=np.c_[np.tile([0.55,0.8,0.92],(rm.sum(),1)),0.45*(1-0.8*ex)],linewidths=0.7,zorder=5)
    for lag,dur_,base_,lw_,big_ in ((0,30,17,1.5,False),(0,50,30,2.4,True),(12,50,30,1.6,True)):   # ripples; M7+ send two big rings over 1.7 s
        rp=RIP&(fr-FE-lag>=0)&(fr-FE-lag<dur_)&((M>=7) if big_ else (M<7))
        if rp.any():
            p=(fr-FE[rp]-lag)/dur_; rr=(1-(1-p)**2)*base_*1.75**(M[rp]-6)
            ax.scatter(X[rp],Y[rp],s=(2*rr)**2,facecolors='none',edgecolors=np.c_[C[rp]*0.6+0.4,(1-p)**1.3*0.95*EF[rp]],linewidths=lw_)
    for _,r in big.iterrows():
        if r.fy<=t:
            ag=t-r.fy; al=1.0 if ag<1.5 else 0.55
            ax.scatter([r.longitude],[r.latitude],s=(2.2*1.75**(r.mag-4.5))**2*1.25,facecolors='none',edgecolors=(1,1,1,al),linewidths=1.2)
            spec=L.get('big',{}).get(r.t.year,BIG.get(r.t.year))
            if spec:
                lab,dx,ha,dy=spec
                ax.text(r.longitude+dx,r.latitude+dy,lab,color=(0.93,0.91,0.87,al),fontsize=13,va='center',ha=ha,
                    bbox=dict(boxstyle='round,pad=0.2',fc=BGH,ec='none',alpha=0.6*al))
    ax.plot(VOLC[:,1],VOLC[:,0],'^',ms=7.5,mfc='#c9ccd2',mec=BGH,mew=0.8,zorder=5,ls='none')
    for n,x,y,sd in labels:
        if n not in ('Mayon','Taal','Pinatubo','Kanlaon'): ax.plot(x,y,'o',ms=3,color=BGH,mec=MUTED,mew=1,zorder=5)
        ev=[e for e in ERUPT.get(n,[]) if e<=t]
        if ev:   # erupted: ring + label like the big quakes, bright for 1.5 years then dimmer
            al=1.0 if t-ev[-1]<1.5 else 0.55
            ax.scatter([x],[y+0.03],s=230,marker='^',facecolors='none',edgecolors=(1,1,1,al),linewidths=1.3,zorder=6)
            for e in ev:   # eruption ripple: orange ring grows and fades over 1.7 s
                k=fr-int(np.searchsorted(TS[:N],e))
                if 0<=k<50:
                    p=k/50; rr=(1-(1-p)**2)*55
                    ax.scatter([x],[y],s=(2*rr)**2,facecolors='none',edgecolors=[(1,0.54,0.24,(1-p)**1.3*0.95)],linewidths=2.2,zorder=6)
            lab=n+"\n"+", ".join(str(int(e)) for e in ev)
            ax.text(x+(-0.32 if sd=='r' else 0.32),y,lab,color=(0.93,0.91,0.87,al),fontsize=13,ha='right' if sd=='r' else 'left',va='center',zorder=7,
                bbox=dict(boxstyle='round,pad=0.2',fc=BGH,ec='none',alpha=0.6*al))
        else:
            ax.text(x+(-0.25 if sd=='r' else 0.25),y,n,color=MUTED,fontsize=12.5,ha='right' if sd=='r' else 'left',va='center',zorder=6)
    ax.axis('off')
    fig.text(0.05,L['title'][0],L['title'][1],color=FG,fontsize=L['title'][2],weight='bold',va='top',linespacing=1.05)
    fig.text(0.05,L['sub'][0],"Every earthquake since 1976*",color=MUTED,fontsize=L['sub'][1],va='top')
    yr=int(np.floor(min(t,2026.99)))
    n=int((FYd<=t).sum())
    summ=fr>=N                         # end hold: summary animates in
    k=fr-N
    def tx(x,y,txt,al,dy=0.0,**kw):
        if al>0.01 and txt: fig.text(x,y+dy,txt,alpha=al,va='top',**kw)
    # big number: year, then crossfade to "50 years"
    a_old=1-ease(k/8) if summ else 1
    tx(0.05,L['year'][0],f"{yr}",a_old,0.015*(1-a_old),color=FG,fontsize=L['year'][1],weight='bold')
    if summ:
        cnt=int(round(len(d)*ease((k-6)/24)))
        a=ease((k-6)/10); tx(0.05,L['year'][0],f"{cnt:,}",a,-0.015*(1-a),color=FG,fontsize=L['year'][1],weight='bold')
    # 3-line card: each line fades and slides up, staggered
    cy=int(((d.t.dt.year==yr).values&(FYd<=t)).sum())
    ys=L['card']; st=[dict(color=MUTED,fontsize=L['cardfs'][0],weight='bold')]+[dict(color=MUTED,fontsize=L['cardfs'][1])]*4
    if summ:
        lines=["earthquakes",f"Busiest year: {int(ep.idxmax())} · {int(ep.max())}","Deadliest: 1976 · M7.9 Moro Gulf",f"Magnitude 7+: {int((d.mag>=7).sum())}","Active volcanoes: 25"]
        old=CAPS[N-1]; ao=1-ease(k/8)
        y2=L['card2']
        tx(0.05,y2[0],f"{cy:,} earthquakes",ao,0.01*(1-ao),**st[0]); tx(0.05,y2[1],f"Total since 1976: {n:,}",ao,0.01*(1-ao),**st[1])
        for j in range(3): tx(0.05,y2[j+2],old[j],ao,0.01*(1-ao),**(st[0] if j==0 else st[1]))
        for j in range(5):
            a=ease((k-12-5*j)/10); tx(0.05,ys[j],lines[j],a,-0.012*(1-a),**st[j])
    else:
        cap=CAPS[fi]; s0,e0=RUN_S[fi],RUN_E[fi]
        y2=L['card2']
        tx(0.05,y2[0],f"{cy:,} earthquake"+("" if cy==1 else "s"),1,**st[0]); tx(0.05,y2[1],f"Total since 1976: {n:,}",1,**st[1])
        for j in range(3):
            a_in=ease((fi-s0-4*j)/9); a_out=ease((e0-fi)/7) if e0<N-1 else 1
            tx(0.05,y2[j+2],cap[j],min(a_in,a_out),-0.012*(1-a_in),**(st[0] if j==0 else st[1]))
    # light scrims so dots fade out at the map's top and bottom edges
    from matplotlib.colors import to_rgb
    bg=to_rgb(BGH)
    for (y0,h,up) in L['scrims']:
        sx=fig.add_axes([0,y0,1,h]); sx.axis('off')
        a=np.linspace(1,0,64) if up else np.linspace(0,1,64)
        a=0.86*a**1.2   # light scrim: dots still peek through behind the footer
        img=np.zeros((64,1,4)); img[...,:3]=bg; img[:,0,3]=a
        sx.imshow(img,aspect='auto',extent=[0,1,0,1],origin='lower')
    bx=fig.add_axes(L['chart']); bx.set_facecolor(BGH)
    for k,y in enumerate(yrs):
        if y>yr: v=0
        elif y==yr: v=float(((d.t.dt.year==y).values&(FYd<=t)).sum())
        else: v=ep[y]
        bx.bar(y,max(v,0.15) if y<=yr else ep[y],width=0.72,snap=False,linewidth=0,color=(1,0.72,0.3,(0.9 if y==yr and fr<N else 0.5)) if y<=yr else (1,1,1,0.08))
    MK=sorted([(e,'^' if 'eruption' in txt[0] else 'o') for e,txt in EVENTS]+[(e,'^') for e in ERUPT_EXTRA])
    xs=[]
    for e,mk in MK:                   # one row under the bars; nudge right so markers never touch
        x_=int(e)
        if xs and x_<xs[-1]+0.95: x_=xs[-1]+0.95
        xs.append(x_)
    for (e,mk),x_ in zip(MK,xs):
        if e<=t: bx.plot(x_,-ep.max()*0.115,mk,transform=(matplotlib.transforms.offset_copy(bx.transData,fig=fig,y=0.6,units='points') if mk=='^' else bx.transData),ms=(4.0 if mk=='^' else 3.3),color='#ff8a3d',alpha=0.6,mec='none',clip_on=False)
    for xt in (1976,2001,2026): bx.plot([xt,xt],[0,-ep.max()*0.06],color=MUTED,lw=1.0,alpha=0.7,clip_on=False,solid_capstyle='butt')
    bx.set_xlim(1974.5,2027.5); bx.set_ylim(0,ep.max()*1.08)
    for sp in bx.spines.values(): sp.set_visible(False)
    bx.set_yticks([]); bx.set_xticks([1976,2001,2026]); bx.tick_params(colors=MUTED,labelsize=12,length=0,pad=15)
    cy=int(((d.t.dt.year==yr).values&(FYd<=t)).sum())
    kx=L.get("ckx",0.05)+0.03
    fig.text(L['chart'][0],L['chart'][1]+L['chart'][3]*0.88,"Earthquakes per year",color=MUTED,fontsize=13,va='bottom')
    # key for the chart markers
    fig.lines.append(plt.Line2D([kx+0.006],[L['ck'][1]],marker='o',ms=5,color='#ff8a3d',alpha=0.6,mec='none',ls='none',transform=fig.transFigure,figure=fig))
    fig.lines.append(plt.Line2D([kx+0.006],[L['ck'][1]],marker='o',ms=11,mfc='none',mec=MUTED,mew=1.1,ls='none',transform=fig.transFigure,figure=fig))   # same ring as on the map
    fig.text(kx+0.024,L['ck'][1],"Major earthquake",color=MUTED,fontsize=13,va='center')
    fig.lines.append(plt.Line2D([kx+0.006],[L['ck'][2]],marker='^',ms=6.5,color='#ff8a3d',alpha=0.6,mec='none',ls='none',transform=fig.transFigure,figure=fig))
    fig.lines.append(plt.Line2D([kx+0.006],[L['ck'][2]+0.0012],marker='^',ms=14,mfc='none',mec=MUTED,mew=1.1,ls='none',transform=fig.transFigure,figure=fig))   # same outline as on the map
    fig.text(kx+0.024,L['ck'][2],"Volcanic eruption",color=MUTED,fontsize=13,va='center')
    _hh=max([ep[y] for y in yrs if y<=yr]+[1])*1.06
    bx.plot([min(t,T1)]*2,[0,_hh],color=FG,lw=1.6,solid_capstyle='butt')
    # legend (stacked in the empty lower-left of the map)
    lx,ly=L.get('legx',0.05),L['leg'][0]+((0.042 if L is LIG else 0) if FAULTS else 0); dy_=L['leg'][1]; gap_=L['leg'][2]; rr_=L['leg'][3]
    TX=0.03 if SLAB else 0.018; CX=lx+(0.012 if SLAB else 0.005)   # symbol column centre
    fig.text(lx,ly,"Depth",color=MUTED,fontsize=13,va='center',weight='bold')
    for i,(c,lab) in enumerate(zip(PAL[:3],["< 70 km · shallow","70–300 km","> 300 km · deep"])):
        y=ly-dy_*(i+1)
        if SLAB:
            fig.lines.append(plt.Line2D([lx+0.0005,lx+0.024],[y]*2,color=c,lw=1.4,alpha=0.8,ls=(0,(1,2)),zorder=1,transform=fig.transFigure,figure=fig))
            fc=tuple(np.array(matplotlib.colors.to_rgb(c))*0.6+np.array(matplotlib.colors.to_rgb(BGH))*0.4)
            fig.patches.append(matplotlib.patches.Ellipse((lx+0.012,y),0.009*rr_,0.009*rr_*L['W']/L['H'],transform=fig.transFigure,fc=fc,ec='none',zorder=3,figure=fig))
            fig.text(lx+TX,y,lab,color=MUTED,fontsize=13,va='center')
            continue
        fig.patches.append(matplotlib.patches.Ellipse((CX,y),0.014*rr_,0.014*rr_*L['W']/L['H'],transform=fig.transFigure,fc=c,ec='none',alpha=0.6,figure=fig))
        fig.text(lx+TX,y,lab,color=MUTED,fontsize=13,va='center')
    ly2=ly-dy_*4-gap_
    fig.text(lx,ly2,"Magnitude",color=MUTED,fontsize=13,va='center',weight='bold')
    for i,mg in enumerate([5,6,7]):
        y=ly2-dy_*(i+1)
        fig.patches.append(matplotlib.patches.Ellipse((CX,y),0.005*rr_*1.8**(mg-4.5),0.005*rr_*1.8**(mg-4.5)*L['W']/L['H'],transform=fig.transFigure,fill=False,ec=MUTED,lw=1,figure=fig))
        fig.text(lx+TX,y,f"M{mg}",color=MUTED,fontsize=13,va='center')
    ly3=ly2-dy_*4-gap_
    rows=[('volc',"Active volcano")]+([('tsu',"Tsunami runup")] if TSU else [])+([('pb',"Plate boundary")] if FAULTS else [])+([('af',"Active fault")] if FAULTS=='both' else [])
    for j,(kind,lab) in enumerate(rows):
        yy_=ly3-dy_*j
        if kind=='volc': fig.lines.append(plt.Line2D([CX],[yy_],marker='^',ms=7.5,mfc='#c9ccd2',mec=BGH,mew=0.8,ls='none',transform=fig.transFigure,figure=fig))
        if kind=='tsu': fig.lines.append(plt.Line2D([CX],[yy_],marker='D',ms=5,mfc='none',mec=(0.55,0.8,0.92,0.85),mew=0.9,ls='none',transform=fig.transFigure,figure=fig))
        if kind=='pb': fig.lines.append(plt.Line2D([CX-0.0115,CX+0.0115],[yy_]*2,color='#c9ccd2',lw=1.3,alpha=0.6,ls=(0,(4,2.5)),transform=fig.transFigure,figure=fig))
        if kind=='af': fig.lines.append(plt.Line2D([CX-0.0115,CX+0.0115],[yy_]*2,color='#b8bec9',lw=0.9,alpha=0.5,transform=fig.transFigure,figure=fig))
        fig.text(lx+TX,yy_,lab,color=MUTED,fontsize=13,va='center')
    fig.text(0.05,L["foot"][1]-(0.018 if (L is LIG and FAULTS) else 0),"*Magnitude 4.5 and up",va="top" if L is LIG else "baseline",color=FOOT,fontsize=11)
    cr=["Earthquakes: USGS ComCat","Slab depth: USGS Slab2" if SLAB else None,"Faults: GEM" if FAULTS=='both' else None,"Plates: Bird (2003)" if FAULTS else None,"Tsunamis: NOAA NCEI" if TSU else None,"Terrain: AWS Terrain Tiles"]
    cr=[x for x in cr if x]
    if len(cr)>2: crt=" · ".join(cr[:3])+"\n"+" · ".join(cr[3:]); va_='bottom'; yy=(L["foot"][0]-0.0215 if L is LIG else L["foot"][0]-0.0055)
    else: crt=" · ".join(cr); va_='baseline'; yy=L["foot"][0]
    fig.text(0.05,yy,crt,color=FOOT,fontsize=11,va=va_,linespacing=1.1)
    if L["handle"]: fig.text(0.95,0.03,"@ruzcko",color=FG,fontsize=13,ha='right',weight='bold')
    for i,nm in (enumerate(['brand-instagram','brand-linkedin','brand-x']) if L['handle'] else []):
        ix=fig.add_axes([0.84-i*0.028,0.0255,0.02,0.016]); ix.axis('off')
        ix.imshow(ICONS[nm],interpolation='antialiased')
    fig.savefig(path,dpi=DPI,facecolor=BGH); plt.close(fig)
if __name__=="__main__":
    if sys.argv[1]=="still":
        for y in map(float,sys.argv[2:]): frame(y,f"still_{y:.1f}.png")
    else:
        LL=LIG if len(sys.argv)>4 and sys.argv[4]=='ig' else None; od='frames_ig' if LL else 'frames'
        os.makedirs(od,exist_ok=True)
        a,b=int(sys.argv[2]),int(sys.argv[3])
        for i,t in enumerate(TS):
            if a<=i<b: frame(t,f"{od}/{i:04d}.png",fi=i,L=LL)
