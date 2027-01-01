from math import comb
def fisher(a,b,c,d):
    n=a+b+c+d
    def p(a,b,c,d): return comb(a+b,a)*comb(c+d,c)/comb(n,a+c)
    obs=p(a,b,c,d); lo=max(0,a+c-(c+d)); hi=min(a+c,a+b); s=0
    for x in range(lo,hi+1):
        y=a+b-x; z=a+c-x; w=c+d-z
        if y<0 or z<0 or w<0: continue
        pr=p(x,y,z,w)
        if pr<=obs+1e-12: s+=pr
    return s
print('fisher 9/20 vs 55/135:', round(fisher(9,11,55,80),3))
print('fisher 9/20 vs 5/10+4/10 arms: 5/10 vs 4/10:', round(fisher(5,5,4,6),3))

# Mann-Whitney U normal approx for first-lost today vs yesterday
import statistics, math
today=[17.8,35.1,45.5,10.4,14.7,36.8,23.6,20.6,65.7,40.4,47.4,15.6,14.5,13.4,36.3,83.0,12.8,20.5,59.2,19.3]
# reconstruct yesterday values from logs
import re, glob, os
y=[]
for f in sorted(glob.glob(os.path.expanduser('~/.hermes/cra/daily/2026-12-18-ladder-run*.out'))):
    t=open(f,errors='replace').read()
    for body in re.split(r'(?m)^=== match (\d+) ', t)[2::2]:
        if not re.search(r'RESULT:', body): continue
        ev=[float(x) for x in re.findall(r'\[towers\] LOST a tower at t=\s*([\d.]+)s', body)]
        out=[]
        for x in sorted(ev):
            if not out or x-out[-1]>=2: out.append(x)
        if out: y.append(min(out))
def mwu(x,y):
    n1,n2=len(x),len(y)
    u=0.0
    for a in x:
        for b in y:
            u += 1 if a>b else (0.5 if a==b else 0)
    mu=n1*n2/2; sd=math.sqrt(n1*n2*(n1+n2+1)/12)
    z=(u-mu)/sd
    from math import erfc
    p=erfc(abs(z)/math.sqrt(2))
    return u,z,p
print('yday n', len(y), 'median', statistics.median(y))
u,z,p=mwu(today,y); print('MWU today vs yday: U=%.1f z=%.2f p=%.3f'%(u,z,p))
