"""A sea of cumulus clouds, and a twin-engine airliner in real proportions with an invented livery. All geometry, so light and parallax are true."""
import numpy as np, math
def noise(x,y,seed):
    r=np.random.default_rng(seed); g=r.random((256,256)); xi,yi=np.floor(x).astype(int),np.floor(y).astype(int); u,v=x-xi,y-yi; u,v=u*u*(3-2*u),v*v*(3-2*v); G=lambda a,b:g[a%256,b%256]
    return (G(xi,yi)*(1-u)+G(xi+1,yi)*u)*(1-v)+(G(xi,yi+1)*(1-u)+G(xi+1,yi+1)*u)*v
def fbm(x,y,seed,o=4): return sum(noise(x*2**i,y*2**i,seed+i)*.5**i for i in range(o))/sum(.5**i for i in range(o))
def domes(x,y,seed):
    r=np.random.default_rng(seed); jx,jy,hh=r.random((256,256)),r.random((256,256)),.55+.45*r.random((256,256)); xi,yi=np.floor(x).astype(int),np.floor(y).astype(int); best=np.zeros_like(x)
    for a in (-1,0,1):
        for b in (-1,0,1):
            i,j=(xi+a)%256,(yi+b)%256; d2=(x-xi-a-jx[i,j])**2+(y-yi-b-jy[i,j])**2; best=np.maximum(best,hh[i,j]*np.sqrt(np.maximum(0,1-d2/.95)))
    return best
def height(X,Y,seed=3):
    x,y=X/1000,Y/1000; wx,wy=x+.35*fbm(x*1.1,y*1.1,91,3),y+.35*fbm(x*1.1+9,y*1.1,92,3); big=np.clip((fbm(x*.16,y*.16,seed,3)-.36)/.34,0,1)**1.3
    h=520*big; amp=230+330*big
    for k,(f,a) in enumerate(((.42,1.0),(1.0,.55),(2.3,.30),(5.1,.15),(11,.075),(24,.035))): h=h+amp*a*domes(wx*f+k*7.3,wy*f+k*3.1,seed+10+k)
    return h
def sea(bpy,cx=0,cy=0,z=-3200,n=1100,far=60000,mat=None,seed=3):
    t=np.linspace(-1,1,n); g=np.sign(t)*(abs(t)*.10+abs(t)**3.2*.90)*far; X,Y=np.meshgrid(g,g); Z=height(X+cx,Y+cy,seed)*(1-.72*np.clip(np.hypot(X,Y)/22000,0,1)**.8)+500*np.clip(np.hypot(X,Y)/22000,0,1)-(X**2+Y**2)/(2*6.37e6); co=np.stack([X,Y,Z+z],-1).reshape(-1,3).astype('f4')
    i=np.arange(n*n).reshape(n,n); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
    me=bpy.data.meshes.new('clouds'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel().astype('i4')); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype='i4')); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); me.update()
    if mat: me.materials.append(mat)
    o=bpy.data.objects.new('clouds',me); bpy.context.scene.collection.objects.link(o); return o
def material(bpy,haze=(.62,.50,.50),far=45000):
    m=bpy.data.materials.new('cloud'); m.use_nodes=True; T=m.node_tree; T.nodes.clear(); N=T.nodes.new; L=T.links.new; out=N('ShaderNodeOutputMaterial'); d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.94,.94,.95,1); tr=N('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value=(.95,.90,.88,1); a=N('ShaderNodeMixShader'); a.inputs[0].default_value=.5; L(d.outputs[0],a.inputs[1]); L(tr.outputs[0],a.inputs[2])
    cam=N('ShaderNodeCameraData'); mr=N('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value,mr.inputs[2].default_value,mr.inputs[3].default_value,mr.inputs[4].default_value=1500,far,0,.92; L(cam.outputs['View Distance'],mr.inputs[0]); e=N('ShaderNodeEmission'); e.inputs[0].default_value=(*haze,1); b=N('ShaderNodeMixShader'); L(mr.outputs[0],b.inputs[0]); L(a.outputs[0],b.inputs[1]); L(e.outputs[0],b.inputs[2]); L(b.outputs[0],out.inputs[0]); return m


def airliner(bpy, tail=(.36,.022,.02)):
    from mathutils import Vector
    C=bpy.context.scene.collection
    def mat(n,c,rough=.3,metal=0,coat=0,emit=0):
        m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
        if emit: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=emit
        return m
    M=dict(white=mat('white',(.80,.80,.79),.28,0,.6),grey=mat('grey',(.36,.37,.39),.42,.3),metal=mat('metal',(.72,.72,.74),.22,1),dark=mat('dark',(.012,.013,.016),.35),glass=mat('glass',(.01,.013,.02),.05,0,1),red=mat('red',(.36,.022,.02),.3,0,.6),navy=mat('navy',(.02,.035,.09),.3,0,.6),fan=mat('fan',(.20,.21,.23),.32,.9))
    root=bpy.data.objects.new('plane',None); C.objects.link(root)
    def mesh(n,v,f,ms,idx=None,smooth=True,parent=root,loc=(0,0,0)):
        me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,p)) for p in v],[],[tuple(map(int,q)) for q in f]); [me.materials.append(m) for m in ms]
        if idx is not None: me.polygons.foreach_set('material_index',np.asarray(idx,'i4'))
        me.polygons.foreach_set('use_smooth',np.full(len(f),smooth)); me.update(); o=bpy.data.objects.new(n,me); C.objects.link(o); o.parent=parent; o.location=loc; return o
    # fuselage: stations (y, radius w, radius h, centre z)
    R=2.51; L=48.5; ys=np.concatenate([np.linspace(0,1,10)**1.8*6.5,np.linspace(6.8,32,64),np.linspace(32.5,L,32)]); seg=96; V=[];F=[];I=[]
    def station(y):
        if y<7: k=min(1,y/7); r=R*(1-(1-k)**2.3)**.56; return max(.02,r),max(.02,r*.98),-.62*(1-k)**1.7
        if y>31: k=(y-31)/(L-31); r=R*(1-k**1.75)*.97+.16*k; return r+.03*R*(1-k),r*1.0+.03*R*(1-k),1.55*k**1.5
        return R,R*1.02,0
    S=[station(y) for y in ys]
    for y,(w,h,z) in zip(ys,S): V+=[(w*math.sin(2*math.pi*i/seg),y,z+h*math.cos(2*math.pi*i/seg)) for i in range(seg)]
    for k in range(len(ys)-1):
        for i in range(seg):
            a=(i+.5)*360/seg; a=min(a,360-a); F.append((k*seg+i,k*seg+(i+1)%seg,(k+1)*seg+(i+1)%seg,(k+1)*seg+i)); I.append(1 if a>112 else 2 if 101<a<=112 else 0)
    F.append(tuple(range(seg))); I.append(0); mesh('fus',V,F,[M['white'],M['grey'],M['red']],I)
    def skin(y,ang,off=.012):
        w,h,z=station(y); a=math.radians(ang); return ((w+off)*math.sin(a),y,z+(h+off)*math.cos(a))
    # windows, doors
    v=[];f=[]; v2=[];f2=[]
    def patch(v,f,y0,y1,a0,a1,side,n=4,off=.012):
        b=len(v)
        for y in (y0,y1): v+= [skin(y,side*(a0+(a1-a0)*i/n),off) for i in range(n+1)]
        f+= [(b+i,b+i+1,b+n+2+i,b+n+1+i) for i in range(n)]
    for side in (-1,1):
        for k in range(62):
            y=8.9+k*.51
            if y>40 or abs(y-21.5)<.6: continue
            patch(v,f,y,y+.25,77.5,86.5,side)
        for y in (7.0,21.1,38.8):
            for a,b,c,d in ((y,y+.04,66,112),(y+1.05,y+1.09,66,112),(y,y+1.09,66,66.9),(y,y+1.09,111.1,112)): patch(v2,f2,a,b,c,d,side,8,.006)
    mesh('win',v,f,[M['glass']]); mesh('door',v2,f2,[M['dark']])
    v=[];f=[]
    for side in (-1,1):
        for y0,y1,a0,a1 in ((2.05,2.75,4,33),(2.25,3.05,36,58),(2.75,3.65,60,76)): patch(v,f,y0,y1,a0,a1,side,10,.02)
    mesh('cockpit',v,f,[M['glass']])
    # wings: loft of aerofoils (span x, leading edge y, z, chord, thickness)
    def foil(n=22):
        x=(1-np.cos(np.linspace(0,math.pi,n)))/2; t=5*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); cam=.02*np.sin(math.pi*x**.8); return np.concatenate([np.stack([x,cam+t],1),np.stack([x,cam-t*.8],1)[::-1][1:-1]])
    P=foil()
    def loft(st,m,name,vertical=False):
        v=[];f=[];n=len(P)
        for s in st:
            x,y,z,c,t=s
            for a,b in P: v.append((b*c*t,y+a*c,z) if vertical else (x,y+a*c,z+b*c*t))
        for k in range(len(st)-1): f+=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for i in range(n)]
        f+=[tuple(range(n)),tuple(range((len(st)-1)*n,len(st)*n))]; o=mesh(name,v,f,[m]); return o
    for s in (-1,1):
        loft([(s*x,y,z,c,t) for x,y,z,c,t in ((1.2,16.2,-1.55,11.0,.15),(2.6,17.0,-1.45,9.9,.145),(7.9,20.9,-.75,6.7,.12),(16,26.3,.35,4.4,.11),(22.8,30.9,1.45,2.6,.10),(23.8,32.0,1.66,1.5,.09))],M['grey'],'wing')
        loft([(s*x,y,z,c,t) for x,y,z,c,t in ((.3,41.0,1.3,5.4,.10),(1.2,41.6,1.35,5.1,.10),(9.0,47.3,2.1,2.2,.09),(9.4,47.9,2.15,1.5,.08))],M['grey'],'stab')
        for x,y,z in ((11,25.4,-.32),(15.5,28.4,.25),(6.1,25.2,-1.1)):   # flap fairings
            v=[];f=[]
            for k in range(13):
                q=k/12; r=.28*math.sin(math.pi*min(1,q*.98+.02))**.7+.01; v+=[(s*x+r*.7*math.sin(j*math.pi/6),y+q*4.2,z-.28+r*math.cos(j*math.pi/6)) for j in range(12)]
            f=[(k*12+j,k*12+(j+1)%12,(k+1)*12+(j+1)%12,(k+1)*12+j) for k in range(12) for j in range(12)]; mesh('fair',v,f,[M['grey']])
    loft([(0,36.6,1.9,9.6,.05),(0,38.2,2.7,8.2,.10),(0,45.3,10.4,3.5,.09),(0,45.9,10.9,2.7,.07)],M['red'],'fin',True)
    # engines
    fans=[]
    for s in (-1,1):
        e=bpy.data.objects.new('engine',None); C.objects.link(e); e.parent=root; e.location=(s*7.9,16.4,-2.55)
        def spin(prof,m,n='nac',seg=72,par=e): 
            v=[(r*math.sin(2*math.pi*i/seg),y,r*math.cos(2*math.pi*i/seg)) for y,r in prof for i in range(seg)]; return mesh(n,v,[(k*seg+i,k*seg+(i+1)%seg,(k+1)*seg+(i+1)%seg,(k+1)*seg+i) for k in range(len(prof)-1) for i in range(seg)],[m],parent=par)
        lip=[(.28+.28*-math.cos(a),1.27+.135*math.sin(a)) for a in np.linspace(-1.3,1.5,14)]; spin(lip,M['metal'])
        spin([(.27,1.40),(.8,1.47),(1.8,1.50),(3.0,1.42),(4.1,1.20),(4.12,1.16)],M['white']); spin([(.20,1.14),(.6,1.15),(1.3,1.20),(1.6,1.20)],M['grey']); spin([(3.4,.95),(4.3,.86),(5.4,.62),(5.42,.58)],M['metal']); spin([(4.6,.5),(6.1,.06)],M['dark']); spin([(1.58,1.2),(1.6,.05)],M['dark']); spin([(4.05,1.17),(4.0,.5)],M['dark'])
        fan=bpy.data.objects.new('fan',None); C.objects.link(fan); fan.parent=e; fan.location=(0,1.15,0); fans.append(fan)
        spin([(-.62,.004),(-.56,.06),(-.40,.16),(-.18,.27),(.05,.35),(.35,.38)],M['dark'],par=fan)
        a=np.linspace(0,1,9); q=[(.075*math.cos(5.2*k+1)*1*(1-k*.2)+0,-.60+.56*k,.10+.22*k) for k in a]
        v=[];f=[];NB=34
        for b in range(NB):
            o=len(v)
            for k in range(8):
                r=.34+k/7*.80; tw=math.radians(28+36*k/7); ch=.155+.05*k/7
                for d,bow in ((-1,0),(-.4,.02),(.3,.022),(1,0)):
                    th=2*math.pi*b/NB+(d*ch*math.sin(tw)+bow)/r*.95; v.append((r*math.sin(th),d*ch*math.cos(tw),r*math.cos(th)))
            f+=[(o+k*4+i,o+k*4+i+1,o+k*4+5+i,o+k*4+4+i) for k in range(7) for i in range(3)]
        mesh('blades',v,f,[M['fan']],parent=fan)
        sw=[]; fc=[]   # white spiral on the spinner
        for j,k in enumerate(np.linspace(0,1,40)):
            rr=.05+.25*k; yy=-.575+.40*k**1.25-.014; an=k*2*math.pi*1.1
            for w in (0,.22): sw.append((rr*math.sin(an+w),yy,rr*math.cos(an+w)))
            if j: fc.append((2*j-2,2*j-1,2*j+1,2*j))
        mesh('spiral',sw,fc,[M['white']],parent=fan)
        mesh('pylon',[(-.17,1.2,1.35),(.17,1.2,1.35),(.17,5.6,1.0),(-.17,5.6,1.0),(-.14,3.2,2.25),(.14,3.2,2.25),(.14,9.0,1.75),(-.14,9.0,1.75)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(0,3,2,1)],[M['white']],smooth=False,parent=e)
    return root,fans,M
