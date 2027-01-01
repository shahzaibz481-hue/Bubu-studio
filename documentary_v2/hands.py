"""Hands that reach real things: arms, legs and fingers solved for a target, then blended between key poses."""
import numpy as np, math
from documentary_v2 import actors as A
def least_squares(f,x,max_nfev=60):
    lam=1e-2; r=f(x); c=r@r
    for _ in range(max_nfev):
        J=np.stack([(f(x+np.eye(len(x))[i]*1e-4)-r)/1e-4 for i in range(len(x))],1); ok=False
        for _ in range(6):
            d=np.linalg.solve(J.T@J+lam*np.eye(len(x))*.05,-J.T@r); r2=f(x+d)
            if r2@r2<c: ok=True; break
            lam*=5
        if not ok or c-r2@r2<1e-9: break
        x=x+d; r=r2; c=r@r; lam*=.4
    return type('S',(),{'x':x})
def quat(axis,deg): a=np.asarray(axis,float); a=a/np.linalg.norm(a); h=math.radians(deg)/2; return np.array([math.cos(h),*(math.sin(h)*a)])
def rotvec(v): n=np.linalg.norm(v); return np.array([1.,0,0,0]) if n<1e-9 else np.array([math.cos(n/2),*(math.sin(n/2)*np.asarray(v)/n)])
def slerp(a,b,k):
    d=(a*b).sum(-1,keepdims=True); b=np.where(d<0,-b,b); d=np.clip(abs(d),0,1); th=np.arccos(d); s=np.sin(th); w=s>1e-5; x=np.where(w,np.sin((1-k)*th)/np.where(w,s,1),1-k)*a+np.where(w,np.sin(k*th)/np.where(w,s,1),k)*b; return x/np.linalg.norm(x,axis=-1,keepdims=True)
class Rig:
    def __init__(s,body): s.b=body; s.m=body.moves; s.at=s.m.at; s.J=body.joints; s.base=s.m.poses['standing01'].astype('f8').copy()
    def fk(s,q,upto=None):
        L=A.matrices(q); n=len(q); R=np.zeros((n,3,3)); P=np.zeros((n,3)); J=s.J
        for i,u in enumerate(s.m.parent):
            if u<0: R[i],P[i]=L[i],J[i]
            else: R[i]=R[u]@L[i]; P[i]=P[u]+R[u]@(J[i]-J[u])
        return R,P
    def turn(s,q,**t):
        for n,a in t.items(): i=s.at[n.replace('_','.').replace('~','-')]; q[i]=A.times(A.euler(*a),q[i])
        return q
    def chain(s,q,end):
        i=s.at[end]; c=[]
        while i>=0: c.append(i); i=s.m.parent[i]
        return c[::-1]
    def solve(s,q,side,limb,target,hint,fingers=None,palm=None,rest=None):
        """limb 'arm' or 'leg'. target/hint in the body's own space; fingers, palm: directions for the hand."""
        up,low,end=(f'upperarm01.{side}',f'lowerarm01.{side}',f'wrist.{side}') if limb=='arm' else (f'upperleg01.{side}',f'lowerleg01.{side}',f'foot.{side}'); iu,il,ie=s.at[up],s.at[low],s.at[end]; q0=q.copy(); C=s.chain(q,end); J=s.J; par=s.m.parent
        fd=pn=None
        if limb=='arm':
            fd=J[s.at[f'finger3-1.{side}']]-J[ie]; ac=J[s.at[f'finger2-1.{side}']]-J[s.at[f'finger5-1.{side}']]; fd/=np.linalg.norm(fd); pn=np.cross(fd,ac); pn/=np.linalg.norm(pn); pn*=-1 if pn[2]>0 else 1
        sel=None if fingers is None else (np.asarray(fingers,float)/np.linalg.norm(fingers),np.asarray(palm,float)/np.linalg.norm(palm))
        def put(v):
            z=q0.copy(); z[iu]=A.times(rotvec(v[:3]),q0[iu]); z[il]=A.times(rotvec(v[3:6]),q0[il])
            if limb=='arm': z[ie]=A.times(rotvec(v[6:9]),q0[ie])
            return z
        def cost(v):
            z=put(v); R=np.eye(3); P=J[C[0]].copy(); L=A.matrices(z[C]); pos={}; prev=C[0]
            for k,i in enumerate(C):
                if k: P=P+R@(J[i]-J[prev])
                R=R@L[k]; pos[i]=P; prev=i
            e=[*(8*(pos[ie]-target)),*(.5*(pos[il]-hint)),*(.02*v)]
            if sel: e+=[*(.7*(R@fd-sel[0])),*(.7*(R@pn-sel[1]))]
            return np.array(e)
        v=least_squares(cost,np.zeros(9 if limb=='arm' else 6)+.01,max_nfev=60).x; z=put(v); q[:]=z; R,P=s.fk(q); return float(np.linalg.norm(P[ie]-target))
    def curl(s,q,side,bend,thumb=(0,0),spread=0):
        """bend: degrees for the three joints of the four fingers (or a dict per finger)."""
        J=s.J
        ac=J[s.at[f'finger2-1.{side}']]-J[s.at[f'finger5-1.{side}']]; ac/=np.linalg.norm(ac)
        for f in (2,3,4,5):
            b=bend.get(f,bend[0]) if isinstance(bend,dict) else bend
            fd=J[s.at[f'finger{f}-2.{side}']]-J[s.at[f'finger{f}-1.{side}']]; fd/=np.linalg.norm(fd); pn=np.cross(fd,ac); pn*=-1 if pn[2]>0 else 1; ax=np.cross(fd,pn)
            for k,d in enumerate(b,1): i=s.at[f'finger{f}-{k}.{side}']; q[i]=quat(ax,d)
        for k,d in enumerate(thumb,2): 
            fd=J[s.at[f'finger1-3.{side}']]-J[s.at[f'finger1-2.{side}']]; fd/=np.linalg.norm(fd); i=s.at[f'finger1-{k}.{side}']; w=np.cross(fd,-ac); q[i]=quat(w,d)

    def tip(s,q,side,point,fingers,palm,elbow,curl,thumb,finger=2):
        """Put a fingertip on a point."""
        d=np.asarray(fingers,float); d/=np.linalg.norm(d); w=np.asarray(point,float)-d*.17; q0=q.copy()
        for _ in range(3):
            q[:]=q0; s.solve(q,side,'arm',w,np.asarray(elbow,float),fingers,palm); s.curl(q,side,curl,thumb); R,P=s.fk(q); a,b=P[s.at[f'finger{finger}-2.{side}']],P[s.at[f'finger{finger}-3.{side}']]; end=b+(b-a)/np.linalg.norm(b-a)*.024; w=w+np.asarray(point,float)-end
        return float(np.linalg.norm(end-point))
