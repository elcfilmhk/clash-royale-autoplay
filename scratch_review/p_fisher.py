import math
def fisher(a,b,c,d):
    n1, n2 = a+b, c+d
    k, n = a+c, n1+n2
    p=lambda x: math.comb(n1,x)*math.comb(n2,k-x)/math.comb(n,k)
    lo,hi,p0=max(0,k-n2),min(k,n1),p(a)
    return sum(p(x) for x in range(lo,hi+1) if p(x)<=p0+1e-12)
print("today 41/96 vs yest 149/304:", round(fisher(41,55,149,155),3))
print("today 41/96 vs yest reported block 17/13:", round(fisher(41,55,17,13),3))
print("block13 16/29 vs block11 9/29:", round(fisher(16,13,9,20),3))
print("defends 4.4 vs 10.4: n today 96 n yest 304")
