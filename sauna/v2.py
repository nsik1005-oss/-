"""2인실 건식 사우나 보강안. 실행: python3 v2.py won|dol|tile|bit|tti|seul|bong|hud|hwan|chae 출력.png [d]   (bpy 5.3.1)"""
import bpy,bmesh,sys,math,random
from math import sin,cos,pi
from mathutils import Vector
con,out=sys.argv[1:3]; draft='d' in sys.argv[3:]
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; C=S.collection; R=random.Random(7)
WARM=(1,.70,.42); SOFT=(1,.83,.66)
# ---------- 재질 ----------
def nodes(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    return m,n,l,n['Principled BSDF']
def noise(n,l,src,sc,scale,det=5,rough=.6):
    mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=sc; l.new(src,mp.inputs[0])
    t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=det; t.inputs['Roughness'].default_value=rough
    l.new(mp.outputs[0],t.inputs['Vector']); return t.outputs[0]
def ramp(n,l,f,stops):
    r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for q,(p,c) in zip(e,stops): q.position=p; q.color=(*c,1)
    l.new(f,r.inputs[0]); return r.outputs[0]
def attr(n):
    a=n.new('ShaderNodeAttribute'); a.attribute_name='g'; return a.outputs['Vector']
def vary(n,l,c,lo,hi):
    o=n.new('ShaderNodeObjectInfo'); m=n.new('ShaderNodeMapRange'); m.inputs[3].default_value=lo; m.inputs[4].default_value=hi; l.new(o.outputs['Random'],m.inputs[0])
    h=n.new('ShaderNodeHueSaturation'); l.new(m.outputs[0],h.inputs['Value']); l.new(c,h.inputs['Color']); return h.outputs[0]
def bump(n,l,b,f,s,d):
    q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=s; q.inputs['Distance'].default_value=d; l.new(f,q.inputs['Height']); l.new(q.outputs[0],b.inputs['Normal'])
def wood(name,dark,mid,light,rough=.55,v=(.72,1.2)):
    m,n,l,b=nodes(name); a=attr(n)
    f=noise(n,l,a,(.55,9,9),2.2,6,.62); g=noise(n,l,a,(3,130,130),1,3)
    mx=n.new('ShaderNodeMath'); mx.operation='MULTIPLY_ADD'; mx.inputs[1].default_value=.28; l.new(g,mx.inputs[0])
    s=n.new('ShaderNodeMath'); s.operation='MULTIPLY'; s.inputs[1].default_value=.74; l.new(f,s.inputs[0]); l.new(s.outputs[0],mx.inputs[2])
    c=vary(n,l,ramp(n,l,mx.outputs[0],[(.34,dark),(.5,mid),(.66,light)]),*v)
    l.new(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; bump(n,l,b,mx.outputs[0],.35,.004); return m
def rock(name,c0,c1,scale=9,rough=.85,bd=.012,v=(.75,1.2)):
    m,n,l,b=nodes(name); a=attr(n); f=noise(n,l,a,(1,1,1),scale,9,.68)
    l.new(vary(n,l,ramp(n,l,f,[(.33,c0),(.68,c1)]),*v),b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; bump(n,l,b,f,.7,bd); return m
def bark(name):
    m,n,l,b=nodes(name); f=noise(n,l,attr(n),(1.1,7,7),4,9,.7)
    l.new(ramp(n,l,f,[(.36,(.018,.010,.006)),(.52,(.10,.052,.028)),(.70,(.25,.15,.09))]),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.95; bump(n,l,b,f,1,.03); return m
def endgrain():
    m,n,l,b=nodes('end'); a=attr(n); w=n.new('ShaderNodeTexWave'); w.wave_type='RINGS'; w.rings_direction='X'
    w.inputs['Scale'].default_value=26; w.inputs['Distortion'].default_value=2.2; w.inputs['Detail'].default_value=3; w.inputs['Detail Scale'].default_value=.6; l.new(a,w.inputs['Vector'])
    l.new(vary(n,l,ramp(n,l,w.outputs[1],[(0,(.27,.125,.05)),(1,(.56,.33,.16))]),.6,1.25),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.7; bump(n,l,b,w.outputs[1],.25,.003); return m
def flat(name,c,r=.5,metal=0,em=0):
    m,n,l,b=nodes(name); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=metal
    if em: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=em
    return m
CEDAR=wood('cedar',(.12,.040,.016),(.27,.105,.042),(.42,.20,.09))
SLAB=wood('slab',(.22,.095,.04),(.42,.22,.10),(.58,.35,.18),.45,(.95,1.08))
DARK=wood('dark',(.018,.010,.007),(.045,.024,.015),(.085,.048,.03),.6)
OAK=wood('oak',(.25,.13,.062),(.42,.25,.13),(.56,.37,.21),.5,(.84,1.12))
PINE=wood('pine',(.24,.115,.045),(.43,.235,.10),(.57,.35,.17),.55,(.85,1.12))
OLD=wood('old',(.07,.032,.015),(.17,.085,.04),(.28,.155,.08),.6,(.85,1.15))
BARK=bark('bark'); END=endgrain()
BAS=rock('basalt',(.016,.016,.017),(.085,.082,.08)); BASW=rock('basaltw',(.035,.033,.031),(.17,.155,.14),7,.8,.01,(.6,1.4)); GRAN=rock('granite',(.17,.155,.14),(.42,.39,.35),14,.8,.008)
SLATE=rock('slate',(.03,.029,.028),(.10,.095,.09),5,.5,.004,(.8,1.2)); CLAY=rock('clay',(.36,.21,.115),(.50,.315,.18),6,.95,.006,(1,1)); TILE=rock('tile',(.05,.05,.052),(.15,.15,.15),16,.75,.004)
IRON=flat('iron',(.018,.017,.016),.42,.7); BRASS=flat('brass',(.55,.32,.13),.3,1); GLOW=flat('glow',(1,.60,.28),.5,0,13); FIRE=flat('fire',(1,.16,.012),.5,0,1.6)
PAPER,_n,_l,_b=nodes('paper'); _f=noise(_n,_l,attr(_n),(1,1,1),5,8); _c=ramp(_n,_l,_f,[(.3,(1,.60,.29)),(.7,(1,.76,.46))]); _l.new(_c,_b.inputs['Emission Color']); _b.inputs['Emission Strength'].default_value=2.3
# ---------- 형상 (치수 m) ----------
def mesh(v,f,m,bev=0,smooth=False,ax=None,ctr=None):
    me=bpy.data.meshes.new('m'); me.from_pydata([tuple(q) for q in v],[],f); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    d=[max(q[i] for q in v)-min(q[i] for q in v) for i in range(3)]; ax=d.index(max(d)) if ax is None else ax
    a=me.attributes.new('g','FLOAT_VECTOR','POINT'); o=ctr or [R.uniform(0,40) for _ in range(3)]; s=-1 if ctr else 1
    for i,q in enumerate(v): a.data[i].vector=(q[ax]+s*o[0],q[(ax+1)%3]+s*o[1],q[(ax+2)%3]+s*o[2])
    ob=bpy.data.objects.new('o',me); C.objects.link(ob); me.materials.append(m)
    for p in me.polygons: p.use_smooth=smooth and len(p.vertices)<5
    if bev: b=ob.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; b.limit_method='ANGLE'
    return ob
def box(x0,y0,z0,x1,y1,z1,m,bev=.004,ax=None):
    v=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
    return mesh(v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,bev,ax=ax)
def loft(rings,m,smooth=True,bev=0,ax=None,ctr=None):
    k=len(rings[0]); v=[q for r in rings for q in r]; f=[tuple(range(k)),tuple(range(len(v)-k,len(v)))]
    for j in range(len(rings)-1):
        for i in range(k): f.append((j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i))
    return mesh(v,f,m,bev,smooth,ax,ctr)
def log(a,b,r,m,n=20,seg=8,wob=.05,bow=0,r2=None):
    a,b=Vector(a),Vector(b); d=(b-a).normalized(); u=d.orthogonal().normalized(); w=d.cross(u); r2=r2 or r; ph=R.uniform(0,6); rs=[]
    for j in range(seg+1):
        t=j/seg; p=a.lerp(b,t)+Vector((0,0,bow*sin(pi*t))); q=(r+(r2-r)*t)
        rs.append([p+(u*cos(i*2*pi/n)+w*sin(i*2*pi/n))*q*(1+wob*sin(3*i*2*pi/n+ph+t*3)*.5+wob*sin(5*t*2+ph)*.5) for i in range(n)])
    return loft(rs,m)
def arc(cx,cy,r0,r1,a0,a1,z0,z1,m,bev=0,n=64):
    A=[math.radians(a0+(a1-a0)*i/n) for i in range(n+1)]; full=abs(a1-a0)>=359.9
    rs=[[(cx+r*cos(a),cy+r*sin(a),z) for r,z in((r0,z0),(r1,z0),(r1,z1),(r0,z1))] for a in A]
    ob=loft(rs,m,False,bev,0); at=ob.data.attributes['g']; o=R.uniform(0,30)
    for i in range(len(A)):
        for k,(r,z) in enumerate(((r0,z0),(r1,z0),(r1,z1),(r0,z1))): at.data[i*4+k].vector=(A[i]*r1+o,r+o,z)
    return ob
def cyl(x,y,z0,z1,r,m,n=40,bev=0): return loft([[(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n),z) for i in range(n)] for z in(z0,z1)],m,True,bev)
def stone(x,y,z,r,m,sz=.8,rx=1,ry=1,jit=.14,sub=2):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=r); p=[R.uniform(0,9) for _ in range(3)]
    v=[]
    for q in bm.verts:
        c=q.co/r; k=1+jit*(sin(c.x*4+p[0])+sin(c.y*4+p[1])+sin(c.z*4+p[2]))/2; v.append((x+q.co.x*k*rx,y+q.co.y*k*ry,z+q.co.z*k*sz))
    f=[tuple(q.index for q in t.verts) for t in bm.faces]; bm.free(); return mesh(v,f,m,0,sub>2)
def rocks(x,y,z,r,n=70,square=False):
    for i in range(n):
        if square: u,v=R.uniform(-r,r),R.uniform(-r,r); q=max(abs(u),abs(v))/r
        else: a=R.uniform(0,2*pi); q=math.sqrt(R.random()); u,v=r*q*cos(a),r*q*sin(a)
        stone(x+u,y+v,z+.13*(1-q*q)*R.random()+.02,R.uniform(.032,.052),BAS)
def lamp(p,to,e0,size=.05,ang=60,col=WARM):
    L=bpy.data.lights.new('s','SPOT'); L.energy=e0*5; L.color=col; L.shadow_soft_size=size; L.spot_size=math.radians(ang); L.spot_blend=.9
    o=bpy.data.objects.new('s',L); C.objects.link(o); o.location=p; o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def fill(p,to,sx,sy,e,col=SOFT):
    L=bpy.data.lights.new('a','AREA'); L.shape='RECTANGLE'; L.size=sx; L.size_y=sy; L.energy=e*(5 if con in('won','hwan','chae') else 1.0); L.color=col
    o=bpy.data.objects.new('a',L); C.objects.link(o); o.location=p; o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=False
def bucket(x,y,z):
    n=14
    for i in range(n):
        a=2*pi*i/n; b=a+2*pi/n*.94; loft([[(x+q*cos(t),y+q*sin(t),zz) for t,q in((a,r),(b,r),(b,r-.014),(a,r-.014))] for zz,r in((z,.085),(z+.19,.10))],OAK,False)
    cyl(x,y,z,z+.13,.08,DARK)
    for h,r in((.035,.0885),(.145,.099)): arc(x,y,r-.002,r+.002,0,360,z+h,z+h+.016,BRASS)
    log((x-.02,y,z+.10),(x+.17,y-.12,z+.40),.009,OAK,10,3,0); stone(x-.03,y,z+.12,.04,BRASS,.6,jit=0,sub=3)
def slab(x0,x1,y0,y1,z0,z1,edge,m=SLAB,amp=.035):
    """자연 테두리 통판. edge=+1이면 x1쪽, -1이면 x0쪽이 껍질 면"""
    n=40; p=[R.uniform(0,6) for _ in range(3)]; rs=[]; br=[]
    for j in range(n+1):
        t=j/n; y=y0+(y1-y0)*t; w=amp*(sin(t*5+p[0])*.6+sin(t*13+p[1])*.28+sin(t*31+p[2])*.12)
        e=(x1 if edge>0 else x0)+w; o=x0 if edge>0 else x1; s=edge; h=z1-z0
        rs.append([(o,y,z0),(e-s*.045,y,z0),(e-s*.012,y,z0+h*.3),(e,y,z0+h*.62),(e-s*.014,y,z1-.006),(e-s*.026,y,z1),(o,y,z1)])
        br.append([(e-s*.047,y,z0-.004),(e-s*.004,y,z0+h*.28),(e+s*.010,y,z0+h*.6),(e+s*.001,y,z0+h*.86),(e-s*.03,y,z0+h*.8),(e-s*.05,y,z0+h*.3)])
    loft(rs,m,False); loft(br,BARK,True)
# ---------- 01 통나무 ----------
def won():
    W,D,sp,H=2.0,2.0,1.86,2.25
    for i in range(7): box(i*W/7+.003,0,-.04,(i+1)*W/7-.003,D,0,DARK)
    # 옆벽: 폭과 두께가 다른 세로 판재
    for s in(0,1):
        y=-.4
        while y<D:
            w=R.uniform(.055,.15); d=R.choice((.018,.03,.046,.06)); x0,x1=(-.06,d) if s==0 else (W-d,W+.06); box(x0,y+.003,0,x1,min(y+w,D)-.003,sp+.03,CEDAR,.004); y+=w
        box(-.10 if s==0 else W+.06,-.4,0,-.06 if s==0 else W+.10,D,sp+.1,DARK)
    # 아치 통나무 천장
    n=17; pr=None
    for i in range(n):
        a=pi*(i+.5)/n; x=W/2-cos(a)*(W/2-.03); z=sp+sin(a)**.8*(H-sp)+.03; log((x,-.4,z),(x,D+.05,z),.078+R.uniform(-.008,.01),CEDAR,18,10,.07)
    box(-.2,-.5,H+.1,W+.2,D+.2,H+.14,DARK)
    for x,s in((.075,1),(W-.075,-1)): box(x-.012,0,sp-.045,x+.012,D-.02,sp-.03,GLOW,0); box(x-.02+s*.022,0,sp-.085,x+.02+s*.022,D-.02,sp-.05,DARK)
    # 뒷벽: 마구리 쌓기
    box(-.1,D+.02,0,W+.1,D+.08,H+.2,DARK); P=[]
    for r0,r1,k in((.075,.095,500),(.05,.07,2500),(.028,.045,6000),(.013,.022,9000)):
        for _ in range(k):
            r=R.uniform(r0,r1); x,z=R.uniform(-.02,W+.02),R.uniform(0,H+.05)
            if abs(x-W/2)<.335+r*.4: continue
            if all((x-a)**2+(z-b)**2>(r+c+.002)**2 for a,b,c in P): P.append((x,z,r))
    for x,z,r in P:
        y=D-R.uniform(0,.085); N=22; ph=R.uniform(0,6); q=[r*(1+.035*sin(2*i*2*pi/N+ph)+.02*sin(5*i*2*pi/N+ph)) for i in range(N)]
        def rg(y,k): return [(x+q[i]*k*cos(i*2*pi/N),y,z+q[i]*k*sin(i*2*pi/N)) for i in range(N)]
        loft([rg(y,1),rg(D+.03,1)],BARK); loft([rg(y-.003,.93),rg(y+.01,.93)],END,False,0,1,(y,z,x))
    # 껍질 통나무판 (전체 높이) 과 후광
    box(W/2-.34,D-.0,0,W/2+.34,D+.02,H+.1,DARK)
    n=50; L=[];p=[R.uniform(0,6) for _ in range(4)]
    for j in range(n+1):
        t=j/n; z=H*1.02*t; wl=.225+.03*sin(t*6+p[0])+.012*sin(t*19+p[1]); wr=.235+.032*sin(t*5+p[2])+.012*sin(t*23+p[3]); K=16
        L.append([(W/2-wl+(wl+wr)*i/K,D-.09-.085*sin(pi*i/K)**.6*(1+.10*sin(i*2.1+t*9)+.07*sin(t*40+i)),z) for i in range(K+1)]+[(W/2+wr-.03,D-.06,z),(W/2-wl+.03,D-.06,z)])
    loft(L,BARK)
    for x in(-.17,.17): box(W/2+x-.012,D-.035,.1,W/2+x+.012,D-.02,H-.02,GLOW,0)
    # 통판 벤치·등받이
    for s in(1,-1):
        a=lambda q:q if s==1 else W-q
        x0,x1=sorted((a(.05),a(.60))); slab(x0,x1,0-.3,D-.12,.36,.475,s)
        for y in(.15,.95,1.62):
            for z,r in((.09,.088),(.265,.088)): log((a(.08),y,z),(a(.47),y,z),r,BARK,20,4,.05); 
            for z in(.09,.265): cx=a(.473); N=20; loft([[(cx+q*s,y+.08*cos(i*2*pi/N),z+.08*sin(i*2*pi/N)) for i in range(N)] for q in(-.01,.006)],END,False,0,0,(cx,y,z)) 
        box(a(.36),0,.342,a(.375),D-.2,.356,GLOW,0)
        # 등받이: 기울인 통판
        n=40; q=[];p=[R.uniform(0,6) for _ in range(2)]
        for j in range(n+1):
            t=j/n; y=-.3+(D-.17)*t+.0; top=.99+.035*sin(t*6+p[0])+.012*sin(t*21+p[1]); q.append([(a(.155),y,.60),(a(.21),y,.60),(a(.155),y,top),(a(.135),y,top+.012),(a(.10),y,top)])
        loft(q,SLAB,False); box(a(.075),0,.72,a(.085),D-.3,.735,GLOW,0)
        for y in(.3,1.45): box(a(.05),y,.7,a(.13),y+.05,.8,DARK)
    # 스토브
    x,y=W/2,D-.52; loft([[(x+.30*cos(i*2*pi/9+.2)*(1+.07*sin(i*3)),y+.27*sin(i*2*pi/9+.2),z) for i in range(9)] for z in(0,.09)],BAS,False,.012)
    cyl(x,y,.10,.66,.185,IRON,48,.006)
    for i in range(28): a=i*2*pi/28; box(x+.196*cos(a)-.005,y+.196*sin(a)-.005,.13,x+.196*cos(a)+.005,y+.196*sin(a)+.005,.70,IRON,0)
    arc(x,y,.185,.208,0,360,.67,.695,BRASS); box(x-.085,y-.192,.24,x+.085,y-.18,.40,FIRE,0); rocks(x,y,.68,.165,80)
    bucket(.36,1.42,.475)
    lamp((W/2,D-.75,2.1),(W/2,D-.1,.9),16); lamp((W/2,.7,2.15),(W/2,1.5,.5),10,ang=80); fill((W/2,-.9,2.0),(W/2,1.6,.7),1.4,.6,15)
    return (W/2+.10,-1.12,1.22),(W/2-.01,D,1.06),20
# ---------- 09 환 ----------
def hwan():
    W=1.8; r=.9; cx,cy=.9,.9; sp=1.98; H=2.38
    cyl(cx,cy,-.05,-.012,r+.1,SLATE,90); box(-.1,-.5,-.05,W+.1,cy,-.012,SLATE,0)
    for k in range(9):   # 방사형 돌바닥
        n=max(1,int(2*pi*(.05+.11*k)/.2)); q0=.11*k; o=R.uniform(0,360)
        for i in range(n): arc(cx,cy,max(q0,.002)+.003,q0+.107,o+360*i/n+.5,o+360*(i+1)/n-.5 if n>1 else o+359,-.012,R.uniform(0,.003),SLATE,0,8)
    # 물결 루버벽: 깊이가 파도처럼 변함
    def stave(x,y,dx,dy,d):
        t=Vector((-dy,dx,0)); u=Vector((dx,dy,0)); p=Vector((x,y,0)); h=.0165; q=[p+t*h,p-t*h,p-t*h+u*(d*.8),p-t*h*.55+u*d,p+t*h*.55+u*d,p+t*h+u*(d*.8)]
        loft([[(*c.xy,z) for c in q] for z in(0,sp+.02)],OAK,False,0,2)
    s=0; L=2*.9+pi*r+.8; k=0
    while s<L:
        d=.045+.036*sin(s*2*pi/.52)
        if s<1.3: x,y,dx,dy=W,-.4+s,-1,0
        elif s<1.3+pi*r: a=(s-1.3)/r; x,y,dx,dy=cx+r*cos(a),cy+r*sin(a),-cos(a),-sin(a)
        else: x,y,dx,dy=0,cy-(s-1.3-pi*r),1,0
        stave(x,y,dx,dy,d); s+=.0395
    arc(cx,cy,r+.0,r+.05,0,180,0,H,DARK); box(-.05,-.5,0,0,cy,H,DARK,0); box(W,-.5,0,W+.05,cy,H,DARK,0)
    # 동심원 계단 돔과 천창
    N=9
    for i in range(N):
        ro=r+.06-i*.072; z=sp+.0+i*.043; arc(cx,cy,ro-(.060 if i%2==0 and i else .085),ro,0,360,z,z+.045,OAK,.005,96)
        if i%2==0 and i: arc(cx,cy,ro-.071,ro-.061,0,360,z+.040,z+.046,GLOW,0,96)
    for x0,x1 in((-.1,W+.1),): box(x0,-.6,sp,x1,.02,sp+.05,OAK)
    for sx in(0,1):
        P=[(cx+(1 if sx else -1)*(r+.1),cy-(r+.1))]+[(cx+(1 if sx else -1)*(r+.066)*cos(pi/2*i/20),cy-(r+.066)*sin(pi/2*i/20)) for i in range(21)]; loft([[(a,b,z) for a,b in P] for z in(sp,sp+.05)],OAK,False,0,0)
    cyl(cx,cy,H+.02,H+.03,.34,PAPER,64); box(-.3,-.7,H+.06,W+.3,W+.3,H+.1,DARK,0)
    # 2단 적층 곡면 벤치
    def tier(ri,ro,zt,zb,a0=0,a1=180,lam=6):
        w=(ro-ri)/lam
        for i in range(lam): arc(cx,cy,ri+i*w+.0015,ri+(i+1)*w-.0015,a0,a1,zt-.075,zt,OAK,.009 if i==0 else .003,72)
        m=int((a1-a0)*pi/180*ri/.036)
        for i in range(m):
            a=math.radians(a0+(a1-a0)*(i+.5)/m); q=ri+.085+.022*sin(i*.55); x,y=cx+q*cos(a),cy+q*sin(a); cyl(x,y,zb,zt-.076,.0135,OAK,10)
        arc(cx,cy,ri+.12,ro,a0,a1,zb,zt-.08,DARK); arc(cx,cy,ri+.030,ri+.042,a0+1,a1-1,zt-.089,zt-.077,GLOW)
    tier(.36,r-.085,.46,0,38,180,7)
    for q in range(7): box(cx-r+.085,cy-.022,.012+q*.053,cx-.45,cy+.004,.012+q*.053+.048,OAK,.004)
    for i in range(5): # 부채처럼 휘는 등받이
        z=.70+i*.075; q=r-.155+.012*i; arc(cx,cy,q,q+.028,40+i*3,176-i*2,z,z+.058,OAK,.01,64)
    for d in(52,85,118,151,170): a=math.radians(d); x,y=cx+(r-.10)*cos(a),cy+(r-.10)*sin(a); cyl(x,y,.60,1.04,.013,BRASS,14)
    arc(cx,cy,r-.095,r-.088,42,174,.64,.655,GLOW)
    # 자연석 화덕 기둥
    x,y=W-.40,.62; z=.0
    for row in range(6):
        n=11; o=R.uniform(0,1); h=R.uniform(.085,.12)
        for i in range(n): a=(i+o)*2*pi/n; stone(x+.205*cos(a),y+.205*sin(a),z+h/2,.072,BAS,h/.144*1.05,1,1,.16,3)
        z+=h*.93
    cyl(x,y,0,z,.20,BAS); arc(x,y,.19,.262,0,360,z,z+.028,IRON,.004); cyl(x,y,z,z+.02,.2,IRON); rocks(x,y,z+.035,.17,85); 
    arc(x,y,.300,.318,0,360,.56,.58,OAK,.004)
    for i in range(6): a=i*pi/3+.3; cyl(x+.309*cos(a),y+.309*sin(a),0,.56,.008,BRASS,12)
    a=math.radians(163); bucket(cx+.56*cos(a),cy+.56*sin(a),.46)
    lamp((cx,cy,2.3),(cx,cy+.1,0),14,.2,110); lamp((x-.2,y-.25,1.95),(x,y,.5),9); lamp((cx-.3,.5,1.93),(cx-.4,W,.9),9,.05,70); lamp((cx+.3,.5,1.93),(cx+.45,W,.9),9,.05,70); fill((cx,-.8,1.9),(cx,1.4,.8),1.2,.6,7)
    return (cx-.10,-1.05,1.24),(cx+.02,W,1.17),19
# ---------- 10 채 ----------
def chae():
    W,D,eh,H=1.8,1.9,1.90,2.5; xc=W/2
    y=-.5; 
    while y<D: # 돌바닥
        h=R.uniform(.26,.36); x=0
        while x<W: w=min(R.uniform(.3,.6),W-x); w=W-x if W-x-w<.15 else w; box(x+.004,y+.004,-.04,x+w-.004,y+h-.004,R.uniform(-.002,.002),SLATE,.005); x+=w
        y+=h
    box(-.1,-.6,-.08,W+.1,D+.1,-.012,CLAY,0); box(-.12,-.6,0,0,D+.1,eh+.08,CLAY,0); box(W,-.6,0,W+.12,D+.1,eh+.08,CLAY,0)
    mesh([(a,b,c) for b in(D,D+.1) for a,c in((-.1,0),(W+.1,0),(W+.1,eh),(xc,H+.1),(-.1,eh))],[(0,1,2,3,4),(5,6,7,8,9)]+[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)],CLAY)
    for s in(0,1): x0=-.1 if s==0 else W+.1; mesh([(a,b,c) for b in(-.6,D+.1) for a,c in((x0,eh+.02),(xc,H+.08),(xc,H+.12),(x0,eh+.06))],[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],CLAY)
    y=-.35      # 서까래
    while y<D-.02:
        for s in(-1,1): log((xc+s*(xc+.06),y,eh+.0),(xc+s*.02,y,H+.0),.046,PINE,16,6,.05,.012,.040)
        y+=.215
    log((xc,-.5,H-.10),(xc,D+.02,H-.10),.075,OLD,24,10,.05)           # 마룻대
    for x in(.045,W-.045): log((x,-.5,eh-.045),(x,D,eh-.045),.072,OLD,24,10,.04)
    log((-.03,D-.10,eh-.07),(W+.03,D-.10,eh-.07),.082,OLD,28,20,.09,.085)  # 휜 대들보
    log((-.03,.62,eh-.05),(W+.03,.62,eh-.05),.07,OLD,28,20,.09,.12)
    for yy in(.62,D-.10): 
        log((xc,yy,eh+.05),(xc,yy,H-.15),.045,OLD,18,4,.03); loft([[(xc+a,yy+b,z) for a,b in((-.12,-.05),(.12,-.05),(.12,.05),(-.12,.05))] if z>eh+.30 else [(xc+a,yy+b,z) for a,b in((-.06,-.05),(.06,-.05),(.06,.05),(-.06,.05))] for z in(eh+.27,eh+.34,eh+.40)],OLD,False,.006)
    for x in(.065,W-.065):
        for yy in(.62,D-.07): box(x-.065,yy-.06,0,x+.065,yy+.06,eh-.05,OLD,.012)
    # 토석담 (와편·돌)
    z=.0; top=.90
    for k in range(4):
        h=.155; x=.12
        while x<W-.12: w=R.uniform(.15,.27); box(x+.005,D-R.uniform(.045,.065),z+.004,min(x+w,W-.12)-.005,D+.02,z+h-.004,GRAN,.014); x+=w
        z+=h
        for j in range(2):
            x=.12+R.uniform(0,.08); z+=.012
            while x<W-.13: w=R.uniform(.13,.2); box(x,D-.035,z,x+w-.012,D+.01,z+.019,TILE,.003); x+=w
            z+=.021
        z+=.006
    zt=z; box(.10,D-.10,zt,W-.10,D,zt+.06,OLD,.008)
    # 전폭 한지 살창 (아자살)
    x0,x1,z0,z1=.17,W-.17,zt+.10,eh-.19; box(x0,D-.02,z0,x1,D-.012,z1,PAPER,0)
    for a,b,c,d in((x0-.04,z0-.04,x1+.04,z0),(x0-.04,z1,x1+.04,z1+.04),(x0-.04,z0,x0,z1),(x1,z0,x1+.04,z1),(xc-.025,z0,xc+.025,z1)): box(a,D-.065,b,c,D-.012,d,PINE,.004)
    for s0,s1 in((x0,xc-.025),(xc+.025,x1)):
        w,h=s1-s0,z1-z0; bx=lambda a,b,c,d,y=.045:box(s0+a*w,D-y,z0+b*h,s0+c*w,D-.02,z0+d*h,PINE,.0015)
        t=.012/w; u=.012/h
        for f in(.12,.5,.88): bx(f-t/2,0,f+t/2,1)
        for f in(.14,.86): bx(0,f-u/2,1,f+u/2,.044)
        for f in(.32,.68): bx(.12,f-u/2,.88,f+u/2,.043)
        for f in(.31,.69): bx(f-t/2,.14,f+t/2,.32); bx(f-t/2,.68,f+t/2,.86); bx(f-t/2,.32,f+t/2,.68,.042)
        for f in(.5,): bx(0,f-u/2,.31,f+u/2,.041); bx(.69,f-u/2,1,f+u/2,.041)
    # 툇마루 벤치
    for s in(1,-1):
        a=lambda q:q if s==1 else W-q
        def b(x0,y0,z0,x1,y1,z1,m,bev=.005,ax=None): u,v=sorted((a(x0),a(x1))); return box(u,y0,z0,v,y1,z1,m,bev,ax)
        b(.475,-.4,.365,.565,D-.13,.48,PINE,.014)
        y=-.35
        while y<D-.15: w=R.uniform(.13,.2); e=min(y+w,D-.13); b(.0,y+.0015,.44,.474,e-.0015,.476,PINE,.003,0); y+=w
        for yy in(.02,.80,1.56): b(.43,yy,.10,.53,yy+.10,.37,OLD,.01); stone(a(.48),yy+.05,.045,.10,GRAN,.6,1.05,1.05,.1,3)
        b(.40,-.4,.352,.412,D-.14,.364,GLOW,0); b(.0,-.4,0,.10,D-.1,.44,CLAY,0)
        # 등받이: 머름판
        for u,v in((-.4,.55),(.70,D-.13)):
            b(.075,u,.90,.125,v,.955,PINE,.010); b(.08,u,.60,.12,v,.645,PINE,.008); n=max(2,round((v-u)/.30)); w=(v-u)/n
            for k in range(n+1): q=min(u+k*w,v-.04); b(.08,q,.645,.118,q+.04,.90,PINE,.005)
            for k in range(n): b(.086,u+k*w+.04,.645,.104,u+(k+1)*w,.90,PINE,.002)
        b(.012,-.4,.565,.022,D-.14,.578,GLOW,0)
    # 돌 화덕
    x,yy=xc,D-.42; loft([[(x+u*1.0,yy+v,z) for u,v in((-.25,-.27),(.24,-.28),(.27,.2),(-.27,.21))] for z in(0,.10)],GRAN,False,.02)
    z=.10
    for row in range(5):
        h=.098
        for sx in(-1,1):
            for j in range(3): c=x+sx*.19; box(c-.03,yy-.205+j*.135,z+.004,c+.03,yy-.205+j*.135+.128,z+h-.004,GRAN,.012)
        for j in range(3):
            if not(j==1 and row in(1,2)): box(x-.157+j*.107,yy-.212-R.uniform(0,.008),z+.004,x-.157+j*.107+.1,yy-.165,z+h-.004,GRAN,.012)
        z+=h
    box(x-.165,yy-.17,.10,x+.165,yy+.17,z,IRON,0); box(x-.055,yy-.185,.215,x+.055,yy-.172,.38,FIRE,0); box(x-.215,yy-.225,z,x+.215,yy+.2,z+.03,IRON,.004); rocks(x,yy,z+.045,.165,85,True)
    bucket(.30,1.42,.476)
    for s in(.065,W-.065): box(s-.012,-.4,eh+.026,s+.012,D-.2,eh+.036,GLOW,0)
    lamp((xc,.9,2.25),(xc,1.5,.4),12,.08,90); lamp((xc,1.0,1.85),(xc,D,.5),7,.05,75); fill((xc,-.9,2.0),(xc,1.5,.8),1.2,.6,8)
    return (xc+.08,-1.10,1.24),(xc-.01,D,1.16),19
# ========== 나머지 7안 ==========
HINO=wood('hinoki',(.36,.21,.11),(.53,.35,.20),(.64,.46,.29),.5,(.88,1.1)); ASPEN=wood('aspen',(.42,.29,.18),(.58,.43,.29),(.68,.54,.39),.5,(.9,1.08))
RED=wood('red',(.075,.018,.009),(.17,.045,.02),(.27,.085,.04),.42,(.85,1.15)); BRICK=rock('brick',(.13,.035,.02),(.30,.095,.055),16,.85,.005,(.55,1.25)); MORT=rock('mortar',(.09,.075,.065),(.16,.14,.12),20)
COPPER=flat('copper',(.48,.20,.09),.28,1); BLACKT=rock('blackt',(.012,.012,.013),(.035,.034,.034),6,.22,.002,(.7,1.4))
GLAZE=rock('glaze',(.05,.018,.008),(.20,.075,.028),7,.13,.003,(.45,1.6))
def terr():
    m,n,l,b=nodes('terr'); a=attr(n); v=n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=85; l.new(a,v.inputs['Vector'])
    bw=n.new('ShaderNodeSeparateColor'); l.new(v.outputs['Color'],bw.inputs[0]); c=ramp(n,l,bw.outputs[0],[(0,(.16,.145,.13)),(.45,(.25,.225,.195)),(.8,(.33,.30,.26)),(.97,(.50,.46,.40))])
    l.new(vary(n,l,c,.8,1.15),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.75; bump(n,l,b,bw.outputs[0],.5,.005); return m
TERR=terr()
def shell(W,D,H,m=None,ceil=True):
    m=m or DARK
    box(-.12,-.6,-.1,W+.12,D+.12,-.03,DARK,0); box(-.12,-.6,0,-.05,D+.1,H+.1,m,0); box(W+.05,-.6,0,W+.12,D+.1,H+.1,m,0); box(-.12,D+.05,0,W+.12,D+.12,H+.1,m,0)
    if ceil: box(-.12,-.6,H+.06,W+.12,D+.12,H+.1,DARK,0)
def vb(side,W,D,H,m,wr=(.09,.13),dr=(.02,.02),z0=0,cut=None,bev=.003):
    """세로 판재 벽. cut(중심)=판재 시작 높이"""
    q=0 if side=='b' else -.57; e=W if side=='b' else D
    while q<e-.005:
        w=min(R.uniform(*wr),e-q); d=R.uniform(*dr); zz=cut(q+w/2) if cut else z0
        if side=='b': box(q+.0015,D-d,zz,q+w-.0015,D+.05,H,m,bev)
        elif side=='l': box(-.05,q+.0015,zz,d,q+w-.0015,H,m,bev)
        else: box(W-d,q+.0015,zz,W+.05,q+w-.0015,H,m,bev)
        q+=w
def bench(x0,y0,x1,y1,zt,zb,face,m,nose=.085,base='slat',lit=True):
    """face: 앉아서 바라보는 쪽"""
    ax=1 if face[0]=='x' else 0; s=1 if face[1]=='+' else -1
    d0,d1=((x0,x1) if ax else (y0,y1)); l0,l1=((y0,y1) if ax else (x0,x1)); f,bk=(d1,d0) if s>0 else (d0,d1); w=abs(d1-d0)
    def P(a,b,l,k,za,zc,mm,bv=.004): # a,b 앞면에서 안쪽 거리
        u,v=sorted((f-s*a,f-s*b)); return box(u,l,za,v,k,zc,mm,bv) if ax else box(l,u,za,k,v,zc,mm,bv)
    P(0,.09,l0,l1,zt-nose,zt,m,.012); n=max(1,round((w-.095)/.088)); p=(w-.095)/n
    for i in range(n): P(.095+i*p,.095+(i+1)*p-.006,l0,l1,zt-.035,zt-.001,m)
    if base=='slat':
        P(.10,w,l0+.02,l1-.0,zb,zt-.05,DARK,0); q=l0+.01
        while q<l1-.03: P(.07,.10,q,q+.026,zb,zt-nose-.004,m,.003); q+=.044
    elif base=='board':
        P(.09,w,l0+.02,l1,zb,zt-.05,DARK,0); k=max(2,round((zt-nose-zb)/.085)); h=(zt-nose-.018-zb)/k
        for i in range(k): P(.065,.09,l0,l1,zb+i*h+.003,zb+(i+1)*h-.003,m,.003)
    if lit: P(.045,.057,l0+.02,l1-.02,zt-nose-.012,zt-nose-.002,GLOW,0)
def strata(a0,a1,zt,put,m,hr=(.03,.085),lr=(.12,.42),dr=(.0,.05)):
    z=0
    while z<zt-.004:
        h=min(R.uniform(*hr),zt-z); q=a0
        while q<a1-.004:
            w=min(R.uniform(*lr),a1-q); w=a1-q if a1-q-w<.06 else w; put(q+.0015,q+w-.0015,z+.0015,z+h-.0015,R.uniform(*dr),m); q+=w
        z+=h
def tiles(W,D,m,s=.3,off=0,y0=-.5):
    y=y0; k=0
    while y<D:
        x=-(k%2)*off*s
        while x<W: 
            u,v=max(x,0),min(x+s,W)
            if v-u>.01: box(u+.002,y+.002,-.03,v-.002,min(y+s,D)-.002,R.uniform(-.0008,.0008),m,.003)
            x+=s
        y+=s; k+=1
def cage(x,y,r,h):  # 돌 채운 철망 스토브
    cyl(x,y,0,.05,r+.02,IRON,48,.005); cyl(x,y,.05,h-.02,r*.62,IRON,32)
    z=.09
    while z<h-.02:
        n=int(2*pi*r/.085); o=R.uniform(0,1)
        for i in range(n): a=(i+o)*2*pi/n; stone(x+(r-.045)*cos(a),y+(r-.045)*sin(a),z,R.uniform(.043,.055),BAS)
        z+=.074
    for i in range(30): a=i*2*pi/30; cyl(x+(r+.012)*cos(a),y+(r+.012)*sin(a),.04,h,.0045,IRON,8)
    for z in(.06,h*.5,h-.01): arc(x,y,r+.004,r+.022,0,360,z,z+.016,IRON,0,48)
    rocks(x,y,h-.03,r-.04,60)
def rail(x0,y0,x1,y1,z,m):
    for x in(x0,x1):
        for y in(y0,y1): box(x-.017,y-.017,0,x+.017,y+.017,z,m,.004)
    for zz in(z,z*.52):
        for y in(y0,y1): box(x0-.02,y-.014,zz-.045,x1+.02,y+.014,zz,m,.005)
        for x in(x0,x1): box(x-.014,y0,zz-.045,x+.014,y1,zz,m,.005)
# ---------- 02 돌벽 ----------
def dol():
    W,D,H=2.2,2.0,2.2; shell(W,D,H); tiles(W,D,SLATE,.42,.5)
    # 켜쌓기 현무암, 뒷벽에 돌 감실
    nx0,nx1,nz0,nz1=.98,1.62,1.34,1.62
    def back(a,b,z0,z1,d,m):
        if b>nx0 and a<nx1 and z1>nz0 and z0<nz1:
            if a<nx0-.03: box(a,D-d,z0,nx0,D+.05,z1,m,.005)
            if b>nx1+.03: box(nx1,D-d,z0,b,D+.05,z1,m,.005)
        else: box(a,D-d,z0,b,D+.05,z1,m,.005)
    strata(0,W,H,back,BASW,dr=(.005,.075)); strata(-.57,D,H,lambda a,b,z0,z1,d,m:box(-.05,a,z0,d,b,z1,m,.005),BASW,dr=(.005,.075))
    box(nx0-.09,D-.10,nz1-.005,nx1+.09,D+.05,nz1+.10,GRAN,.014); box(nx0-.05,D-.11,nz0-.05,nx1+.05,D+.05,nz0,GRAN,.012); box(nx0+.02,D+.02,nz1-.03,nx1-.02,D+.035,nz1-.015,GLOW,0)
    for k,x in enumerate((1.12,1.24,1.47)): stone(x,D-.03,nz0+.035,.045-.004*k,GRAN,.75,sub=3)
    vb('r',W,D,H,HINO,(.10,.10),(.02,.02))
    # 히노키 천장과 굵은 보, 뒷벽을 훑는 빛
    x=0
    while x<W: box(x+.002,-.57,H+.0,x+.108,D-.13,H+.03,HINO,.003); x+=.11
    for y in(.05,.62,1.19): box(0,y,H-.13,W,y+.13,H+.0,HINO,.010)
    box(0,D-.165,H-.12,W,D-.13,H+.03,HINO,.006); box(.02,D-.125,H-.02,W-.02,D-.11,H-.005,GLOW,0); box(.0,D-.13,H+.03,W,D,H+.06,DARK,0)
    # 2단 벤치 (통부재)
    bench(W-1.12,-.57,W-.58,D-.09,.44,0,'x-',HINO,.11,'board'); bench(W-.58,-.57,W,D-.09,.88,.44,'x-',HINO,.11,'board')
    for z in(1.12,1.25): box(W-.13,-.57,z,W-.085,D-.12,z+.10,HINO,.012)
    for y in(.2,1.0,1.75): box(W-.09,y,1.10,W-.02,y+.05,1.37,OAK,.004)
    box(W-.035,-.57,1.07,W-.022,D-.12,1.083,GLOW,0)
    x,y=.47,D-.50; loft([[(x+u,y+v,z) for u,v in((-.36,-.33),(.33,-.35),(.36,.33),(-.34,.35))] for z in(0,.07)],GRAN,False,.02); cage(x,y,.21,.92)
    box(.80,D-.75,.0,.845,D-.12,.62,HINO,.006); box(.78,D-.77,.62,.865,D-.10,.665,HINO,.01)
    bucket(1.28,1.45,.44)
    lamp((.55,.9,2.1),(x,y,.6),10); lamp((.9,.8,2.1),(.02,.9,.9),12,.05,75); lamp((1.5,.45,2.02),(1.6,1.2,.6),8,.05,90); fill((1,-.5,1.95),(1.1,1.6,.7),1.4,.6,11)
    return (.98,-1.12,1.24),(1.10,D,1.08),19.5
# ---------- 03 타일 화덕 ----------
def tile():
    W,D,H=2.1,2.0,2.25; shell(W,D,H+.1); bpy.data.objects.remove(C.objects[-2]); tiles(W,D,GLAZE,.10,0); box(0,D,-.05,W,D+.6,-.002,GLAZE,0)
    cx,r,sp=.78,.45,1.30       # 아치 감실(반원통+반구)
    cut=lambda x:sp+math.sqrt(max(0,(r+.035)**2-(x-cx)**2)) if abs(x-cx)<r+.035 else 0
    q=0
    while q<W:
        w=.07; z0=cut(q+w/2); box(q+.0015,D-.03,z0,q+w-.0015,D+.0,H,CEDAR,.005); q+=w
    n=26; s=pi*r/n
    def tl(a,e,z,w,h):
        # 방위 a, 고도 e 의 타일 한 장
        d=Vector((cos(a)*cos(e),sin(a)*cos(e),sin(e))); t=Vector((-sin(a),cos(a),0)); u=d.cross(t); rr=r+R.uniform(-.003,.003); tw=R.uniform(-.03,.03)
        c=Vector((cx,D,z))+d*rr; i=-(d+t*tw+u*R.uniform(-.03,.03)).normalized()
        loft([[tuple(c+t*(sx*w/2)*k+u*(sz*h/2)*k+i*o) for sx,sz in((-1,-1),(1,-1),(1,1),(-1,1))] for o,k in((-.02,1),(.004,1),(.008,.9))],GLAZE,False)
    z=s/2
    while z<sp:
        for i in range(n): tl((i+.5)*pi/n,0,z,s-.004,s-.004)
        z+=s
    for k in range(int(pi/2*r/s)):
        e=(k+.5)*s/r; m=max(2,round(pi*r*cos(e)/s))
        for i in range(m): tl((i+.5)*pi/m,e,sp,pi*r*cos(e)/m-.004,s-.004)
    arc(cx,D,r+.022,r+.06,0,180,0,sp,MORT); 
    rs=[]
    for i in range(41): # 구리 아치 테두리
        a=pi*i/40; rs.append([(cx-(r+q)*cos(a),D+y,sp+(r+q)*sin(a)) for q,y in((-.012,-.05),(.095,-.05),(.095,.0),(-.012,.0))])
    rs=[[(x,y,0) for x,y,z in rs[0]]]+rs+[[(x,y,0) for x,y,z in rs[-1]]]; loft(rs,COPPER,False,.004)
    # 천장: 휜 삼나무 루버
    N=30
    for i in range(N):
        t=(i+.5)/N; x=W*t; z=H-.30*(2*t-1)**2; box(x-.024,-.57,z-.02,x+.024,D-.005,z+.05,CEDAR,.005)
    for x in(.0,W): box(x-.03,-.57,1.88,x+.03,D,1.93,CEDAR,.006)
    for x in(.022,W-.022): box(x-.006,-.57,1.935,x+.006,D-.05,1.945,GLOW,0)
    # 왼벽: 아치문, 타일 굽도리
    y0,y1,sz=.42,1.10,1.52; yc=(y0+y1)/2; rr=(y1-y0)/2
    vb('l',W,D,1.98,CEDAR,(.07,.07),(.02,.02),cut=lambda y:sz+math.sqrt(max(0,rr*rr-(y-yc)**2)) if abs(y-yc)<rr else 0); vb('r',W,D,1.98,CEDAR,(.07,.07),(.02,.02))
    def ring(q0,q1,xa,xb,m):
        g=[(yc-cos(pi*i/36),sin(pi*i/36)) for i in range(37)]; L=[[(xa,yc+(c-yc)*q0,sz+s_*q0),(xb,yc+(c-yc)*q0,sz+s_*q0),(xb,yc+(c-yc)*q1,sz+s_*q1),(xa,yc+(c-yc)*q1,sz+s_*q1)] for c,s_ in g]
        loft([[(a,b,0) for a,b,c in L[0]]]+L+[[(a,b,0) for a,b,c in L[-1]]],m,False,.004)
    ring(rr-.075,rr+.045,-.02,.055,COPPER); ring(rr-.155,rr-.075,-.02,.030,OLD)
    P=[(yc-(rr-.15)*cos(pi*i/30),sz+(rr-.15)*sin(pi*i/30)) for i in range(31)]+[(yc+rr-.15,.0),(yc-rr+.15,.0)]; loft([[(x,a,b) for a,b in P] for x in(-.03,-.02)],flat('glass',(1,.55,.25),.3,0,.55),False)
    for z in(.5,1.0,1.5): box(-.02,y0+.12,z,.018,y1-.12,z+.022,OLD,.003)
    log((.09,y0+.12,.92),(.09,y0+.12,1.30),.014,COPPER,14,3,0)
    # 벤치
    bench(W-1.05,-.57,W-.55,D-.04,.44,0,'x-',CEDAR,.10); bench(W-.55,-.57,W,D-.04,.88,.44,'x-',CEDAR,.10)
    for k in range(3): box(W-.13+k*.012,-.57,1.08+k*.10,W-.095+k*.012,D-.06,1.165+k*.10,CEDAR,.012)
    box(W-.035,-.57,1.05,W-.024,D-.06,1.062,GLOW,0)
    # 통나무 껍질 화덕 + 구리 원판
    y=D-.17; Nn=40; rs=[]
    for j in range(9):
        t=j/8; rs.append([(cx+.255*(1+.03*sin(5*i*2*pi/Nn+j)+.03*sin(11*i*2*pi/Nn)+.05*(1-t)**3)*cos(i*2*pi/Nn),y+.255*(1+.03*sin(5*i*2*pi/Nn+j)+.05*(1-t)**3)*sin(i*2*pi/Nn),.62*t) for i in range(Nn)])
    loft(rs,BARK); arc(cx,y,.20,.262,0,360,.62,.645,COPPER); cyl(cx,y,.60,.635,.2,IRON); rocks(cx,y,.65,.185,95)
    cyl(cx,y,1.42,1.434,.20,COPPER,64,.003); arc(cx,y,.196,.212,0,360,1.405,1.436,COPPER)
    for a in(.6,2.7,4.7): cyl(cx+.17*cos(a),y+.17*sin(a),1.43,1.72,.004,COPPER,8)
    log((.36,.50+D-1.1,0),(.36,.50+D-1.1,.40),.12,BARK,26,5,.05); cyl(.36,D-.60,.40,.408,.112,END,32); bucket(.36,D-.60,.408)
    lamp((cx,D-.62,1.9),(cx,D-.1,.8),9,.04,60); lamp((cx,D-.30,1.66),(cx,D,.9),3,.03,120); lamp((1.35,.7,2.0),(1.5,1.3,.6),10,.05,95); fill((1,-.5,1.95),(1.1,1.6,.7),1.4,.6,10)
    return (.98,-1.10,1.22),(1.04,D,1.10),19.5
# ---------- 04 빛 새는 벤치 ----------
def bit():
    W,D,H=2.1,2.0,2.2; shell(W,D,H); tiles(W,D,BLACKT,.35)
    # 벽: 짙은 판재 + 불규칙한 빛 틈
    def slit(side,e):
        q=-.57 if side!='b' else 0
        while q<e:
            w=min(.115,e-q); g=.014
            f=(lambda a,b,z0,z1,m,d0,d1:box(a,D-d1,z0,b,D-d0,z1,m,.002)) if side=='b' else ((lambda a,b,z0,z1,m,d0,d1:box(d0,a,z0,d1,b,z1,m,.002)) if side=='l' else (lambda a,b,z0,z1,m,d0,d1:box(W-d1,a,z0,W-d0,b,z1,m,.002)))
            f(q,q+w-g,0,H,DARK,-.04,.022)
            z=0; f(q+w-g,q+w,0,H,DARK,-.045,-.02)
            if R.random()<.62: c=R.uniform(1.30,1.95); h=R.uniform(.06,.34); f(q+w-g,q+w,c-h/2,min(c+h/2,H-.05),GLOW,-.02,.004); f(q+w-g,q+w,0,c-h/2,DARK,-.02,.02); f(q+w-g,q+w,min(c+h/2,H-.05),H,DARK,-.02,.02)
            else: f(q+w-g,q+w,0,H,DARK,-.02,.012)
            q+=w
    slit('b',W); slit('l',D); slit('r',D)
    # 깊은 격자 천장
    for i in range(8): x=W*i/7; box(x-.016,-.57,H-.16,x+.016,D,H+.02,DARK,.003)
    for i in range(9): y=-.4+.3*i; box(0,y-.016,H-.16,W,y+.016,H+.02,DARK,.003)
    box(-.05,-.5,H+.02,W+.05,D+.05,H+.05,OLD,0)
    for i,j in((2,3),(4,3),(1,5),(5,5),(3,6)): x=W*(i+.5)/7; y=-.4+.3*(j+.5); cyl(x,y,H+.0,H+.018,.026,GLOW,24)
    # 등불 벤치: 가로 살 사이로 빛이 샘
    LG=flat('lantern',(1,.60,.28),.5,0,2.6)
    def lant(x0,y0,x1,y1,zt,zb,face):
        bench(x0,y0,x1,y1,zt,zb,face,CEDAR,.05,'none',False); n=max(2,round((zt-.06-zb)/.075)); h=(zt-.055-zb)/n
        if face=='x+':
            box(x1-.10,y0,zb,x1-.09,y1,zt-.05,LG,0)
            for i in range(n): box(x1-.055,y0,zb+i*h+.011,x1-.02,y1,zb+(i+1)*h-.011,CEDAR,.005)
            for k in range(int((y1-y0)/.45)+1): box(x1-.088,y0+k*.45,zb,x1-.055,y0+k*.45+.045,zt-.05,DARK,0)
        else:
            box(x0,y0+.09,zb,x1,y0+.10,zt-.05,LG,0)
            for i in range(n): box(x0,y0+.02,zb+i*h+.011,x1,y0+.055,zb+(i+1)*h-.011,CEDAR,.005)
            for k in range(int((x1-x0)/.45)+1): box(x0+k*.45,y0+.055,zb,x0+k*.45+.045,y0+.088,zt-.05,DARK,0)
    lant(0,D-.52,W,D-.02,.90,.45,'y-'); lant(.0,-.57,.50,D-.52,.90,.45,'x+'); lant(.50,D-1.0,W,D-.52,.45,0,'y-'); lant(.50,.25,.95,D-1.0,.45,0,'x+')
    for z in(1.10,1.23): box(.10,D-.12,z,W-.08,D-.075,z+.09,CEDAR,.012); box(.075,-.57,z,.12,D-.12,z+.09,CEDAR,.012)
    # 붉은 벽돌 화덕
    x0,x1,y0,y1=W-.66,W-.06,.30,.90; z=0
    box(x0+.012,y0+.012,0,x1-.012,y1-.012,.70,MORT,0)
    for row in range(10):
        c=.018*(row==8)+.036*(row==9); a0,a1,b0,b1=x0-c,x1+c,y0-c,y1+c; o=(row%2)*.1
        for ax_,s0,s1 in((0,a0,a1),(1,b0,b1)):
            q=s0-o
            while q<s1:
                u,v=max(q,s0),min(q+.196,s1)
                if v-u>.03:
                    for e in(0,1):
                        jj=R.uniform(0,.006)
                        if ax_==0: yy=(b0-jj,b0+.09) if e==0 else (b1-.09,b1+jj); box(u+.004,yy[0],z+.004,v-.004,yy[1],z+.066,BRICK,.006)
                        else: xx=(a0-jj,a0+.09) if e==0 else (a1-.09,a1+jj); box(xx[0],u+.004,z+.004,xx[1],v-.004,z+.066,BRICK,.006)
                q+=.2
        z+=.07
    rocks((x0+x1)/2,(y0+y1)/2,.70,.235,150,True); bucket(1.55,D-.76,.45)
    lamp((1.75,.5,2.0),((x0+x1)/2,(y0+y1)/2,.6),11,.05,55); lamp((1.0,.9,2.1),(1.0,1.5,.8),8,.05,100); fill((1,-.5,1.95),(1.1,1.6,.7),1.4,.6,11)
    return (1.12,-1.10,1.32),(1.02,D,1.04),19
# ---------- 05 띠창 ----------
def tti():
    W,D=1.8,2.0; h0,h1=2.35,2.02; H=2.35; shell(W,D,H+.1,DARK); 
    for i in range(6): box(W*i/6+.002,-.5,-.03,W*(i+1)/6-.002,D,0,OLD,.003)
    zb,zt=1.34,1.80     # 왼벽~뒷벽을 감는 띠창
    # 창 아래/위 벽: 굵은 가로 통목
    def course(z0,z1,side):
        z=z0
        while z<z1-.01:
            h=min(.142,z1-z); d=.03
            if side=='l': box(-.05,-.57,z+.002,d,D,z+h-.002,OLD,.014)
            if side=='b': box(0,D-d,z+.002,W,D+.05,z+h-.002,OLD,.014)
            if side=='r': box(W-d,-.57,z+.002,W+.05,D,z+h-.002,OLD,.014)
            z+=h
    course(0,zb,'l'); course(0,zb,'b'); course(0,H,'r'); course(zt,H,'l'); course(zt,H,'b')
    # 바깥 새벽 풍경
    m,n,l,b=nodes('sky'); g=n.new('ShaderNodeNewGeometry'); sp=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'],sp.inputs[0]); mr=n.new('ShaderNodeMapRange'); mr.inputs[1].default_value=1.5; mr.inputs[2].default_value=3.3; l.new(sp.outputs[2],mr.inputs[0])
    l.new(ramp(n,l,mr.outputs[0],[(0,(.85,.42,.26)),(.4,(.36,.36,.50)),(1,(.05,.13,.36))]),b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1.7; b.inputs['Base Color'].default_value=(0,0,0,1)
    for o in [q for q in C.objects if len(q.data.vertices)==8 and q.data.materials[0]==DARK]: # 창 뒤를 막는 외벽 제거
        xs=[v.co.x for v in o.data.vertices]; ys=[v.co.y for v in o.data.vertices]
        if max(xs)<=-.04 or min(ys)>=D+.04: bpy.data.objects.remove(o)
    box(-3,-1,0,-2.95,D+3,4,m,0); box(-3,D+3,0,W+3,D+3.05,4,m,0)
    for k,(d,c,zz) in enumerate(((2.4,(.10,.15,.27),1.62),(1.8,(.045,.075,.15),1.50),(1.2,(.014,.024,.05),1.38))):
        M=flat('ridge%d'%k,c,1,0,.55); p=[R.uniform(0,6) for _ in range(3)]; f=lambda t:zz+.10*sin(t*2.1+p[0])+.05*sin(t*5.3+p[1])+.018*sin(t*14+p[2])
        n_=60; loft([[(-3+(W+6)*i/n_,D+d,0),(-3+(W+6)*i/n_,D+d+.02,0),(-3+(W+6)*i/n_,D+d+.02,f(i*.1)),(-3+(W+6)*i/n_,D+d,f(i*.1))] for i in range(n_+1)],M,False)
        loft([[(-d,-1+(D+4)*i/n_,0),(-d-.02,-1+(D+4)*i/n_,0),(-d-.02,-1+(D+4)*i/n_,f(9+i*.1)),(-d,-1+(D+4)*i/n_,f(9+i*.1))] for i in range(n_+1)],M,False)
    # 창대·인방·세로 살
    for z0,z1,e in((zb-.05,zb+.012,.11),(zt-.012,zt+.05,.07)): box(-.08,-.57,z0,e,D+.08,z1,PINE,.008); box(0,D-e,z0,W,D+.08,z1,PINE,.008)
    for x in(.60,1.20): box(x-.014,D-.02,zb,x+.014,D+.05,zt,PINE,.004)
    for y in(.0,.66,1.32): box(-.05,y-.014,zb,.02,y+.014,zt,PINE,.004)
    box(-.05,D-.02,zb,.02,D+.05,zt,PINE,.004); box(W-.06,D-.05,0,W,D,H,OLD,.006)
    # 한쪽으로 흐르는 천장: 깊은 서까래
    def ce(x): return 1.92+(H-1.92)*(x/W)
    y=-.4
    while y<D: mesh([(x,yy,z) for yy in(y,y+.05) for x,z in((0,ce(0)),(W,ce(W)),(W,ce(W)+.15),(0,ce(0)+.15))],[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],CEDAR,.004); y+=.155
    mesh([(x,yy,z) for yy in(-.5,D+.05) for x,z in((-.06,ce(0)+.10),(W+.06,ce(W)+.12),(W+.06,ce(W)+.2),(-.06,ce(0)+.2))],[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],OLD)
    # 높은 통벤치와 디딤단
    slab(W-.62,W-.02,-.57,D-.05,.70,.83,-1,SLAB,.03)
    for y in(.05,.85,1.70): box(W-.52,y,0,W-.05,y+.12,.70,OLD,.012)
    bench(W-.98,-.3,W-.60,D-.30,.38,0,'x-',PINE,.09,'none'); 
    for y in(-.2,.6,1.5): box(W-.92,y,0,W-.62,y+.10,.30,OLD,.01)
    box(W-.53,-.57,.683,W-.518,D-.1,.697,GLOW,0)
    for k in range(3): box(W-.10+.014*k,-.57,1.02+k*.115,W-.055+.014*k,D-.12,1.12+k*.115,PINE,.012)
    box(W-.045,-.57,.99,W-.034,D-.12,1.002,GLOW,0)
    # 스토브
    x,y=.42,D-.46; box(x-.27,y-.28,0,x+.27,y+.28,.05,SLATE,.008); box(x-.18,y-.18,.09,x+.18,y+.18,.74,IRON,.01)
    for i in range(12): box(x-.187,y-.187,.13+i*.05,x+.187,y+.187,.145+i*.05,IRON,.002)
    rocks(x,y,.75,.155,80,True); rail(x-.29,y-.30,x+.29,y+.30,.80,PINE); bucket(W-.36,1.45,.83)
    lamp((.75,.9,1.95),(x,y,.5),7,.05,60); lamp((1.2,.8,2.05),(1.35,1.2,.6),8,.05,90); fill((.9,-.5,1.95),(1,1.6,.7),1.2,.6,8); fill((-.5,.8,1.9),(1.4,.9,.8),1.6,.5,5,(.35,.55,1)); fill((.9,D+.6,1.9),(.9,.6,.7),1.4,.5,4,(.35,.55,1))
    return (.92,-1.10,1.30),(.84,D,1.20),19
# ---------- 06 슬랫 ----------
def seul():
    W,D,H=2.1,2.1,2.2; shell(W,D,H); tiles(W,D,BLACKT,.30,.5)
    # 붉은 원목 대판 + 청동 줄눈
    for i in range(3): x=W*i/3; box(x+.005,D-.02,0,x+W/3-.005,D+.05,H,RED,.004,2)
    for s in(0,1):
        for i in range(4): y=-.5+.65*i; box(-.05 if s==0 else W-.02,y+.005,0,.02 if s==0 else W+.05,y+.645,H,RED,.004,2)
    for i in(1,2): box(W*i/3-.004,D-.026,0,W*i/3+.004,D,H,BRASS,0)
    # 물결 천장
    n=52
    for i in range(n):
        x=W*(i+.5)/n; rs=[]
        for j in range(25): y=-.57+(D+.44)*j/24; z=H-.13+.075*sin(y*3.0+.6)+.05*sin(x*3.2+y*1.1); rs.append([(x-.011,y,z),(x+.011,y,z),(x+.011,y,z+.085),(x-.011,y,z+.085)])
        loft(rs,ASPEN,False,0,1)
    for y in(.55,1.45): box(.1,y,H+.02,W-.1,y+.012,H+.03,GLOW,0)
    # 왼쪽 누움 벤치: 몸 곡선을 따라 휘는 가로 살
    def prof(t): # t:앞(0)~뒤(1) → (y,z)
        K=[(-.35,.40),(.05,.42),(.42,.60),(.80,.47),(1.12,.44),(1.42,.62),(1.66,.88),(1.76,1.02)]
        u=t*(len(K)-1); i=min(int(u),len(K)-2); f=u-i; p=[Vector((*K[max(0,min(len(K)-1,i+k))],0)) for k in(-1,0,1,2)]
        return .5*((2*p[1])+(p[2]-p[0])*f+(2*p[0]-5*p[1]+4*p[2]-p[3])*f*f+(3*p[1]-p[0]-3*p[2]+p[3])*f**3)
    pts=[prof(i/300) for i in range(301)]; acc=0; last=pts[0]
    for i in range(1,300):
        acc+=(pts[i]-pts[i-1]).length
        if acc>=.047:
            acc=0; t=(pts[i+1]-pts[i-1]).normalized(); nn=Vector((-t.y,t.x,0)); c=pts[i]
            q=[c+t*a+nn*b_ for a,b_ in((-.019,-.024),(.019,-.024),(.019,.0),(-.019,.0))]; loft([[(x,p.x,p.y) for p in q] for x in(.03,.72)],ASPEN,False,.005)
    for x in(.09,.63): # 옆 갈비대
        L=[[(x,p.x,max(p.y-.075,0)),(x+.03,p.x,max(p.y-.075,0)),(x+.03,p.x,p.y-.024),(x,p.x,p.y-.024)] for p in pts[::6]]; loft(L,ASPEN,False)
    for y,z in((.05,.35),(.85,.38),(1.30,.46)): box(.12,y,0,.16,y+.05,z,ASPEN,.004); box(.60,y,0,.64,y+.05,z,ASPEN,.004)
    for y0,y1 in((-.3,1.2),): box(.34,y0,.05,.352,y1,.062,GLOW,0)
    # 뒤쪽 앉음 벤치
    bench(.76,D-.56,W-.03,D-.03,.46,0,'y-',ASPEN,.07,'none')
    for i in range(9): z=.70+i*.045; y=D-.13+.012*i*0+.03*sin(i/8*pi); box(.80,y-.012,z,W-.08,y+.016,z+.028,ASPEN,.006)
    for x in(.95,1.4,1.85): box(x,D-.10,.66,x+.03,D-.02,1.12,ASPEN,.004); box(x,D-.50,0,x+.04,D-.10,.40,ASPEN,.004)
    box(.80,D-.034,.62,W-.08,D-.024,.632,GLOW,0); box(.8,D-.40,.05,W-.05,D-.39,.062,GLOW,0)
    # 돌 가득한 낮은 스토브
    x0,y0,x1,y1=W-.68,.42,W-.12,.98; box(x0+.04,y0+.04,.0,x1-.04,y1-.04,.40,IRON,.006)
    for i in range(12):
        q=x0+.03+i*(x1-x0-.06)/11; box(q-.004,y0+.028,.03,q+.004,y0+.034,.60,IRON,0); r_=y0+.03+i*(y1-y0-.06)/11; box(x0+.028,r_-.004,.03,x0+.034,r_+.004,.60,IRON,0)
    for z in(.06,.13,.20,.27,.34,.41,.48,.55):
        for i in range(7): stone(x0+.08+i*.067,y0+.08,z,.042,BAS); stone(x0+.08,y0+.08+i*.067,z,.042,BAS)
    rocks((x0+x1)/2,(y0+y1)/2,.52,.205,130,True); rail(x0-.02,y0-.02,x1+.02,y1+.02,.68,ASPEN); bucket(1.28,D-.32,.46)
    lamp((1.4,.6,1.95),((x0+x1)/2,(y0+y1)/2,.5),8,.05,60); lamp((.7,.7,1.95),(.35,.9,.4),11,.05,95); lamp((1.3,1.2,1.95),(1.3,D,.9),9,.05,85); fill((1,-.5,1.95),(1.1,1.6,.7),1.4,.6,12)
    return (1.02,-1.10,1.30),(1.03,D,1.05),19
# ---------- 07 둥근 창 ----------
def bong():
    W,D,H=2.2,2.0,2.25; shell(W,D,H); 
    for i in range(12): box(W*i/12+.002,-.5,-.03,W*(i+1)/12-.002,D,0,OLD,.003)
    ph=[(1.10,1.55,.30),(.60,1.86,.13),(.47,1.36,.17),(1.63,1.30,.13),(1.70,1.78,.20),(.80,1.12,.08)]
    def half(f,a,b,wr=(.028,.058)):
        q=a
        while q<b-.01: w=min(R.uniform(*wr),b-q); f(q,q+w-.003,R.uniform(.030,.058)); q+=w
    def pole(x,y,dx,dy,w,d,z0,z1): # 둥근 등 각재
        L=[]; 
        for z in(z0,z1): L.append([(x+(-dy)*w/2*c+dx*d*s,y+dx*w/2*c+dy*d*s,z) for c,s in((-1,-.5),(1,-.5),(1,.35),(.72,.78),(.3,1),(-.3,1),(-.72,.78),(-1,.35))])
        loft(L,CEDAR,False,0,2)
    def bk(a,b,d):
        c=(a+b)/2; cuts=sorted((z-math.sqrt(q*q-(c-x)**2),z+math.sqrt(q*q-(c-x)**2)) for x,z,r in ph for q in[r+.03] if abs(c-x)<q); z=0
        for p,q in cuts+[(H,H)]:
            if p-z>.01: pole(c,D,0,-1,b-a,d,z,p)
            z=max(z,q)
    half(bk,0,W); half(lambda a,b,d:pole(0,(a+b)/2,1,0,b-a,d,0,H),-.57,D-.04); half(lambda a,b,d:pole(W,(a+b)/2,-1,0,b-a,d,0,H),-.57,D-.04)
    half(lambda a,b,d:box(a,-.57,H-d*.7,b,D,H+.04,CEDAR,.008),0,W)
    for x,z,r in ph: # 깔때기형 깊은 창틀
        L=[]
        for i in range(65): a=2*pi*i/64; L.append([(x+q*cos(a),D+y,z+q*sin(a)) for q,y in((r*.80,.03),(r*.98,-.10),(r+.012,-.115),(r+.042,-.115),(r+.05,-.10),(r+.05,.04))])
        loft(L,HINO,True,0,0); loft([[(x+r*.82*cos(2*pi*i/48),D+y,z+r*.82*sin(2*pi*i/48)) for i in range(48)] for y in(.02,.03)],PAPER,False)
        box(x-.007,D-.012,z-r*.86,x+.007,D+.01,z+r*.86,HINO,0) if r>.12 else None
        if r>.12: box(x-r*.86,D-.012,z-.007,x+r*.86,D+.01,z+.007,HINO,0)
    # 마주 보는 벤치: 끝을 둥글린 적층판
    for s in(1,-1):
        a=lambda q:q if s==1 else W-q
        w,ye,rr=.62,D-.10,.26; P=[(a(.03),-.57),(a(w),-.57)]+[(a(w-rr+rr*cos(pi/2*i/16)),ye-rr+rr*sin(pi/2*i/16)) for i in range(17)]+[(a(.03),ye)]
        for k in range(3): loft([[(x,y,z) for x,y in P] for z in(.365+k*.038,.402+k*.038)],HINO,False,.006,1)
        P2=[(a(.03),-.57),(a(w-.09),-.57)]+[(a(w-.09-rr+rr*cos(pi/2*i/16)),ye-.09-rr+rr*sin(pi/2*i/16)) for i in range(17)]+[(a(.03),ye-.09)]
        loft([[(x,y,z) for x,y in P2] for z in(0,.362)],DARK,False); 
        pts=[Vector((a(w-.085),-.57+.042*i,0)) for i in range(int((ye-rr-.09+.57)/.042))]+[Vector((a(w-.085-rr+rr*cos(t)),ye-.085-rr+rr*sin(t),0)) for t in[pi/2*i/9 for i in range(10)]]+[Vector((a(w-.09-rr-.042*i),ye-.085,0)) for i in range(1,7)]
        for p in pts: cyl(p.x,p.y,0,.362,.016,HINO,12)
        x0,x1=sorted((a(w-.055),a(w-.043))); box(x0,-.57,.353,x1,ye-rr-.03,.363,GLOW,0)
        for k in range(3): u,v=sorted((a(.075),a(.12))); log(((u+v)/2-s*.012*k,-.57,.70+k*.10),((u+v)/2-s*.012*k,D-.20,.70+k*.10),.043,HINO,20,3,0)
        u,v=sorted((a(.05),a(.062))); box(u,-.57,.61,v,D-.2,.622,GLOW,0)
    # 스토브와 둥근 난간
    x,y=W/2,D-.48; cyl(x,y,0,.06,.31,GRAN,64,.012); cage(x,y,.185,.84)
    for z in(.42,.86): arc(x,y,.262,.292,0,360,z,z+.034,HINO,.006,64)
    for i in range(6): a=i*pi/3+pi/6; cyl(x+.277*cos(a),y+.277*sin(a),.05,.87,.014,HINO,16)
    bucket(.36,1.45,.48)
    lamp((x,D-.95,2.1),(x,y,.6),8,.05,60); lamp((.7,.7,2.1),(.05,1.1,.9),9,.05,90); lamp((1.5,.7,2.1),(W-.05,1.1,.9),9,.05,90); fill((1.1,-.5,1.95),(1.1,1.6,.7),1.4,.6,11)
    return (1.16,-1.12,1.24),(1.10,D,1.14),19.5
# ---------- 08 각진 후드 ----------
def hud():
    W,D,H=2.1,2.0,2.3; shell(W,D,H); tiles(W,D,SLATE,.40,.5)
    # 석재 칩 큰 블록 (면을 살짝 어긋나게)
    def course(a0,a1,put):
        z=0;k=0
        for h in(.40,.20,.40,.20,.40,.20,.40,.2):
            q=a0-(k%2)*.33
            while q<a1:
                u,v=max(q,a0),min(q+.66,a1)
                if v-u>.02: put(u+.002,v-.002,z+.002,z+h-.002,R.uniform(.0,.012)+(.028 if h<.3 else 0))
                q+=.66
            z+=h;k+=1
    course(0,W,lambda a,b,z0,z1,d:box(a,D-d,z0,b,D+.05,z1,TERR,.006)); course(-.57,D,lambda a,b,z0,z1,d:box(-.05,a,z0,d,b,z1,TERR,.006)); vb('r',W,D,H,OAK,(.06,.06),(.02,.045))
    sx,sy=.56,D-.52
    # 접힌 판 천장이 후드로 모임
    hz=1.60; hw=.24; rim=[(sx-hw,sy-hw),(sx+hw,sy-hw),(sx+hw,sy+hw),(sx-hw,sy+hw)]
    top=[(0,sy-.62,2.12),(sx+.10,sy-.86,2.26),(sx+.78,sy-.50,2.16),(sx+.80,D,2.24),(0,D,2.10)]
    V=[(x,y,hz) for x,y in rim]+top
    F=[(0,1,5),(0,5,4),(1,6,5),(1,2,7),(1,7,6),(2,3,8),(2,8,7),(3,0,4),(3,4,8)]
    mesh(V,F,COPPER,ax=0); 
    for a,b in((0,5),(1,5),(1,6),(1,7),(2,7),(0,4)): log(V[a],V[b],.005,IRON,8,1,0)
    for i in range(4):
        (xa,ya),(xb,yb)=rim[i],rim[(i+1)%4]; box(min(xa,xb)-.012,min(ya,yb)-.012,hz-.055,max(xa,xb)+.012,max(ya,yb)+.012,hz+.004,COPPER,.003)
    # 후드 밖 접힌 목재 천장
    X=[(-.05,-.5,2.20),(W+.05,-.5,2.28),(W+.05,D+.05,2.28)]; Z=[Vector(q) for q in top]
    def panel(p):
        c=sum((Vector(q) for q in p),Vector())/len(p); mesh([tuple(q) for q in p]+[tuple(Vector(q)+Vector((0,0,.02))) for q in p],[tuple(range(len(p))),tuple(range(len(p),2*len(p)))],OAK,ax=1)
    panel([X[0],Z[1],Z[0]]); panel([X[0],X[1],Z[1]]); panel([X[1],Z[2],Z[1]]); panel([X[1],X[2],Z[2]]); panel([X[2],Z[3],Z[2]]); 
    for a,b in((X[0],Z[1]),(X[1],Z[1]),(X[1],Z[2]),(X[2],Z[2]),(Z[1],Z[0])): d=Vector((0,0,-.004)); log(Vector(a)+d,Vector(b)+d,.006,BRASS,8,1,0)
    # 금속 물관: 후드 안에서 돌 위로 물이 떨어짐
    log((sx+.10,D-.03,1.28),(sx+.10,sy+.02,1.28),.014,BRASS,16,2,0); log((sx+.10,sy+.02,1.285),(sx+.10,sy+.02,1.20),.014,BRASS,16,2,0); stone(sx+.10,sy+.02,1.28,.02,BRASS,1,jit=0,sub=3)
    cyl(sx+.10,sy+.02,1.185,1.205,.045,BRASS,32,.003); log((sx+.10,D-.045,1.28),(sx+.10,D-.02,1.28),.035,BRASS,24,1,0); log((sx+.10,D-.10,1.28),(sx+.10,D-.10,1.36),.007,BRASS,10,1,0); log((sx+.06,D-.10,1.36),(sx+.14,D-.10,1.36),.009,BRASS,10,1,0)
    # 스토브: 각진 받침 + 돌망
    loft([[(sx+k*u,sy+k*v,z) for u,v in((-.30,-.20),(-.20,-.30),(.20,-.30),(.30,-.20),(.30,.20),(.20,.30),(-.20,.30),(-.30,.20))] for z,k in((0,1.05),(.10,.95))],TERR,False,.006)
    cage(sx,sy,.20,.86)
    # 2단 벤치: 단면이 각진 통부재
    for x0,x1,zt,zb in((W-1.10,W-.58,.44,0),(W-.58,W-.0,.88,.44)):
        bench(x0,-.57,x1,D-.05,zt,zb,'x-',OAK,.06,'none',False)
        P=[(x0,zt-.055),(x0+.10,zt-.055),(x0+.10,zb),(x0+.075,zb),(x0+.03,zt-.13),(x0,zt-.13)]; loft([[(a,y,b) for a,b in P] for y in(-.57,D-.05)],OAK,False,.005,1)
        box(x0+.10,-.57,zb,x1,D-.05,zt-.04,DARK,0); box(x0+.050,-.38,zb+.010,x0+.062,D-.08,zb+.020,GLOW,0)
    n=10
    P=[(W-.05,1.06),(W-.12,1.06),(W-.15,1.18),(W-.085,1.38),(W-.05,1.38)]; loft([[(a,y,b) for a,b in P] for y in(-.57,D-.08)],OAK,False,.006,1); box(W-.045,-.57,1.02,W-.033,D-.08,1.032,GLOW,0)
    bucket(W-.86,1.45,.44)
    box(W-1.0,D-.075,1.52,W-.35,D-.0,1.555,OAK,.006); box(W-1.0,D-.045,1.505,W-.35,D-.033,1.516,GLOW,0)
    lamp((sx,sy,hz-.03),(sx,sy,0),6,.1,120); lamp((1.0,.4,1.7),(sx,sy,1.8),7,.06,60); lamp((1.0,.7,1.98),(.02,.8,.9),9,.05,85); lamp((1.4,.7,2.1),(1.6,1.3,.7),8,.05,90); fill((1,-.5,1.95),(1.1,1.6,.7),1.4,.6,11)
    return (1.04,-1.10,1.24),(1.05,D,1.14),19.5
cam,to,lens=globals()[con]()
# 카메라 쪽 벽은 빛만 받고 화면에는 안 보임
b=box(-.5,-.62,-.1,3,-.58,3,DARK,0); b.visible_camera=False
c=bpy.data.cameras.new('c'); c.lens=lens; c.clip_start=.02; o=bpy.data.objects.new('c',c); C.objects.link(o); o.location=cam; t=Vector(to); o.rotation_euler=(Vector((t.x,t.y,cam[2]))-Vector(cam)).to_track_quat('-Z','Y').to_euler(); c.shift_y=(t.z-cam[2])/(t.y-cam[1])*lens/36; S.camera=o
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.015,.01,1)
S.render.engine='CYCLES'; y=S.cycles; y.device='CPU'; y.samples=16 if draft else 80; y.use_adaptive_sampling=True; y.adaptive_threshold=.05 if draft else .02; y.use_denoising=True; y.max_bounces=7; y.sample_clamp_indirect=4; y.caustics_reflective=False
S.render.resolution_x,S.render.resolution_y=(600,400) if draft else (1500,1000)
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure={'dol':.9,'tile':1.05,'bit':1.35,'seul':1.1}.get(con,.95); S.view_settings.use_white_balance=True; S.view_settings.white_balance_temperature=5000
S.render.filepath=out; bpy.ops.render.render(write_still=True)
