import math

def wilson(w,n,z=1.96):
    if n==0: return (0,0)
    p=w/n; d=1+z*z/n; c=p+z*z/(2*n); m=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return (max(0,(c-m)/d), min(1,(c+m)/d))

def fisher(a,b,c,d):
    # two-sided Fisher exact for [[a,b],[c,d]]
    from math import comb
    n=a+b+c+d; r1=a+b; c1=a+c
    def p(x):
        return comb(r1,x)*comb(n-r1,c1-x)/comb(n,c1)
    lo=max(0,c1-(n-r1)); hi=min(r1,c1)
    obs=p(a)
    return min(1.0,sum(p(x) for x in range(lo,hi+1) if p(x)<=obs+1e-12))

for label,w,n in [('run3 (report block)',9,30),("yday json block (run6)",14,30),
                  ('today pool 3 runs',31,90),('yday pool 15 runs',178,445),
                  ('yday run1-6 (same time last day)',14+9+11+13+11+14,30+30+30+30+30+30)]:
    lo,hi=wilson(w,n)
    print(f"{label}: {w}/{n} = {100*w/n:.1f}%  Wilson 95% [{100*lo:.1f}, {100*hi:.1f}]")

print('Fisher run3 vs yday run6 p =', round(fisher(9,21,14,16),3))
print('Fisher today pool vs yday pool p =', round(fisher(31,59,178,267),4))
print('Fisher today pool vs 45% baseline p =', round(fisher(31,59,45,55),4))
print('run3 vs 45% p =', round(fisher(9,21,45,55),4))
