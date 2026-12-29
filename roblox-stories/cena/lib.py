import sys; sys.path.append('/usr/local/lib/python3.13/site-packages')
import bpy, math, random, os
from mathutils import Vector, Matrix, Euler
ROOT='/tmp/claude-0/s/214345447216/scratchpad/proj/'; TEX=ROOT+'tex/'
R=math.radians
def lin(h):
    h=h.lstrip('#'); h=h if len(h)==6 else ''.join(q*2 for q in h); v=[int(h[i:i+2],16)/255 for i in(0,2,4)]; return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in v)
_m={}
def mat(name,col='ffffff',rough=.5,tex=None,emit=0,metal=0,alpha_over=None,scale=None,bump=0,spec=.4,coat=0,ecol=None,tint=None):
    if name in _m: return _m[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links
    b.inputs['Base Color'].default_value=(*lin(col),1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Specular IOR Level'].default_value=spec
    if coat: b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.15
    out=None
    if tex:
        t=nt.nodes.new('ShaderNodeTexImage'); t.name='TEX'; t.image=bpy.data.images.load(TEX+tex,check_existing=True); out=t.outputs['Color']
        if scale:
            uv=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(*scale,1) if len(scale)==2 else scale; L.new(uv.outputs['UV'],mp.inputs['Vector']); L.new(mp.outputs['Vector'],t.inputs['Vector'])
        if tint:
            mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=1; L.new(out,mx.inputs['A']); mx.inputs['B'].default_value=(*lin(tint),1); out=mx.outputs['Result']
        L.new(out,b.inputs['Base Color'])
        if bump:
            bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02; L.new(t.outputs['Color'],bp.inputs['Height']); L.new(bp.outputs['Normal'],b.inputs['Normal'])
    if emit:
        b.inputs['Emission Strength'].default_value=emit
        if out: L.new(out,b.inputs['Emission Color'])
        else: b.inputs['Emission Color'].default_value=(*lin(ecol or col),1)
    _m[name]=m; return m
def facemat(name,skin,img):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links; b.inputs['Roughness'].default_value=.42; b.inputs['Specular IOR Level'].default_value=.35
    t=nt.nodes.new('ShaderNodeTexImage'); t.name='FACE'; t.extension='CLIP'; t.interpolation='Cubic'
    if img: t.image=bpy.data.images.load(img,check_existing=True)
    mx=nt.nodes.new('ShaderNodeMix'); mx.name='MIX'; mx.data_type='RGBA'; mx.inputs['A'].default_value=(*lin(skin),1)
    L.new(t.outputs['Color'],mx.inputs['B']); L.new(t.outputs['Alpha'],mx.inputs['Factor']); L.new(mx.outputs['Result'],b.inputs['Base Color']); return m
def obj(name,verts,faces,mats,parent=None,uvs=None,smooth=35,mi=None,loc=(0,0,0),rot=(0,0,0)):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces)
    for m in(mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if mi: me.polygons.foreach_set('material_index',mi)
    if uvs:
        u=me.uv_layers.new(name='UVMap'); fl=[]
        for p in me.polygons:
            for li in p.loop_indices: fl+=list(uvs(p.index,li,me.loops[li].vertex_index,me))
        u.data.foreach_set('uv',fl)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=R(smooth))
    me.validate(); me.update(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=parent; o.location=loc; o.rotation_euler=[R(a) for a in rot]; return o
def empty(name,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(o); o.parent=parent; o.location=loc; return o
def rrect(hx,hy,r,n=5):
    r=min(r,hx*.999,hy*.999); P=[]
    for (sx,sy,a0) in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(n):
            a=R(a0+90*i/(n-1)); P.append((sx*(hx-r)+r*math.cos(a),sy*(hy-r)+r*math.sin(a)))
    return P
def selli(hx,hy,e,n=32):
    P=[]
    for i in range(n):
        a=2*math.pi*i/n; c,s=math.cos(a),math.sin(a); P.append((hx*math.copysign(abs(c)**(2/e),c),hy*math.copysign(abs(s)**(2/e),s)))
    return P
def loft(name,rings,mats,parent=None,uvs=None,mi=None,smooth=35,**k):
    """rings: lista de (z,[(x,y)...])"""
    n=len(rings[0][1]); V=[(x,y,z) for z,P in rings for x,y in P]; F=[]
    for j in range(len(rings)-1):
        for i in range(n): F.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    F.append(tuple(range(n-1,-1,-1))); F.append(tuple((len(rings)-1)*n+i for i in range(n)))
    return obj(name,V,F,mats,parent,uvs,smooth,mi,**k)
def rbox(name,sx,sy,sz,m,parent=None,loc=(0,0,0),rot=(0,0,0),b=.06,c=.06,z0=None,taper=(1,1),n=4,uvs=None,seg=3,shift=(0,0)):
    """caixa arredondada; b=bisel vertical, c=raio canto; z de z0 ate z0+sz"""
    hx,hy=sx/2,sy/2; z0=-sz/2 if z0 is None else z0; b=min(b,sz*.49)
    def S(t,ins):
        kx=taper[0]+(1-taper[0])*t; ky=taper[1]+(1-taper[1])*t
        return [(x+shift[0]*(1-t),y+shift[1]*(1-t)) for x,y in rrect(hx*kx-ins,hy*ky-ins,max(c-ins*.5,.004),n)]
    lo=[(b*(1-math.cos(math.pi/2*i/seg)),b*(1-math.sin(math.pi/2*i/seg))) for i in range(seg+1)]
    rings=[(z0+dz,S(dz/sz,ins)) for dz,ins in lo]+[(z0+sz-dz,S(1-dz/sz,ins)) for dz,ins in reversed(lo)]
    return loft(name,rings,m,parent,uvs,loc=loc,rot=rot)
def cyl(name,r,h,m,parent=None,loc=(0,0,0),rot=(0,0,0),n=20,r2=None,b=.02,z0=None):
    r2=r if r2 is None else r2; z0=-h/2 if z0 is None else z0; cs=[(math.cos(2*math.pi*i/n),math.sin(2*math.pi*i/n)) for i in range(n)]; b=min(b,h*.4,min(r,r2)*.9)
    return loft(name,[(z0,[(x*(r-b),y*(r-b)) for x,y in cs]),(z0+b,[(x*r,y*r) for x,y in cs]),(z0+h-b,[(x*r2,y*r2) for x,y in cs]),(z0+h,[(x*(r2-b),y*(r2-b)) for x,y in cs])],m,parent,loc=loc,rot=rot,smooth=40)
def ball(name,rx,ry,rz,m,parent=None,loc=(0,0,0),n=20,k=10,z0=-1,z1=1,uvs=None):
    rg=[]
    for j in range(k+1):
        z=z0+(z1-z0)*j/k; z=max(-.995,min(.995,z)); q=math.sqrt(1-z*z); rg.append((z*rz,[(q*rx*math.cos(2*math.pi*i/n),q*ry*math.sin(2*math.pi*i/n)) for i in range(n)]))
    return loft(name,rg,m,parent,uvs,loc=loc,smooth=60)
def quad(name,w,h,m,parent=None,loc=(0,0,0),rot=(0,0,0),uvscale=(1,1)):
    """plano vertical voltado para -Y"""
    V=[(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)]; U=[(0,0),(uvscale[0],0),(uvscale[0],uvscale[1]),(0,uvscale[1])]
    return obj(name,V,[(0,1,2,3)],m,parent,lambda f,l,v,me:U[v],0,loc=loc,rot=rot)
def slab(name,x0,x1,y0,y1,z,m,uv=4.0,parent=None):
    V=[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]; return obj(name,V,[(0,1,2,3)],m,parent,lambda f,l,v,me:(V[v][0]/uv,V[v][1]/uv),0)
def wall(name,p0,p1,z0,z1,m,uv=4.0,parent=None):
    (x0,y0),(x1,y1)=p0,p1; d=math.hypot(x1-x0,y1-y0); V=[(x0,y0,z0),(x1,y1,z0),(x1,y1,z1),(x0,y0,z1)]; U=[(0,z0/uv),(d/uv,z0/uv),(d/uv,z1/uv),(0,z1/uv)]; return obj(name,V,[(0,1,2,3)],m,parent,lambda f,l,v,me:U[v],0)
# ------------------------------------------------------------ mechas de cabelo
def crom(P,t):
    n=len(P)-1; x=min(max(t*n,0),n-1e-6); i=int(x); f=x-i; g=lambda k:Vector(P[max(0,min(n,k))]); a,b,c,d=g(i-1),g(i),g(i+1),g(i+2)
    return .5*((2*b)+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f**3)
def strand(name,pts,w,m,parent,cen=(0,0,.75),th=.11,seg=8,prof=12,wend=None,tw=None,u0=0,u1=1,ridge=.20):
    """mecha facetada com sulcos; pts=linha central; w=largura (float ou lista)"""
    V=[];F=[];UV=[]; cen=Vector(cen); W=w if isinstance(w,(list,tuple)) else [w*.75,w,w,w*.92]
    for j in range(seg+1):
        t=j/seg; p=crom(pts,t); T=(crom(pts,min(1,t+.02))-crom(pts,max(0,t-.02))).normalized(); O=(p-cen); O=(O-T*O.dot(T)); O=O.normalized() if O.length>1e-4 else Vector((0,-1,0))
        S=T.cross(O).normalized(); ww=crom([(q,0,0) for q in W],t).x/2; thk=th*(.75+.5*math.sin(math.pi*min(1,t*1.1)))
        if tw: a=R(tw*t); O,S=O*math.cos(a)+S*math.sin(a),S*math.cos(a)-O*math.sin(a)
        for i in range(prof+1):
            u=-1+2*i/prof; o=thk*((1-abs(u)**5)*(.80+.20*(1-u*u))+ridge*math.cos(u*math.pi*3.0)*(1-abs(u)**5)); V.append(tuple(p+S*(u*ww)+O*o)); UV.append((u0+(u1-u0)*(u+1)/2,1-t))
        for i in range(prof,-1,-1):
            u=-1+2*i/prof; V.append(tuple(p+S*(u*ww*.92)-O*thk*.55*(1-abs(u)**3))); UV.append((u0+(u1-u0)*(u+1)/2,1-t))
    n=2*(prof+1)
    for j in range(seg):
        for i in range(n): F.append((j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n))
    F.append(tuple(range(n))); F.append(tuple(seg*n+i for i in range(n-1,-1,-1)))
    return obj(name,V,F,m,parent,lambda f,l,v,me:UV[v],32)
# ------------------------------------------------------------ PERSONAGEM
HEAD=dict(hx=.68,hy=.66,h=1.36)
J=['lt','ut','neck','shR','elR','haR','shL','elL','haL','hipR','knR','anR','hipL','knL','anL']
class Char:
    def __init__(s,name,skin='e9e9ea',sleeve='0d0d0e',torso=None,jacket=None,pants=None,shoe='f4f4f2',sole='dcdcda',face=None,scale=1.0,longsleeve=False,hair=None,shoe2=None,belly=1.0,lite=False):
        s.name=name; s.scale=scale; s.lite=lite
        sk=mat('skin_'+skin,skin,.45,spec=.35); sl=sleeve if not isinstance(sleeve,str) else mat('slv_'+sleeve,sleeve,.7); pm=pants or mat('pants_def','2a3050',.8); jm=jacket or sl; tm=torso or jm
        s.root=empty(name+'_root'); s.body=empty(name+'_body',s.root); s.j={}
        def jt(n,par,loc): e=empty(f'{name}_{n}',par,loc); s.j[n]=e; return e
        HZ=2.36
        lt=jt('lt',s.body,(0,0,HZ)); ut=jt('ut',lt,(0,0,.72)); nk=jt('neck',ut,(0,0,1.48))
        # tronco: textura frontal projetada
        TH=2.2
        def tw(z): return 0.955+.075*(z/TH)
        def sec(z,ins=0): k=tw(z); return rrect(k*belly-ins,.50*belly-ins,.13,5)
        def tuv(z0):
            def f(fi,l,v,me):
                c=me.vertices[v].co; return ((c.x/1.03+1)/2,(c.z+z0)/TH)
            return f
        def tor(nm,par,z0,z1,bt,bb):
            rg=[]; b=.07
            for q in((0,b),(b*.3,b*.3),(b,0)) if bb else ((0,0),): rg.append((z0+q[0]-z0,sec(z0+q[0],q[1])))
            for q in(((b,0),(b*.3,b*.3),(0,b)) if bt else ((.42,.006),(.36,.026),(0,.115))): rg.append((z1-q[0]-z0,sec(z1-q[0],q[1])))
            n=20; mi=[]
            for j in range(len(rg)-1):
                for i in range(n):
                    P=rg[j][1]; x0,y0=P[i]; x1,y1=P[(i+1)%n]; mi.append(0 if (y0+y1)/2<-.36*belly else 1)
            mi+=[1,1]
            return loft(f'{name}_{nm}',rg,[tm,jm],par,tuv(z0),mi)
        tor('ltm',lt,0,1.12,False,True); tor('utm',ut,.72,2.2,True,False)
        cyl(name+'_nk',.36,.2,sk,ut,(0,0,1.46))
        # cabeca
        H=HEAD; n=36; rg=[]; b=.17
        for i in range(6):
            a=math.pi/2*i/5; ins=b*(1-math.sin(a)); rg.append((b*(1-math.cos(a)),selli(H['hx']-ins,H['hy']-ins,3.3,n)))
        for i in range(6):
            a=math.pi/2*i/5; ins=b*(1-math.cos(a)); rg.append((H['h']-b*(1-math.sin(a)),selli(H['hx']-ins,H['hy']-ins,3.3,n)))
        s.fm=facemat(name+'_face',skin,face); mi=[]
        for j in range(len(rg)-1):
            for i in range(n): mi.append(1 if (rg[j][1][i][1]+rg[j][1][(i+1)%n][1])/2<-.1 else 0)
        mi+=[0,0]
        s.head=loft(name+'_head',rg,[sk,s.fm],nk,lambda f,l,v,me:((me.vertices[v].co.x+.68)/1.36,me.vertices[v].co.z/1.36),mi,loc=(0,0,.02),smooth=60)
        # bracos
        for sd,sg in(('R',-1),('L',1)):
            sh=jt('sh'+sd,ut,(sg*1.20,0,1.16)); el=jt('el'+sd,sh,(sg*.02,0,-.80)); ha=jt('ha'+sd,el,(0,0,-.78))
            rbox(f'{name}_ua{sd}',.74,.86,1.12,sl,sh,(0,0,0),b=.09,c=.12,z0=-.84,taper=(1.0,1.0),shift=(sg*.03,0))
            if not longsleeve:
                rbox(f'{name}_cuff{sd}',.765,.885,.06,mat('cuff_'+name,'26262a',.7),sh,(sg*.03,0,0),b=.02,c=.13,z0=-.85)
            lm=sl if longsleeve else sk
            ball(f'{name}_elb{sd}',.34,.36,.36,lm,el,(0,0,0),n=14,k=6)
            rbox(f'{name}_la{sd}',.70,.80,.86,lm,el,b=.09,c=.12,z0=-.80,taper=(.97,.97))
            # mao: palma + dedos + polegar (formato da referencia)
            rbox(f'{name}_pm{sd}',.62,.66,.36,sk,ha,(0,0,0),b=.09,c=.11,z0=-.33)
            rbox(f'{name}_fg{sd}',.27,.64,.46,sk,ha,(sg*.17,0,-.24),(0,sg*16,0),b=.08,c=.09,z0=-.44)
            rbox(f'{name}_th{sd}',.23,.30,.36,sk,ha,(-sg*.17,-.12,-.22),(0,-sg*20,0),b=.07,c=.08,z0=-.34)
        # pernas
        so=mat('sole_'+sole,sole,.55); sm=mat('shoe_'+shoe,shoe,.45)
        for sd,sg in(('R',-1),('L',1)):
            hp=jt('hip'+sd,lt,(sg*.49,0,0)); kn=jt('kn'+sd,hp,(0,0,-1.12)); an=jt('an'+sd,kn,(0,0,-.90))
            def uvp(a,b_): 
                return lambda f,l,v,me:((math.atan2(me.vertices[v].co.y,me.vertices[v].co.x)/(2*math.pi)+.75)%1.0*1.0 if False else (me.vertices[v].co.x+me.vertices[v].co.y*(1 if me.vertices[v].co.x>0 else -1))*.5+.5+sg*.23, a+(b_-a)*(me.vertices[v].co.z+1.14)/1.3)
            rbox(f'{name}_ul{sd}',.965,.98,1.24,pm,hp,b=.05,c=.12,z0=-1.15,uvs=lambda f,l,v,me:((me.vertices[v].co.x+me.vertices[v].co.y)*.42+.5,1-(-me.vertices[v].co.z+.09)/2.16))
            ball(f'{name}_kne{sd}',.46,.47,.44,pm,kn,n=14,k=6,uvs=lambda f,l,v,me:(me.vertices[v].co.x*.4+.5,.72+me.vertices[v].co.z*.25))
            rbox(f'{name}_ll{sd}',.955,.97,1.04,pm,kn,b=.05,c=.12,z0=-.98,uvs=lambda f,l,v,me:((me.vertices[v].co.x+me.vertices[v].co.y)*.42+.5,1-(1.12-me.vertices[v].co.z+.09)/2.16))
            # tenis: sola canelada + biqueira
            N=72 if not lite else 28
            def ss(hx,hyb,hyf,rib=0): 
                P=[]
                for i in range(N):
                    a=2*math.pi*i/N; c,q=math.cos(a),math.sin(a); e=2/3.0; k=1+(rib if i%2 else 0); hy=hyf if q<0 else hyb; P.append((hx*k*math.copysign(abs(c)**e,c),hy*k*math.copysign(abs(q)**e,q)))
                return P
            z=-.34
            loft(f'{name}_so{sd}',[(z,ss(.47,.46,.70,.0)),(z+.02,ss(.495,.49,.74,.022)),(z+.13,ss(.495,.49,.74,.022)),(z+.15,ss(.475,.47,.72,0))],so,an,smooth=20)
            loft(f'{name}_sh{sd}',[(z+.14,ss(.47,.47,.70)),(z+.22,ss(.465,.465,.685)),(z+.31,ss(.44,.46,.62)),(z+.38,ss(.39,.45,.52)),(z+.43,ss(.32,.42,.40))],sm,an,smooth=60)
        if hair: hair(s,nk)
        s.root.scale=(scale,)*3
    def face(s,path):
        t=s.fm.node_tree.nodes['FACE']; im=bpy.data.images.load(path,check_existing=True); t.image=im
    def pose(s,p):
        """p: dict com ângulos semânticos em graus + 'loc','yaw','up' """
        g=lambda k,d=0.0:p.get(k,d)
        s.root.location=p.get('loc',(0,0,0)); s.root.rotation_euler=(0,0,R(g('yaw')))
        s.body.location=(g('bx'),g('by'),g('bz')); s.body.rotation_euler=(R(g('pitch')),R(g('roll')),R(g('spin')))
        sq=g('sq',1.0); s.body.scale=(1/math.sqrt(sq),1/math.sqrt(sq),sq)
        T=lambda n,a,b,c:setattr(s.j[n],'rotation_euler',Euler((R(a),R(b),R(c)),'XYZ'))
        T('lt',g('lt_p'),g('lt_r'),g('lt_y')); T('ut',g('ut_p'),g('ut_r'),g('ut_y'))
        s.j['neck'].rotation_euler=Euler((R(g('hp')),R(g('hr')),R(g('hy'))),'XYZ'); hs=g('hs',1.0); s.j['neck'].scale=(hs,)*3
        for sd,sg in(('R',1),('L',-1)):
            m=Matrix.Rotation(-R(g('f'+sd)),3,'X')@Matrix.Rotation(sg*R(g('o'+sd,6)),3,'Y')@Matrix.Rotation(sg*R(g('t'+sd)),3,'Z'); s.j['sh'+sd].rotation_euler=m.to_euler()
            s.j['el'+sd].rotation_euler=(-R(g('e'+sd,8)),0,0); s.j['ha'+sd].rotation_euler=(R(g('w'+sd)),R(sg*g('wo'+sd)),R(sg*g('wt'+sd)))
            m=Matrix.Rotation(-R(g('lf'+sd)),3,'X')@Matrix.Rotation(sg*R(g('lo'+sd)),3,'Y')@Matrix.Rotation(-sg*R(g('lt'+sd)),3,'Z'); s.j['hip'+sd].rotation_euler=m.to_euler()
            s.j['kn'+sd].rotation_euler=(R(g('k'+sd)),0,0); s.j['an'+sd].rotation_euler=(R(g('a'+sd)),0,0)
# ------------------------------------------------------------ CABELOS / ACESSORIOS
def hair_bacon(c,nk):
    m=mat('hair_dec','ffffff',.52,tex='hair_dec.png',spec=.35); cap=mat('hair_dec_cap','5a2208',.6)
    # calota: cobre topo, laterais e nuca
    H=1.36; rg=[]; n=36
    def cp(z0,z1,fr):
        V=[];F=[]; k=8
        for j in range(k+1):
            t=j/k; a=math.pi/2*t
            for i in range(n):
                th=2*math.pi*i/n; cx,sy=math.cos(th),math.sin(th); front=max(0,-sy); low=z0+(fr-z0)*min(1,max(0,(front-.28)/.45)); x,y=selli(.735,.725,3.0,n)[i]
                z=low+(z1-.10-low)*min(1,t*1.25) if t<.8 else z1-.10+.10*math.sin((t-.8)/.2*math.pi/2); q=1 if t<.8 else math.cos((t-.8)/.2*math.pi/2)*.55+.45*(1-(t-.8)/.2)
                V.append((x*q,y*q,z))
        for j in range(k):
            for i in range(n): F.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
        F.append(tuple(k*n+i for i in range(n)))
        obj(c.name+'_cap',V,F,cap,nk,None,50)
    cp(.42,1.56,1.30)
    S=lambda nm,p,w,**k: strand(c.name+'_h'+nm,p,w,m,nk,**k)
    # frente (medidas tiradas da imagem de referencia)
    S('A',[(-.16,-.40,1.62),(-.02,-.70,1.71),(.12,-.86,1.50),(.165,-.88,1.20),(.15,-.85,.97)],[.22,.33,.33,.29],th=.085)
    S('B',[(.04,-.36,1.71),(.27,-.64,1.69),(.50,-.76,1.46),(.645,-.76,1.12),(.655,-.72,.76)],[.32,.44,.44,.34],th=.095)
    S('C',[(.20,-.05,1.73),(.55,-.34,1.67),(.80,-.46,1.42),(.89,-.46,1.0),(.88,-.44,.50)],[.42,.58,.60,.52],th=.09)
    S('D',[(-.24,-.38,1.55),(-.42,-.66,1.61),(-.60,-.80,1.44),(-.68,-.78,1.15),(-.66,-.74,.95)],[.2,.31,.31,.24],th=.085)
    S('E',[(-.30,-.10,1.62),(-.60,-.44,1.62),(-.82,-.56,1.35),(-.88,-.52,1.0),(-.82,-.50,.71)],[.32,.46,.46,.34],th=.09)
    S('F',[(-.66,-.60,1.38),(-.56,-.73,1.30),(-.50,-.75,1.2),(-.48,-.72,1.08)],[.34,.38,.36,.30],th=.06,u0=.0,u1=.35)
    S('F2',[(-.34,-.62,1.42),(-.20,-.71,1.40),(-.02,-.73,1.38),(.10,-.72,1.36)],[.18,.22,.22,.2],th=.05,u0=.0,u1=.3)
    # tufos do topo
    S('T1',[(-.10,.0,1.56),(-.34,-.18,1.66),(-.52,-.28,1.76),(-.60,-.32,1.83)],[.40,.36,.24,.06],th=.08)
    S('T2',[(-.36,.1,1.56),(-.62,-.12,1.62),(-.80,-.24,1.62),(-.92,-.28,1.58)],[.40,.38,.28,.12],th=.08)
    S('T3',[(.05,.2,1.60),(.05,-.12,1.73),(.02,-.34,1.75),(-.02,-.50,1.69)],[.6,.6,.48,.3],th=.08)
    S('T4',[(.45,.25,1.55),(.42,-.05,1.69),(.36,-.32,1.73),(.30,-.55,1.67)],[.6,.6,.5,.36],th=.08)
    # laterais e nuca
    k=0
    for a,zt,ze,w in((200,1.5,.62,.42),(178,1.5,.46,.46),(155,1.5,.50,.46),(130,1.52,.36,.48),(105,1.52,.44,.48),(80,1.52,.34,.48),(55,1.52,.42,.48),(30,1.5,.36,.46),(8,1.5,.48,.46),(-14,1.5,.40,.40)):
        x,y=math.cos(R(a)),math.sin(R(a)); rr=.80+.05*(k%2); f=lambda r,z:(x*r*(1.04),y*r,z)
        S(f'S{k}',[f(.22,1.60),f(.62,1.60+.05*(k%2)),f(rr,1.30),f(rr+.05,.92),f(rr+.03+.05*(k%3==0),ze)],[w*.7,w*1.12,w*1.2,w*.86],th=.085); k+=1
    S('S20',[(-.72,-.30,1.3),(-.88,-.36,1.1),(-.93,-.36,.85),(-.99,-.40,.60)],[.3,.36,.3,.16],th=.09)
def sword(c):
    p=empty(c.name+'_sword',c.j['lt'],(-1.10,-.34,.42)); p.rotation_euler=(R(24),R(-4),0)
    g=mat('sw_gray','b9bcc4',.35,metal=.5); k=mat('sw_black','141416',.6); cy=mat('sw_cy','6fe3ec',.3,emit=.35); mg=mat('sw_mg','c81fd8',.3,emit=.45); gr=mat('sw_gr','43e335',.3,emit=.4)
    cyl('sw1',.052,.62,k,p,(0,0,.33),n=12); 
    for i in range(6): cyl(f'sw_w{i}',.058,.03,mat('sw_k2','2b2b30',.5),p,(0,0,.08+i*.1),(8,0,0),n=12)
    cyl('sw2',.10,.12,g,p,(0,0,.70),n=8); cyl('sw3',.085,.03,cy,p,(0,0,.765),n=8); cyl('sw4',.13,.07,g,p,(0,0,-.01),n=8)
    for x in(-1,1): rbox('sw5',.07,.12,.14,k,p,(x*.10,0,-.10),b=.01,c=.01); rbox('sw6',.025,.13,.12,mg if x<0 else cy,p,(x*.15,0,-.05),b=.005,c=.005); rbox('sw7',.025,.08,.07,gr,p,(x*.13,.03,-.13),b=.005,c=.005)
    rbox('sw8',.09,.045,.24,cy,p,(0,0,-.17),b=.01,c=.015); rbox('sw9',.105,.04,.52,mg,p,(0,0,-.52),b=.01,c=.015); rbox('sw10',.10,.038,.46,gr,p,(0,0,-1.0),b=.03,c=.015,taper=(.55,1))
def hair_cap(col='1f8f8a',band='156f6b',hc='hair_brown'):
    def f(c,nk):
        m=mat('cap_'+col,col,.6); b=mat('capb_'+band,band,.6); hm=mat(hc,'fff',.4,tex=hc+'.png')
        c.hat=empty(c.name+'_hat',nk,(0,0,0))
        rg=[(1.02,selli(.74,.73,3,32)),(1.18,selli(.75,.74,3,32))]+[(1.18+.44*math.sin(a),selli(.75*math.cos(a)**.7+.002,.74*math.cos(a)**.7+.002,3,32)) for a in [math.pi/2*i/8 for i in range(1,9)]]
        loft(c.name+'_capm',rg,m,c.hat,smooth=50); cyl(c.name+'_capbt',.07,.06,b,c.hat,(0,0,1.62))
        # aba para tras
        V=[];F=[];n=12
        for r,z in((.0,1.06),(1.0,.98)):
            for zz in(0,.05):
                for i in range(n+1): a=R(20+140*i/n); V.append((math.cos(a)*.74*(1-.05*r),.40+math.sin(a)*(.32+.52*r),z+zz))
        q=n+1
        for i in range(n): F+=[(i,i+1,2*q+i+1,2*q+i),(q+i,3*q+i,3*q+i+1,q+i+1),(2*q+i,2*q+i+1,3*q+i+1,3*q+i)]
        obj(c.name+'_brim',V,F,b,c.hat,None,40)
        # faixa com abertura na testa
        loft(c.name+'_band',[(1.0,selli(.762,.752,3,32)),(1.10,selli(.762,.752,3,32))],b,c.hat,smooth=40)
        for i,(x,y,z1,w) in enumerate(((-.45,-.72,.98,.26),(-.18,-.74,.93,.28),(.12,-.74,.98,.3),(.42,-.72,.95,.28),(-.76,-.35,.62,.3),(.76,-.35,.62,.3),(-.78,.05,.5,.34),(.78,.05,.5,.34),(-.6,.6,.42,.4),(-.2,.74,.38,.44),(.25,.74,.42,.44),(.62,.58,.38,.4))):
            strand(c.name+f'_ch{i}',[(x*.92,y*.92,1.12),(x*1.02,y*1.02,1.04),(x*1.06,y*1.06,(1.0+z1)/2),(x*1.03,y*1.03,z1)],[w,w,w*.9,w*.35],hm,nk,th=.07,seg=5,prof=6)
    return f
def hair_prof(c,nk):
    hm=mat('hair_gray','fff',.35,tex='hair_gray.png',spec=.5)
    for i in range(9):
        x=-.62+i*.155; strand(c.name+f'_p{i}',[(x*.96,-.60,1.33),(x*1.0,-.52,1.56+.05*(1-abs(x))),(x*1.02,.0,1.60+.06*(1-abs(x))),(x*1.05,.52,1.44),(x*1.02,.76,1.0),(x*.95,.76,.52)],[.26,.32,.32,.32,.32,.26],hm,nk,th=.075,seg=10,prof=8,ridge=.08)
    for s in(-1,1):
        for k,y in enumerate((-.42,-.15,.12,.40)): strand(c.name+f'_ps{s}{k}',[(s*.60,y,1.50),(s*.745,y,1.32),(s*.77,y,1.0),(s*.75,y,.60 if k==0 else .48)],[.26,.30,.30,.24],hm,nk,th=.06,seg=6,prof=6)
    # oculos
    g=mat('glass_rim','caa14a',.25,metal=.9)
    for s in(-1,1):
        V=[];F=[];n=28;q=8; cx=s*.268
        for i in range(n):
            a=2*math.pi*i/n
            for k in range(q): b=2*math.pi*k/q; rr=.165+.017*math.cos(b); V.append((cx+rr*math.cos(a),-.735+.017*math.sin(b),.83+rr*.98*math.sin(a)))
        for i in range(n):
            for k in range(q): F.append((i*q+k,((i+1)%n)*q+k,((i+1)%n)*q+(k+1)%q,i*q+(k+1)%q))
        obj(c.name+'_gl',V,F,g,nk,None,60); rbox(c.name+'_tmp',.02,.74,.03,g,nk,(s*.70,-.36,.86),b=.005,c=.005)
        rbox(c.name+'_tm2',.27,.02,.03,g,nk,(s*.57,-.725,.86),(0,0,s*-0),b=.005,c=.005)
    rbox(c.name+'_br',.21,.02,.03,g,nk,(0,-.745,.86),b=.005,c=.005)
def hair_style(kind,tex):
    def f(c,nk):
        hm=mat(tex,'fff',.4,tex=tex+'.png',spec=.45); T=lambda i,p,w,**k: strand(c.name+f'_hs{i}',p,w,hm,nk,**{**dict(seg=6,prof=6,th=.09),**k})
        for i in range(7):   # topo
            x=-.57+i*.19; fr={'curto':1.12,'longo':1.02,'franja':.98,'topete':1.30,'coque':1.20}[kind]; T(i,[(x,.55,1.38),(x,.1,1.55),(x*1.02,-.45,1.55 if kind!='topete' else 1.74),(x*1.04,-.74,1.32),(x*1.03,-.75,fr+.05*(i%2))],[.24,.26,.27,.24])
        n=10
        for i in range(n):
            a=R(-28+236*i/(n-1)); ze={'curto':.72,'longo':-.25,'franja':.42,'topete':.80,'coque':.75}[kind]+.06*(i%2); x,y=math.cos(a),math.sin(a); T(20+i,[(x*.45,y*.45,1.5),(x*.76,y*.75,1.32),(x*.84,y*.82,(1.2+ze)/2),(x*.82,y*.82,ze)],[.3,.40,.40,.28])
        if kind=='coque': ball(c.name+'_bun',.36,.36,.34,mat('bun_'+tex,{'hair_blond':'d9a548'}.get(tex,'3a2418'),.5),nk,(0,.25,1.78),n=16,k=8)
    return f
def make_dec(face=None):
    c=Char('dec','ededee','0e0e10',torso=mat('dec_torso','fff',.62,tex='dec_torso.png',spec=.3),jacket=mat('dec_jacket','fff',.68,tex='dec_jacket.png',spec=.3),pants=mat('dec_jeans','fff',.8,tex='dec_jeans.png',spec=.25),shoe='f6f6f4',sole='dedfde',face=face,hair=hair_bacon); sword(c); return c
def tshirt_mat(name,base,draw):
    return mat(name,base,.75)
def make_ami(face=None):
    h=mat('ami_hood','f2b21c',.75); c=Char('ami','c98552',h,torso=mat('ami_front','fff',.75,tex='ami_front.png'),jacket=h,pants=mat('ami_jeans','fff',.8,tex='jeans_blue.png'),shoe='d8342b',sole='f4f4f0',face=face,longsleeve=True,hair=hair_cap())
    # capuz nas costas
    ball('ami_hoodb',.62,.34,.34,h,c.j['ut'],(0,.50,1.30),n=16,k=8); return c
def make_prof(face=None):
    h=mat('prof_coat','2e2b33',.6); c=Char('prof','dcb79d',h,torso=mat('prof_front','fff',.6,tex='prof_front.png'),jacket=h,pants=mat('prof_pants','fff',.75,tex='pants_prof.png'),shoe='1b1512',sole='0d0a09',face=face,longsleeve=True,hair=hair_prof,scale=1.13); return c
AL=[('e8c09a','curto','hair_brown','c0392b'),('8d5a3a','longo','hair_black','2f7fd0'),('f2d0b0','coque','hair_blond','2fa866'),('c98d62','franja','hair_red','8e4fd0'),('f5dcc4','topete','hair_red','e07a22'),('6d432b','curto','hair_black','19a08c'),('f0c8a4','longo','hair_blond','d84f8c'),('b87a4e','topete','hair_brown','3a56c8')]
def make_al(i,face=None):
    sk,k,t,sh=AL[i%8]; m=mat('al_'+sh,sh,.75); return Char(f'al{i}',sk,m,torso=mat(f'al_front{i%8}','fff',.75,tex=f'al_front{i%8}.png'),jacket=m,pants=mat('al_pants'+str(i%2),'fff',.8,tex='pants_st.png' if i%2 else 'jeans_blue.png'),shoe=['f0f0ee','333640','d9b13a','b03030'][i%4],face=face or TEX+f'al{i%8}_n.png',hair=hair_style(k,t),scale=.94+.02*(i%4),lite=True)
def cam():
    d=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',d); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera=o; return o
def aim(c,loc,tgt,lens=35,roll=0,f=None,focus=None):
    loc=Vector(loc); d=Vector(tgt)-loc; q=d.to_track_quat('-Z','Y'); c.location=loc; c.rotation_mode='QUATERNION'; c.rotation_quaternion=q@Euler((0,0,R(roll))).to_quaternion(); c.data.lens=lens; c.data.sensor_fit='VERTICAL'; c.data.sensor_height=36
    if f: c.data.dof.use_dof=True; c.data.dof.aperture_fstop=f; c.data.dof.focus_distance=(Vector(focus)-loc).length if focus is not None else d.length
    else: c.data.dof.use_dof=False
def area(name,loc,tgt,size,en,col='ffffff',sy=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=en; l.color=lin(col); l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def point(name,loc,en,col='ffffff',r=.3):
    l=bpy.data.lights.new(name,'POINT'); l.energy=en; l.color=lin(col); l.shadow_soft_size=r; o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=loc; return o
def spot(name,loc,tgt,en,col='ffffff',ang=50,blend=.5,r=.3):
    l=bpy.data.lights.new(name,'SPOT'); l.energy=en; l.color=lin(col); l.spot_size=R(ang); l.spot_blend=blend; l.shadow_soft_size=r; o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def sun(rot,en,col='ffffff',ang=2):
    l=bpy.data.lights.new('sun','SUN'); l.energy=en; l.color=lin(col); l.angle=R(ang); o=bpy.data.objects.new('sun',l); bpy.context.scene.collection.objects.link(o); o.rotation_euler=[R(a) for a in rot]; return o
def world(col,st=1.0,top=None):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; b=nt.nodes['Background']; b.inputs[0].default_value=(*lin(col),1); b.inputs[1].default_value=st
    if top:
        tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); rp=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs['Z'],rp.inputs[0]); rp.color_ramp.elements[0].color=(*lin(col),1); rp.color_ramp.elements[0].position=0; rp.color_ramp.elements[1].color=(*lin(top),1); rp.color_ramp.elements[1].position=.6; nt.links.new(rp.outputs[0],b.inputs[0])
    return b
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); _m.clear()
def setup(w=720,h=1280,spp=10,exposure=0,look='AgX - Medium High Contrast'):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=4
    c.caustics_reflective=False; c.caustics_refractive=False; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_quality='BALANCED'; c.denoising_prefilter='FAST'; c.sample_clamp_indirect=4; c.seed=7; c.blur_glossy=1; c.use_light_tree=True
    s.render.use_persistent_data=True; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100; s.view_settings.view_transform='AgX'; s.view_settings.exposure=exposure
    try: s.view_settings.look=look
    except Exception as e: print('look',e)
    s.render.image_settings.file_format='PNG'; s.render.image_settings.compression=30; s.render.threads_mode='AUTO'; return s
