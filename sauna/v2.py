"""2인실 건식 사우나 보강안. 실행: python3 v2.py won|hwan|chae 출력.png [d]   (bpy 5.3.1)"""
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
BAS=rock('basalt',(.016,.016,.017),(.085,.082,.08)); GRAN=rock('granite',(.17,.155,.14),(.42,.39,.35),14,.8,.008)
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
    L=bpy.data.lights.new('a','AREA'); L.shape='RECTANGLE'; L.size=sx; L.size_y=sy; L.energy=e*5; L.color=col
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
cam,to,lens=globals()[con]()
# 카메라 쪽 벽은 빛만 받고 화면에는 안 보임
b=box(-.5,-.62,-.1,3,-.58,3,DARK,0); b.visible_camera=False
c=bpy.data.cameras.new('c'); c.lens=lens; c.clip_start=.02; o=bpy.data.objects.new('c',c); C.objects.link(o); o.location=cam; t=Vector(to); o.rotation_euler=(Vector((t.x,t.y,cam[2]))-Vector(cam)).to_track_quat('-Z','Y').to_euler(); c.shift_y=(t.z-cam[2])/(t.y-cam[1])*lens/36; S.camera=o
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.015,.01,1)
S.render.engine='CYCLES'; y=S.cycles; y.device='CPU'; y.samples=24 if draft else 80; y.use_adaptive_sampling=True; y.adaptive_threshold=.05 if draft else .02; y.use_denoising=True; y.max_bounces=7; y.sample_clamp_indirect=4; y.caustics_reflective=False
S.render.resolution_x,S.render.resolution_y=(750,500) if draft else (1500,1000)
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.95; S.view_settings.use_white_balance=True; S.view_settings.white_balance_temperature=5000
S.render.filepath=out; bpy.ops.render.render(write_still=True)
