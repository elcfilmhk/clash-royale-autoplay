import math
def lchoose(n,k): return math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)
def logpmf(k,a,b,n): return lchoose(a,k)+lchoose(b,n-k)-lchoose(a+b,n)
def fisher(a,b,c,d):
    n=a+b+c+d; r1=a+b; obs=logpmf(a,a+c,b+d,r1); lo=max(0,r1-(b+d)); hi=min(a+c,r1); tot=0.0
    for k in range(lo,hi+1):
        lp=logpmf(k,a+c,b+d,r1)
        if lp<=obs+1e-9: tot+=math.exp(lp)
    return min(1.0,tot)
print('today 23/49 vs yest all 123/205 p=', round(fisher(23,26,123,82),3))
print('today 25/53 vs yest all p=', round(fisher(25,28,123,82),3))
z=(23/49-0.45)/math.sqrt(0.45*0.55/49); print('vs45 z=',round(z,2),'p=',round(2*(1-0.5*(1+math.erf(abs(z)/math.sqrt(2)))),3))
