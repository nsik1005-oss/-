# 2인실 10안 시공 도면(개념) 생성 + 히터 이격/머리높이 자동 점검. 단위 mm
import math,sys,glob,os,json
W,D,H=2200,2000,2300; HD,HH=400,750           # 내부 마감치수, 히터 외곽(점검용)
REF=dict(ceil=950,side=100,vol=8)             # Harvia Cilindro PC90 제품 페이지 표기값
OUT=sys.argv[1]; HERE=os.path.dirname(os.path.abspath(__file__))
def R(x,y,w,h,c='b'):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="{c}"/>'
def L(x1,y1,x2,y2,c='l'):return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{c}"/>'
def T(x,y,s,a='middle',r=0):return f'<text x="{x}" y="{y}" text-anchor="{a}"'+(f' transform="rotate(-90 {x} {y})"' if r else '')+f'>{s}</text>'
def dh(x1,x2,y,s=None):
    return L(x1,y,x2,y,'d')+L(x1,y-30,x1,y+30,'d')+L(x2,y-30,x2,y+30,'d')+T((x1+x2)/2,y-22,s or round(x2-x1))
def dv(y1,y2,x,s=None):
    return L(x,y1,x,y2,'d')+L(x-30,y1,x+30,y1,'d')+L(x-30,y2,x+30,y2,'d')+T(x-22,(y1+y2)/2,s or round(abs(y2-y1)),r=1)
Y=lambda y:D-y      # 평면: 아래가 출입구
Z=lambda z:H-z      # 단면: 아래가 바닥
def P(pts,c,close=False):return f'<path class="{c}" d="M'+' L'.join(f'{x:.0f},{y:.0f}' for x,y in pts)+(' Z' if close else '')+'"/>'
def arch(hw,crown,spring,z0=0,n=40):   # 타원 아치 내곡선
    p=[(1100-hw,Z(z0))]+[(1100-hw*math.cos(math.pi*i/n),Z(spring+(crown-spring)*math.sin(math.pi*i/n))) for i in range(n+1)]+[(1100+hw,Z(z0))]
    return p
two=[(0,0,550,2000,450),(1650,0,550,2000,450)]
A=[]
def add(**k):A.append(k)
# benches: x,y,w,d,좌면높이 / low: 히터 위 목재 최저높이 / head: 좌석 위 천장 최저높이
ribs=[(1050-i*42,2250-i*42) for i in range(7)]
add(f='01_나선아치',b=two,h=(1100,1700),low=ribs[-1][1],head=None,door=750,
 plan=''.join(R(0,Y(150+i*250+40),1100-a,40,'t')+R(1100+a,Y(150+i*250+40),1100-a,40,'t') for i,(a,c) in enumerate(ribs)),
 sec=''.join(P(arch(a,c,1200,450),'r') for a,c in ribs),
 how=['리브 7장, 두께 40 스프루스 집성판을 평면 CNC 재단','간격 250 고정, 리브마다 내곡선만 42씩 줄여 회전감 연출','리브 1장을 3조각으로 나눠 반입, 벽 숨은 각재에 볼트 고정','리브 뒤는 평면 루버 마감, LED는 리브 뒷면에 숨김'],
 parts=[('리브 40t','7장 (21조각)'),('벤치 상판 90×28','550폭 2개'),('안쪽 벽 석재','600×1200 판')],lv='중')
add(f='02_협곡',b=[(1600,0,600,2000,850),(1200,0,400,2000,450)],h=(300,1700),low=2300,head=2300,door=100,
 plan=L(0,Y(1940),2200,Y(1940),'k')+L(60,0,60,2000,'k')+R(60,Y(1940),1100,40,'e'),
 sec=''.join(P([(0,Z(z)),(s,Z(z)),(s,Z(min(z+300,H))),(0,Z(min(z+300,H)))],'s',True)+P([(2200,Z(z)),(2200-s,Z(z)),(2200-s,Z(min(z+300,H))),(2200,Z(min(z+300,H)))],'s',True) for z,s in zip(range(0,2300,300),[20,60,20,80,40,100,40,80])),
 how=['스플릿 슬레이트 20t를 높이 300 띠로 시공','띠마다 하지를 20~100 단차로 내밀어 지층감 연출','통석이 아니라 판석이라 무게가 크게 줄어듦, 하중은 벽체별 확인','천창 대신 천장 매입 선형 LED, 천장은 평면'],
 parts=[('슬레이트 20t','벽 4면 중 3면'),('띠 단수','8단'),('벤치 하부','벽 고정 철물')],lv='중')
add(f='03_겹아치',b=[(0,0,550,1200,450),(1650,0,550,1200,450)],h=(1100,1700),low=1900,head=None,door=750,
 plan=R(0,Y(1500),200,300,'t')+R(2000,Y(1500),200,300,'t')+R(0,Y(1800),400,300,'t')+R(1800,Y(1800),400,300,'t')+L(0,Y(1985),2200,Y(1985),'k'),
 sec=P(arch(1090,2290,1200),'r')+P(arch(900,2100,1200),'r')+P(arch(700,1900,1200),'r'),
 how=['반원 아치 3단, 반지름 1100 / 900 / 700','곡면은 휘지 않음: 폭 60 루버를 앞뒤 방향으로 이어 붙임','깊이는 좌석부 1200, 2단 300, 3단 300','각 단 앞 모서리 뒤에 LED, 안쪽은 석재판'],
 parts=[('아치 하지틀','단별 2~4개'),('루버 60폭','앞뒤 방향'),('석재 안쪽벽','R700 재단')],lv='중')
def rods():
    o=[];hx,hy=1900,1700
    for i in range(13):
        for j in range(18):
            x,y=55+i*110,65+j*110
            if max(hx-HD/2-x,0)>=300 or abs(y-hy)-HD/2>=300:
                l=100+200*math.exp(-((x-1000)/420)**2-((y-900)/700)**2);o.append((x,y,l))
    return o
rd=rods()
add(f='04_목봉천장',b=[(0,0,600,2000,850),(600,1400,800,600,850),(600,0,400,1000,450),(600,1000,800,400,450)],h=(1900,1700),low=2300,head=round(2300-max(l for _,_,l in rd)),door=1400,
 plan=''.join(R(x-15,Y(y)-15,30,30,'o') for x,y,_ in rd),
 sec=''.join(R(x-15,0,30,l,'t') for x,y,l in rd if 850<y<960),
 how=[f'30×30 오리나무 봉 {len(rd)}개, 간격 110 격자','봉 길이는 100~300으로 제한 (그림보다 짧음, 머리 간섭 방지)','천장판에 위에서 나사 고정 후 판 단위로 매달기, 점검 시 탈거','히터 둘레 300 안에는 봉을 두지 않음'],
 parts=[('목봉 30×30',f'{len(rd)}개, 총 {sum(l for *_,l in rd)/1000:.0f}m'),('천장판','탈부착 4~6장'),('벤치','ㄱ자 2단')],lv='중')
dune=[(1400,0),(1400,450),(1960,450),(2060,620),(2120,900),(2130,1200),(2080,1550),(1960,1850),(1780,2090),(1560,2230)]
add(f='05_사구',b=[(1400,0,800,2000,450)],h=(350,1700),low=2300,head=None,door=400,
 plan=''.join(R(1400,Y(60+i*230+30),800,30,'t') for i in range(9))+R(-60,Y(1400),60,1200,'g')+T(130,Y(800),'창 1200',r=1),
 sec=P([(x,Z(z)) for x,z in dune],'r')+''.join(f'<circle cx="{x}" cy="{Z(z)}" r="18" class="t"/>' for x,z in dune[2:]),
 how=['CNC 리브 9장(30t), 간격 230','60폭 곧은 슬랫을 길이 방향으로 나사 고정, 곡면은 단면에서만 생김','좌면은 수평 450 높이로 유지','통유리 대신 폭 1200 고정창, 강화 로이 3중유리'],
 parts=[('리브 30t','9장'),('슬랫 60×20','간격 8'),('고정창','1200×1100')],lv='중')
add(f='06_리브동굴',b=[(0,0,600,2000,450)],h=(1850,1700),low=2300,head=2150,door=1350,
 plan=''.join(R(0,Y(35+i*70+30),600 if i%1==0 else 0,30,'t') for i in range(28))+L(1400,0,1400,2000,'k')+T(1430,Y(500),'리브 끝선','start'),
 sec=''.join(P([(600,Z(0)),(600,Z(450)),(150+q,Z(450)),(90+q,Z(700)),(70+q,Z(1200)),(110+q,Z(1650)),(280+q,Z(1950)),(560,Z(2150+q/3)),(1000,Z(2170+q/3)),(1400,Z(2230))],'r') for q in (0,40,80)),
 how=['평면 리브 28장(30t), 중심 간격 70, 총 길이 1920','리브 1장을 벤치·벽·천장 3조각으로 나눠 볼트 이음','리브마다 곡선을 최대 80씩 달리해 물결 연출','히터 쪽 천장은 불연판, 리브는 1400에서 끝냄'],
 parts=[('리브 30t','28장 (84조각)'),('숨은 레일','3줄'),('간접 LED','등받이 뒤 1줄')],lv='상')
add(f='07_일식',b=two,h=(1100,1700),low=2300,head=2300,door=750,
 plan=''.join(R(0,Y(20+i*80+40),40,40,'t')+R(2160,Y(20+i*80+40),40,40,'t') for i in range(25))+R(300,0,1600,40,'e'),
 sec=''.join(R(20+i*80,0,40,H if (20+i*80<560 or 20+i*80>1600) else 640,'o') for i in range(28))+f'<circle cx="1100" cy="{Z(1450)}" r="800" class="s"/>'+L(1100,Z(2250),1100,Z(650),'k')+L(300,Z(1450),1900,Z(1450),'k'),
 how=['지름 1600 석재 원판을 4등분해 반입','벽에서 40 띄우고 뒤에 LED 링 설치','목재 40×40 각재를 간격 80으로 평면 벽에 고정','벤치는 앞선만 완만한 곡선, 히터 뒤는 바닥까지 석재'],
 parts=[('석재 원판','4조각'),('각재 40×40','벽 3면'),('LED 링','둘레 약 5.0m')],lv='하')
add(f='08_폴딩',b=[(0,0,600,2000,850),(600,0,400,2000,450)],h=(1900,1700),low=2300,head=1900,door=1350,
 plan=P([(0,0),(1500,600),(0,2000)],'k')+P([(1500,600),(1000,2000)],'k')+P([(1500,600),(2200,900)],'k')+P([(1500,600),(1300,0)],'k'),
 sec=P([(0,Z(850)),(120,Z(1350)),(0,Z(1900)),(700,Z(2050)),(1500,Z(2290))],'r'),
 how=['삼각 패널 8장, 각각 틀 위에 루버를 붙여 공장 제작','현장에서는 패널 거치와 10 줄눈 정리만 진행','루버 방향을 패널마다 바꿔 명암 연출','LED는 접힌 선 2곳만, 히터 모서리는 평면 석재'],
 parts=[('삼각 패널','8장'),('루버 90폭','평면 가공'),('접힘 줄눈','10')],lv='중')
add(f='09_회전돔',b=two,h=(1100,1700),low=2000,head=2000,door=750,
 plan=''.join(f'<circle cx="1100" cy="1000" r="{300+i*130}" class="r"/>' for i in range(6))+R(600,0,1000,30,'s'),
 sec=''.join(R(0,300-i*60-40,1100-(950-i*130),40,'t')+R(1100+950-i*130,300-i*60-40,1100-(950-i*130),40,'t') for i in range(6))+R(800,0,600,20,'e'),
 how=['원형 방 대신 사각 방에 천장만 동심원 6단','링은 40t 삼나무판을 8등분 CNC 재단해 이음','바깥 지름 1900, 단마다 안으로 130, 위로 60씩 올라감','천창 대신 지름 600 LED 광판, 등기구는 천장 밖에서 교체'],
 parts=[('링 40t','6단 (48조각)'),('LED 광판','지름 600'),('히터 석재벽','폭 1000')],lv='중')
add(f='10_공포천장',b=[(0,1400,1400,600,850),(0,1000,1400,400,450)],h=(1900,1700),low=2300,head=1950,door=1000,
 plan=''.join(R(i*350+(-0 if i<4 else -60),0,60,2000,'o') for i in range(5))+''.join(R(0,min(i*350,1940),1400,60,'o') for i in range(7)),
 sec=''.join(R(k*110,k*117+30,1400-k*220,60,'t')+''.join(R(k*110+j*(1340-k*220)/(4-k),k*117+90,60,57,'o') for j in range(5-k)) for k in range(3)),
 how=['60×60 소나무 각재를 반턱 맞춤으로 3단 적층','전체 깊이 350, 격자 약 350, 구조재가 아닌 매단 장식틀','바닥에서 조립한 뒤 천장 앵커에 매달기','히터 위 천장은 불연판, 벽은 내열 미장'],
 parts=[('각재 60×60','3단 격자'),('천장 앵커','하중 계산 후 결정'),('벤치','2단 1400폭')],lv='중')
def check(a):
    hx,hy=a['h'];x0,x1,y0,y1=hx-200,hx+200,hy-200,hy+200;g=1e9
    for x,y,w,d,_ in a['b']:
        dx=max(x-x1,x0-(x+w),0);dy=max(y-y1,y0-(y+d),0);g=min(g,math.hypot(dx,dy))
    top=max(b[4] for b in a['b']);wall=min(x0,W-x1,D-y1)
    r=dict(gap=round(g),up=a['low']-HH,vol=round(W*D*H/1e9,1),wall=wall,head=(a['head'] or 0)-top if a['head'] else None)
    assert r['gap']>=300 and r['up']>=REF['ceil'] and r['vol']>=REF['vol'] and wall>=100,(a['f'],r)
    assert r['head'] is None or r['head']>=1000,(a['f'],r)
    dx=a['door'];free=all(not(x<dx+700 and x+w>dx and y<700) for x,y,w,d,_ in a['b']);assert free,(a['f'],'문 앞 간섭')
    return r
def svg(body,h):return f'<svg viewBox="-330 -230 2760 {h+480}">{body}</svg>'
def plan(a):
    hx,hy=a['h'];s=R(-100,-100,W+200,D+200,'w')+R(0,0,W,D,'f')
    s+=''.join(R(x,Y(y+d),w,d,'b')+''.join(L(x+i,Y(y+d),x+i,Y(y),'n') for i in range(98,int(w),98)) for x,y,w,d,_ in a['b'])+a['plan']
    s+=''.join(f'<g class="lab">{T(x+w/2,Y(y+d/2)+25,"H"+str(z))}</g>' for x,y,w,d,z in a['b'])
    s+=f'<circle cx="{hx}" cy="{Y(hy)}" r="200" class="h"/>'+T(hx,Y(hy)+25,'히터')
    s+=R(a['door'],D,700,100,'g')+P([(a['door'],D+100),(a['door'],D+200)],'k')+T(a['door']+350,D+75,'문 700')
    s+=dh(0,W,-140)+dv(0,D,-150)
    return svg(s,D)
def sec(a):
    hx,_=a['h'];s=R(-100,-100,W+200,H+200,'w')+R(0,0,W,H,'f')+a['sec']
    seen=set()
    for x,y,w,d,z in sorted(a['b'],key=lambda b:-b[4]):
        if (x,w,z) in seen:continue
        seen.add((x,w,z));s+=R(x,Z(z),w,28,'b')+R(x,Z(z)+28,w,z-28,'v')+T(x+w/2,Z(z)+110,f'H{z}')
    s+=R(hx-200,Z(HH),400,HH,'h')+T(hx,Z(380),'히터')
    s+=L(hx+0,Z(HH),hx,Z(a['low']),'d')+f'<g class="lab">{T(hx,Z((HH+a["low"])/2)+25,"위 "+str(a["low"]-HH))}</g>'
    return svg(s+dh(0,W,-140)+dv(0,H,-150),H)
css='''@font-face{font-family:P;src:url(Pretendard-Regular.woff2)}@font-face{font-family:P;font-weight:700;src:url(Pretendard-Bold.woff2)}
@page{size:420mm 297mm;margin:0}*{box-sizing:border-box;margin:0}body{font:11.5pt/1.5 P;color:#23211e;word-break:keep-all}
.pg{width:420mm;height:297mm;padding:13mm 15mm;page-break-after:always;overflow:hidden;position:relative}
h1{font-size:23pt;line-height:1.2;margin-bottom:6mm}h2{font-size:13pt;margin:0 0 2mm}
.top{display:grid;grid-template-columns:186mm 1fr;gap:10mm;height:124mm}.top img{width:186mm;height:124mm;object-fit:cover}
.bot{display:grid;grid-template-columns:1fr 1fr 1.05fr;gap:8mm;margin-top:7mm}svg{width:100%;height:112mm;display:block}
li{margin:0 0 1.6mm 5mm}table{border-collapse:collapse;width:100%}td,th{border-bottom:.3mm solid #cfc9c0;padding:1.7mm 1mm;text-align:left;vertical-align:top}th{font-weight:700}
.foot{position:absolute;bottom:7mm;left:15mm;font-size:9pt;color:#6b655d}
text{font:76px P;fill:#23211e}.w{fill:#b9b2a7}.f{fill:#fff}.b{fill:#e6cfa8;stroke:#7a5c32;stroke-width:7}.v{fill:#f4e8d3;stroke:#b79a6d;stroke-width:4}.n{stroke:#b79a6d;stroke-width:4}
.t{fill:#c99a5b;stroke:#7a5c32;stroke-width:4}.o{fill:#d9b57f;fill-opacity:.55;stroke:#7a5c32;stroke-width:3}.r{fill:none;stroke:#a56a24;stroke-width:12}.s{fill:#8d8f90;fill-opacity:.55;stroke:#4c4f51;stroke-width:6}
.k{fill:none;stroke:#4c4f51;stroke-width:8}.e{fill:#ffd34d;stroke:#b38600;stroke-width:4}.g{fill:#bcdce6;stroke:#3f7c90;stroke-width:6}.h{fill:#55585a;fill-opacity:.35;stroke:#222;stroke-width:9}
.d{stroke:#b3261e;stroke-width:5}.l{stroke:#333;stroke-width:6}.lab text{paint-order:stroke;stroke:#fff;stroke-width:26px;font-weight:700}'''
pg=[];rows=[]
for a in A:
    c=check(a);n,t=a['f'].split('_');rows.append((n,t,a['lv'],c,a))
    ck=[('벤치와 히터 간격',f'{c["gap"]} mm','목표 300 이상'),('히터 위 목재까지',f'{c["up"]} mm','참고 모델 950 이상'),('방 체적',f'{c["vol"]} ㎥','참고 모델 최소 8')]
    ck.append(('좌석 위 높이',f'{c["head"]} mm','목표 1000 이상') if c['head'] else ('좌석 위 높이','곡면','목업으로 확인'))
    pg.append(f'''<div class="pg"><h1>{n} {t}</h1><div class="top"><img src="{n}.jpg"><div><h2>만드는 방법</h2><ul>{"".join(f"<li>{x}</li>" for x in a["how"])}</ul><h2 style="margin-top:5mm">주요 부재</h2><table>{"".join(f"<tr><td>{x}</td><td>{y}</td></tr>" for x,y in a["parts"])}</table></div></div>
<div class="bot"><div><h2>평면</h2>{plan(a)}</div><div><h2>단면 (출입구에서 안쪽을 봄)</h2>{sec(a)}</div><div><h2>도면 치수 점검</h2><table><tr><th>항목</th><th>도면</th><th>기준</th></tr>{"".join(f"<tr><td>{x}</td><td><b>{y}</b></td><td>{z}</td></tr>" for x,y,z in ck)}</table><p style="margin-top:4mm">제작 난이도: <b>{a["lv"]}</b></p></div></div><div class="foot">단위 mm. 개념 도면이며 현장 실측 전 가정 치수입니다. 이미지와 다르면 도면이 우선합니다.</div></div>''')
lay=[('기존 벽체','#b9b2a7',60),('각재 틀 + 미네랄울 50','#f0dd8a',50),('알루미늄 방습지','#7d8c96',10),('통기층 20 (세로 각재)','#eef4f6',26),('목재 루버 15~20 또는 불연판 + 석재','#d9b57f',24)]
x=0;w=''
for i,(n,c,k) in enumerate(lay):
    w+=f'<rect x="{x}" y="0" width="{k*4}" height="520" fill="{c}" stroke="#444" stroke-width="3"/><line x1="{x+k*2}" y1="{70+i*95}" x2="760" y2="{70+i*95}" stroke="#b3261e" stroke-width="3"/><text x="775" y="{81+i*95}" style="font-size:32px">{n}</text>';x+=k*4
com=f'''<div class="pg"><h1>사우나 2인실 10안 시공 공통 기준</h1><div style="display:grid;grid-template-columns:1fr 1fr;gap:14mm"><div>
<h2>벽체 구성 (바깥에서 안쪽)</h2><svg viewBox="-10 -10 1400 540" style="height:75mm">{w}</svg>
<h2 style="margin-top:6mm">공통 치수와 자재</h2><table><tr><td>내부 마감</td><td>폭 2200 × 깊이 2000 × 높이 2300 (가정)</td></tr><tr><td>벤치</td><td>열처리 무절 목재 90×28, 틈 8, 숨은 나사. 상판은 들어 올려 청소</td></tr><tr><td>목재</td><td>송진 적은 수종 사용. 스프루스와 소나무는 열처리재로 지정</td></tr><tr><td>접착</td><td>일반 합판과 MDF 금지. 집성판은 내열 접착제 성적서 확인</td></tr><tr><td>바닥</td><td>미끄럼 방지 타일, 배수구, 방수</td></tr><tr><td>문</td><td>8t 강화유리, 폭 700, 바깥 열림, 잠금장치 없음</td></tr></table></div><div>
<h2>히터</h2><table><tr><td>용량</td><td>9kW급 전기 히터, 체적 10.1㎥. 석재와 유리 면적에 따라 제조사가 최종 산정</td></tr><tr><td>참고 모델</td><td>Harvia Cilindro PC90: 천장 950, 앞과 옆 100, 최소 체적 8㎥</td></tr><tr><td>뒷벽</td><td>석재와 불연 하지. 석재 뒤에도 합판을 쓰지 않음</td></tr></table>
<h2 style="margin-top:6mm">환기 (기계 배기 기준)</h2><table><tr><td>급기</td><td>히터 위쪽 벽, 온도 센서에 바람이 닿지 않게 배치</td></tr><tr><td>배기</td><td>히터에서 가장 먼 바닥 근처, 시간당 6회 환기</td></tr><tr><td>주의</td><td>이미지의 히터 옆 환기구는 자연 배기 방식의 위치이므로 위 기준으로 옮김</td></tr></table>
<h2 style="margin-top:6mm">조명</h2><table><tr><td>LED</td><td>사우나 전용 내열 제품만 사용, 허용 온도와 설치 높이는 성적서로 확인. 전원장치는 방 밖</td></tr></table>
<h2 style="margin-top:6mm">착공 전 확인</h2><ul><li>현장 실측과 히터 모델 확정</li><li>전기 용량, 전용 회로, 누전차단: 전기 기술자</li><li>영업장일 경우 소방, 내장재 방염, 건축 기준: 관할 기관</li><li>곡면 안은 1:1 목업으로 앉은 자세 확인</li></ul></div></div>
<div class="foot">출처: harvia.com HPC900400 제품 페이지, Harvia 고객지원 사우나 환기 안내. 최종 값은 구매 모델의 설치 설명서를 따릅니다.</div></div>'''
cmpg='<div class="pg"><h1>10안 비교</h1><table style="font-size:12pt"><tr><th>안</th><th>핵심 제작 방식</th><th>주요 부재</th><th>벤치와 히터</th><th>히터 위</th><th>난이도</th></tr>'+''.join(f'<tr><td><b>{n} {t}</b></td><td>{a["how"][0]}</td><td>{a["parts"][0][0]} {a["parts"][0][1]}</td><td>{c["gap"]}</td><td>{c["up"]}</td><td>{l}</td></tr>' for n,t,l,c,a in rows)+'</table><p style="margin-top:8mm">먼저 시공하기 좋은 안은 <b>07 일식</b>입니다. 벽과 천장이 모두 평면이라 곡면 제작이 거의 없습니다. 06 리브동굴은 조각 수가 가장 많아 난이도가 높습니다. 난이도는 부재 수와 가공 방식을 기준으로 한 판단이며 견적은 아닙니다.</p></div>'
open(OUT,'w').write(f'<meta charset=utf-8><style>{css}</style>'+cmpg+com+''.join(pg))
for r in rows:print(r[0],r[1],r[3])
