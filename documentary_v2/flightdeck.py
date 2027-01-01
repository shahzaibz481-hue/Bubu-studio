"""The flight deck of an early-eighties twin jet and its crew (metres; the crew looks towards -Y, captain at x=0, first officer at x=-1.06)."""
from __future__ import annotations
import math, random
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont
from documentary_v2 import actors, hands as rig
from documentary_v2.graphics import ENGLISH
F=lambda n,w="": ImageFont.truetype(str(ENGLISH),round(n*.86))
def draw_screens(OUT,failed=True):
    def new(): im=Image.new('RGB',(512,512),(3,4,6)); return im,ImageDraw.Draw(im)
    im,d=new(); d.rectangle((70,60,442,256),fill=(20,90,190)); d.rectangle((70,256,442,452),fill=(120,66,22)); d.line((70,256,442,256),fill='white',width=4)
    for k in range(-4,5):
        if k: w=70 if k%2==0 else 36; y=256-k*38; d.line((256-w,y,256+w,y),fill='white',width=3); k%2==0 and d.text((256+w+10,y-13),str(abs(k)*5),font=F(24),fill='white')
    d.line((150,262,216,262,216,278),fill=(255,220,40),width=8); d.line((362,262,296,262,296,278),fill=(255,220,40),width=8); d.rectangle((250,256,262,268),fill=(255,220,40)); d.text((84,20),'CMD',font=F(30,'Bold'),fill=(60,255,120)); d.text((350,20),'M .80',font=F(30,'Bold'),fill=(60,255,120)); d.line((256,90,256,420),fill=(255,60,220),width=4); im.save(OUT/'adi.png')
    im,d=new(); d.arc((40,70,472,502),200,340,fill='white',width=5)
    for a in range(200,341,10): r0,r1=216,(192 if a%30 else 178); c,s=math.cos(math.radians(a)),math.sin(math.radians(a)); d.line((256+r0*c,286+r0*s,256+r1*c,286+r1*s),fill='white',width=4)
    d.line((256,430,256,250,330,150),fill=(255,60,220),width=6); d.polygon([(256,400),(232,452),(280,452)],outline='white',width=5); [d.regular_polygon((x,y,14),4,outline=(70,220,255),width=4) for x,y in ((256,250),(330,150),(150,220))]; d.text((345,136),'YRL',font=F(26),fill=(70,220,255)); d.text((210,16),'HDG 283',font=F(30,'Bold'),fill=(60,255,120)); im.save(OUT/'hsi.png')
    im,d=new()
    for i,x in enumerate((150,362)):
        for j,(y,v,t) in enumerate(((140,'1.41','EPR'),(350,'412','EGT'))):
            d.arc((x-82,y-82,x+82,y+82),0,250,fill='white',width=6); a=math.radians(190); d.line((x,y,x+78*math.cos(a),y+78*math.sin(a)),fill='white',width=6); d.rectangle((x+4,y-64,x+92,y-24),outline='white',width=3); d.text((x+12,y-60),v,font=F(28),fill='white')
            i==0 and d.text((228,y+10),t,font=F(28),fill=(70,220,255))
    im.save(OUT/'eng.png')
    im,d=new(); rows=(('FUEL PRESS  L',(255,170,30)),('FUEL PRESS  R',(255,170,30)),('L ENG  OUT',(255,60,40)),('R ENG  OUT',(255,60,40))) if failed else (('SEATBELTS',(230,230,230)),('CABIN  READY',(230,230,230))); [d.text((40,40+k*62),t,font=F(40),fill=c) for k,(t,c) in enumerate(rows)]; im.save(OUT/'eicas.png')
def image_glow(OUT,name,file,strength=2.2):
    m=bpy.data.materials.new(name); m.use_nodes=True; T=m.node_tree; b=T.nodes['Principled BSDF']; t=T.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(OUT/file),check_existing=True); b.inputs['Base Color'].default_value=(.008,.009,.011,1); b.inputs['Roughness'].default_value=.12; b.inputs['Coat Weight'].default_value=.6; b.inputs['Coat Roughness'].default_value=.04; T.links.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=strength; m['full']=strength; return m,b.inputs['Emission Strength']
def quad(s,c,w,h,m,tilt=0.0,ry=0.0):
    """A screen that faces +Y (the crew)."""
    me=bpy.data.meshes.new('q'); me.from_pydata([(w/2,0,-h/2),(-w/2,0,-h/2),(-w/2,0,h/2),(w/2,0,h/2)],[],[(0,1,2,3)]); u=me.uv_layers.new(); [setattr(u.data[i],'uv',c_) for i,c_ in enumerate(((0,0),(1,0),(1,1),(0,1)))]; me.materials.append(m); o=s.link(bpy.data.objects.new('q',me)); o.location=c; o.rotation_euler=(tilt,0,ry); return o
def bevel(o,w=.006,n=2): b=o.modifiers.new('b','BEVEL'); b.width,b.segments,b.limit_method=w,n,'ANGLE'; return o
def uniform(a):
    """White short-collar shirt above the belt, navy trousers below; no stripes."""
    m=a.meshes['wear'].active_material; T=m.node_tree; b=next(n for n in T.nodes if n.type=='BSDF_PRINCIPLED'); wear=a.meshes['wear'].data; v=a.body.parts['wear']['v']; at=wear.color_attributes.new('part','FLOAT_COLOR','POINT'); z=v[:,2]; k=(z>1.02).astype('f4'); at.data.foreach_set('color',np.stack([k,k,k,np.ones_like(k)],1).ravel())
    n=T.nodes.new('ShaderNodeVertexColor'); n.layer_name='part'; x=T.nodes.new('ShaderNodeMixRGB'); x.inputs[1].default_value=(.014,.019,.036,1); x.inputs[2].default_value=(.80,.82,.86,1); T.links.new(n.outputs[0],x.inputs[0]); [T.links.remove(l) for l in list(b.inputs['Base Color'].links)]; T.links.new(x.outputs[0],b.inputs['Base Color']); b.inputs['Sheen Weight'].default_value=.15
def stick(s,a,bone,make):
    """A piece of costume that rides on a bone; `make(holder)` builds it in the body's rest space."""
    h=s.empty(); h.parent=a.root; i=a.body.moves.at[bone]; J=a.body.joints[i].copy(); make(h)
    def go(t,u):
        M=Matrix.Translation(Vector(a.P[i]))@Matrix(a.R[i].tolist()).to_4x4()@Matrix.Translation(Vector(-J)); h.matrix_local=M
    s.on(go); return h
def costume(s,a,stripes=4,headset=True):
    navy=s.mat('navycloth',(.012,.016,.03),rough=.9); gold=s.mat('gold',(.78,.52,.12),rough=.35,metal=.85); black=s.mat('hs',(.016,.016,.018),rough=.4); foam=s.mat('foam',(.03,.03,.03),rough=1)
    V=a.body.parts['wear']['v']; B=a.body.parts['body']['v']; W=np.concatenate([V,B]); lowest=lambda z,x,dz,dx: (lambda q: q[:,1].min() if len(q) else lowest(z,x,dz*1.5,dx*1.5))(W[(abs(W[:,2]-z)<dz)&(abs(W[:,0]-x)<dx)]); front=lambda z,x=0: lowest(z,x,.03,.035)
    dz=float(V[:,2].max())-1.73; lz=1.66+dz; top_y=lowest(lz,0,.012,.03)-.005; shirt=s.mat('collar',(.80,.82,.86),rough=.85)
    line=lambda z: top_y+(lz-z)*(front(1.545+dz)-.006-top_y)/.115 if z>1.545+dz else front(z)-.006
    def neckwear(h):
        v=[];f=[]
        for k in range(11):
            z=lz+.012-k*.013; hw=.084-.0060*k
            for j in range(9): x=hw*(j/4-1); v.append((x,line(z)+3.4*x*x,z-abs(x)*.10))
            if k: f+=[(9*k-9+j,9*k-8+j,9*k+j+1,9*k+j) for j in range(8)]
        s.mesh('front',v,f,shirt,smooth=True).parent=h
        for d in (-1,1):          # the two points of the collar
            P=[(d*.004,line(lz)-.007,lz+.010),(d*.058,line(lz)+.010,lz+.028),(d*.066,line(lz-.04)+.014,lz-.010),(d*.040,line(lz-.055)-.005,lz-.056)]; o=s.mesh('wing',P,[(0,1,2,3)],shirt); o.parent=h; q=o.modifiers.new('t','SOLIDIFY'); q.thickness=.004; bevel(o,.0015)
        zs=np.linspace(lz-.030,1.12+dz,14); pts=[]
        for k,z in enumerate(zs): w=.014+.027*(k/12)**.8 if k<13 else .002; y=line(z)-.010-.006*math.sin(math.pi*k/13); pts+=[(-w,y+.003,z),(-w*.5,y-.002,z),(0,y-.004,z),(w*.5,y-.002,z),(w,y+.003,z)]
        s.mesh('tie',pts,[(5*k+j,5*k+j+1,5*k+6+j,5*k+5+j) for k in range(13) for j in range(4)],navy,smooth=True).parent=h
        o=s.lathe([(.010,-.024),(.015,-.012),(.020,.006),(.0205,.014),(.014,.019)],navy,(0,line(lz-.014)-.012,lz-.014),20,h); o.scale=(1,.62,1); o.rotation_euler.x=-.25
    stick(s,a,'spine01',neckwear)
    for side in (-1,1):
        def ep(h,side=side):
            sel=V[(abs(V[:,0]-side*.135)<.03)]; z=sel[:,2].max(); y=float(sel[sel[:,2]>z-.03][:,1].mean())
            o=s.box((side*.135,y-.012,z+.006),(.10,.052,.012),navy,parent=h); o.rotation_euler=(0,side*.30,0); bevel(o,.004)
            for k in range(stripes): g=s.box((side*(.108+.014*k),y-.012,z+.0135-.0043*k+.004),(.007,.054,.004),gold,parent=h); g.rotation_euler=(0,side*.30,0)
        stick(s,a,f"clavicle.{'L' if side>0 else 'R'}",ep)
    if headset:
        top=B[:,2].max(); J=a.body.joints[a.body.moves.at['head']]; y=float(J[1])-.005; w=.084
        def hs(h):
            s.path([(w*math.cos(b),y+.012,top-.088+.112*math.sin(b)) for b in np.linspace(-.05,math.pi+.05,26)],.0055,black).parent=h
            for d in (-1,1):
                o=s.lathe([(.001,-.014),(.027,-.014),(.031,-.006),(.031,.006),(.025,.012),(.001,.013)],black,(d*(w+.004),y+.010,top-.117),24,h); o.rotation_euler.y=math.pi/2; o=s.lathe([(.012,-.004),(.030,-.004),(.033,.004),(.012,.008)],foam,(d*(w-.006),y+.010,top-.117),24,h); o.rotation_euler.y=math.pi/2
            s.path([(w+.010,y,top-.125),(w+.004,y-.05,top-.168),(.060,y-.104,top-.197),(.030,y-.133,top-.199)],.0026,black).parent=h; o=s.ball((.027,y-.136,top-.199),.009,foam,12,h)
        stick(s,a,'head',hs)
class Crew:
    """Someone in a seat: pelvis on the cushion, feet on the pedals, hands where the keys say."""
    def __init__(c,s,name,x,keys,face,stripes=4,lean=6,headset=True,hip=(.06,.56),dressed=True):
        b=actors.Body(name); R=rig.Rig(b); c.rig=R; J=b.joints; pel=J[R.at['spine05']]; c.off=Vector((x,hip[0]-pel[1],hip[1]-pel[2])); L=lambda p:np.asarray(p,float)-np.array([0,c.off.y,c.off.z]); c.keys=[]
        for t,k in keys:
            q=R.base.copy(); R.turn(q,spine05=(0,0,0),spine04=(-k.get('lean',lean)*.5,0,0),spine03=(-k.get('lean',lean)*.5,0,k.get('twist',0)*.5),spine01=(k.get('hunch',6),0,k.get('twist',0)*.5))
            e=[]
            for side,sg in (('L',1),('R',-1)):
                e.append(R.solve(q,side,'leg',L((sg*.15,-.50,.12)),L((sg*.17,-.38,.60)))); 
                h=k[side]
                if 'tip' in h: e.append(R.tip(q,side,L(h['tip']),h['fingers'],h['palm'],L(h.get('elbow',(sg*.36,-.02,.80))),h.get('curl',{2:(8,6,4),0:(60,75,45)}),h.get('thumb',(25,25)))); continue
                e.append(R.solve(q,side,'arm',L(h['at']),L(h.get('elbow',(sg*.34,-.06,.78))),h['fingers'],h['palm'])); R.curl(q,side,h.get('curl',(25,30,20)),h.get('thumb',(10,10)),h.get('spread',0))
            c.keys.append((t,q)); c.miss=max(e)
        def play(t):
            ks=c.keys; q=ks[0][1]
            for (a,qa),(b_,qb) in zip(ks,ks[1:]):
                if t>=a: k=min(1,max(0,(t-a)/(b_-a))); k=k*k*(3-2*k); q=rig.slerp(qa,qb,k)
            return {'pose':q,**face(t)}
        c.a=actors.Actor(s,name,tuple(c.off),0,play)
        if dressed: uniform(c.a); costume(s,c.a,stripes,headset)
GRIP=lambda sg:dict(at=(sg*.175,-.385,.80),fingers=(-sg*.25,-.9,.15),palm=(-sg*.9,-.25,-.25),curl=(55,65,35),thumb=(25,20),elbow=(sg*.33,-.05,.70))
def room(s,seats=True,failed=True):
    rng=random.Random(5); g=s.mat('panel',(.20,.19,.165),rough=.55,vary=.12,scale=9); gd=s.mat('paneld',(.085,.085,.085),rough=.6); blk=s.mat('blk',(.014,.014,.016),rough=.5); wall=s.mat('wall',(.34,.32,.28),rough=.7,vary=.08,scale=5); steel=s.mat('steel',(.5,.5,.5),rough=.3,metal=.9); wht=s.mat('mark',(.75,.75,.72),rough=.6); glare=s.mat('glare',(.018,.018,.02),rough=.95); wool=s.mat('wool',(.55,.47,.36),rough=1,vary=.3,scale=60,bump=.7); seat=s.mat('seat',(.10,.075,.055),rough=.9,vary=.2,scale=30,bump=.2)
    R={}; X0=-.53; yP=-.86
    OUT=Path(s.cache); OUT.mkdir(parents=True,exist_ok=True); draw_screens(OUT,failed)
    # main panel
    bevel(s.box((X0,yP-.05,.80),(2.25,.10,.52),g),.01)
    def dial(x,y,z,r,needle=40,ticks=12):
        o=s.cyl((x,y-.004,z),(x,y+.006,z),r*1.16,blk,seg=32); s.cyl((x,y+.006,z),(x,y+.0065,z),r,gd,seg=32); 
        for k in range(ticks): a=math.tau*k/ticks; b=s.box((x+r*.85*math.cos(a),y+.0075,z+r*.85*math.sin(a)),(r*.16,.001,r*.05),wht); b.rotation_euler=(0,-a,0)
        a=math.radians(needle); s.cyl((x,y+.009,z),(x+r*.72*math.cos(a),y+.009,z+r*.72*math.sin(a)),.0016,wht,seg=6)
    for x in (0,-1.06):
        for nm,f,z in (('adi','adi.png',.925),('hsi','hsi.png',.725)):
            bevel(s.box((x,yP+.004,z),(.205,.02,.188),blk),.012); m,e=image_glow(OUT,f'{nm}{x}',f); quad(s,(x,yP+.0155,z),.168,.158,m); R[(nm,x)]=e
        for sx in (-1,1):
            for z,r in ((.945,.046),(.835,.046),(.725,.046)): dial(x+sx*.168,yP,z,r,rng.uniform(-40,220))
    for nm,f,z in (('eng','eng.png',.925),('eicas','eicas.png',.725)):
        bevel(s.box((X0,yP+.004,z),(.215,.02,.188),blk),.012); m,e=image_glow(OUT,nm,f); quad(s,(X0,yP+.0155,z),.178,.158,m); R[(nm,0)]=e
    for k,z in enumerate((.965,.895,.825)): dial(X0+.20-.0,yP,z,.027,rng.uniform(0,200),8)
    s.box((X0,yP-.35,.45),(2.5,.04,1.0),gd); s.box((X0,-1.2,.2),(2.5,1.2,.04),gd)
    # glareshield with its control strip and the warning lights
    bevel(s.box((X0,-.83,1.085),(2.2,.34,.045),glare),.018); bevel(s.box((X0,-.685,1.045),(1.35,.06,.085),gd),.008)
    for k in range(7):
        x=X0-.52+k*.173; s.box((x,-.653,1.062),(.075,.004,.024),blk); R.setdefault('digits',[]).append(s.glow(f'dig{k}',(1,.62,.25),1.6)); [s.box((x-.022+.015*j,-.6505,1.062),(.008,.001,.015),R['digits'][-1]) for j in range(4)]; s.cyl((x,-.655,1.024),(x,-.632,1.024),.011,gd,seg=18); s.box((x+.045,-.653,1.024),(.022,.006,.016),wht)
    R['warn']=s.glow('warn',(1,.035,.015),0.0); R['caut']=s.glow('caut',(1,.42,.03),0.0)
    for x in (.14,-.10+X0*2+.14): bevel(s.box((x-.012,-.652,1.055),(.046,.012,.030),R['warn']),.003); bevel(s.box((x-.012,-.652,1.020),(.046,.012,.030),R['caut']),.003)
    # windscreen: sill, posts, side windows
    s.box((X0,-1.06,1.02),(2.5,.5,.10),glare)
    post=s.mat('post',(.10,.10,.095),rough=.6)
    for a,b,r in (((X0,-1.30,1.08),(X0,-.84,1.70),.030),((X0+.80,-1.06,1.08),(X0+.74,-.66,1.70),.036),((X0-.80,-1.06,1.08),(X0-.74,-.66,1.70),.036),((X0+1.17,-.30,1.02),(X0+.98,-.24,1.70),.034),((X0-1.17,-.30,1.02),(X0-.98,-.24,1.70),.034),((X0+1.19,.28,1.02),(X0+1.0,.28,1.70),.05),((X0-1.19,.28,1.02),(X0-1.0,.28,1.70),.05)): s.cyl(a,b,r,post,seg=12)
    s.path([(X0-1.0,.30,1.69),(X0-.98,-.24,1.69),(X0-.74,-.66,1.70),(X0,-.84,1.71),(X0+.74,-.66,1.70),(X0+.98,-.24,1.69),(X0+1.0,.30,1.69)],.045,post); s.path([(X0-1.19,.30,1.03),(X0-1.17,-.30,1.03),(X0-.80,-1.06,1.06),(X0,-1.30,1.07),(X0+.80,-1.06,1.06),(X0+1.17,-.30,1.03),(X0+1.19,.30,1.03)],.035,post)
    for sg in (-1,1):   # side walls, consoles
        s.box((X0+sg*1.24,.1,.50),(.08,1.9,1.02),wall); bevel(s.box((X0+sg*1.02,-.1,.62),(.34,1.1,.05),g),.01); s.box((X0+sg*1.22,1.0,1.35),(.10,1.35,.75),wall)
        for k in range(6): s.cyl((X0+sg*1.0,-.5+k*.13,.645),(X0+sg*1.0,-.5+k*.13,.665),.014,gd,seg=14)
    s.box((X0,.15,0),(2.6,3.2,.04),s.mat('floor',(.05,.05,.055),rough=.9)); s.box((X0,1.62,1.0),(2.6,.06,2.1),wall); s.box((X0,.9,1.80),(2.6,1.5,.06),wall)
    # overhead panel: rows of switches, a few lit
    lit=[s.glow('l1',(1,.55,.15),1.5),s.glow('l2',(.5,1,.65),1.0),s.glow('l3',(.75,.85,1),1.0)]; R['over']=lit
    oh=s.empty((X0,.16,1.735)); oh.rotation_euler=(-.16,0,0); bevel(s.box((0,0,0),(.82,.86,.05),g,parent=oh),.01)
    for i in range(13):
        for j in range(13):
            x,y=-.36+i*.06,-.37+j*.062; 
            if i in (4,8): continue
            q=rng.random()
            if q<.32: s.cyl((x,y,-.026),(x,y+.012,-.052),.0045,steel,seg=8,parent=oh); s.cyl((x,y,-.025),(x,y,-.031),.009,blk,seg=10,parent=oh)
            elif q<.62: s.box((x,y,-.028),(.038,.03,.008),blk,parent=oh); rng.random()<.35 and s.box((x,y,-.0325),(.028,.008,.002),rng.choice(lit),parent=oh)
            elif q<.78: s.cyl((x,y,-.025),(x,y,-.046),.013,gd,seg=16,parent=oh)
    for j in range(4): s.box((0,-.40+j*.25,-.0262),(.78,.003,.002),wht,parent=oh)
    # breaker wall behind
    for i in range(26):
        for j in range(11): s.cyl((X0-.95+i*.033+(.95 if i>12 else 0),1.585,.95+j*.055),(X0-.95+i*.033+(.95 if i>12 else 0),1.565,.95+j*.055),.0075,blk,seg=8)
    # centre stand, thrust levers, fuel switches
    bevel(s.box((X0,-.28,.32),(.40,1.05,.60),g),.012); q=s.cyl((X0-.15,-.52,.55),(X0+.15,-.52,.55),.13,gd,seg=40)
    for d in (-.045,.045): s.cyl((X0+d,-.52,.60),(X0+d,-.545,.80),.010,steel,seg=10); bevel(s.box((X0+d,-.545,.805),(.072,.045,.034),s.mat('lever',(.62,.61,.57),rough=.45)),.010)
    for i in range(5):
        for j in range(7): s.cyl((X0-.15+i*.075,-.30+j*.07,.62),(X0-.15+i*.075,-.30+j*.07,.638),.012,gd,seg=14) if (i+j)%2 else s.box((X0-.15+i*.075,-.30+j*.07,.623),(.045,.032,.01),blk)
    # control wheels and seats
    for x in (0,-1.06):
        col=s.mat('col',(.035,.035,.038),rough=.45); s.path([(x,-.62,.02),(x,-.60,.40),(x,-.53,.70),(x,-.49,.76)],.022,col); bevel(s.box((x,-.475,.765),(.13,.05,.075),col),.012)
        for sg in (-1,1): s.path([(x+sg*.05,-.475,.755),(x+sg*.13,-.475,.735),(x+sg*.172,-.470,.755),(x+sg*.183,-.465,.81),(x+sg*.178,-.465,.875),(x+sg*.165,-.468,.905)],.0155,col)
        if seats:
            bevel(s.box((x,.02,.43),(.46,.46,.11),seat),.03); b=bevel(s.box((x,.30,.82),(.44,.11,.74),seat),.04); b.rotation_euler.x=-.12; w=bevel(s.box((x,.265,.86),(.40,.07,.62),wool),.03); w.rotation_euler.x=-.12; h=bevel(s.box((x,.375,1.32),(.26,.09,.17),seat),.03); s.box((x,.05,.2),(.30,.34,.38),gd)
            for sg in (-1,1): bevel(s.box((x+sg*.27,.10,.70),(.055,.34,.045),seat),.015)
    return R
def world(s,el=12,az=60,sky=.16,sun=4.2,col=(1,.64,.38)):
    """Evening sky and sun; az: where the sun stands, degrees from straight ahead (-Y) towards the captain's side (+X)."""
    sc=s.scene; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; T=w.node_tree; k=T.nodes.new('ShaderNodeTexSky'); k.sky_type='MULTIPLE_SCATTERING'; d=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),0)); k.sun_elevation=math.radians(max(5,el*.6)); k.sun_rotation=math.atan2(d.x,d.y); k.altitude=9000; k.sun_disc=False; T.links.new(k.outputs[0],T.nodes['Background'].inputs[0]); T.nodes['Background'].inputs[1].default_value=sky
    L=bpy.data.lights.new('s','SUN'); L.energy=sun; L.color=col; L.angle=.02; o=s.link(bpy.data.objects.new('s',L)); v=Vector((d.x*math.cos(math.radians(el)),d.y*math.cos(math.radians(el)),math.sin(math.radians(el)))); o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); return o
