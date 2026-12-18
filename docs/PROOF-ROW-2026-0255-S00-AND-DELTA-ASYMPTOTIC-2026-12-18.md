# Explicit \( S_{00}^{(n)} \) and asymptotics of \( \Delta^*(n,\varepsilon) \) for the SU(2)\( _k \) family

**Row:** `ROW-2026-0255` — *NP3-07: H2 Appendix E, open problem 4*  
**Source:** `NP-Complexity-Reduction-corpus/attachments/text/ATT-H2.md@2ef35540af608293420a36a9fbad09d1de8bc090`  
**Result:** with \(n=k+2\ge3\) and \(N=n-1=k+1\):
\[
S_{00}^{(n)}=\sqrt{\frac{2}{n}}\sin\frac{\pi}{n},
\qquad
\kappa_n=\frac{4\ln(n/2)}{n}\,(1+o(1)),
\]
\[
\Delta^*(n,\varepsilon)=\frac{n}{4\ln(n/2)}\ln\frac{n-1}{\varepsilon}\,(1+o(1))
\;\sim\;\begin{cases}\dfrac n4,&\varepsilon>0\ \text{fixed},\\[2mm]
\dfrac{1+a}{4}\,n,&\varepsilon=n^{-a}\ (a\ge0\ \text{fixed}).\end{cases}
\]

## 1. Explicit vacuum entry and D2

For \(SU(2)_k\) the primaries are \(a=0,\dots,k=n-2\), with (ATT-H2 §6.5)
\[
|S_{0a}|^2=\frac{2}{n}\sin^2\frac{\pi(a+1)}{n},\qquad
h_a=\frac{a(a+2)}{4n}.
\]
At \(a=0\),
\[
|S_{00}^{(n)}|^2=\frac{2}{n}\sin^2\frac{\pi}{n},\qquad
S_{00}^{(n)}=\sqrt{\frac{2}{n}}\sin\frac{\pi}{n},
\]
and by Theorem 2.1
\[
D_{2,n}=\frac{1}{|S_{00}^{(n)}|^2}=\frac{n}{2\sin^2(\pi/n)}
\;\sim\;\frac{n^3}{2\pi^2}.
\]
The formula reproduces Table 6.2 exactly:
\(D_{2,n}=2,4,7.23607,12,18.5918\) for \(k=1,\dots,5\) (\(n=3,\dots,7\)).
Note: the explicit formula gives \(S_{00}^{(n)}=\Theta(n^{-3/2})\) and \(D_{2,n}=\Theta(n^3)\) (cubic), whereas the prose under Table 6.2 says \(S_{00}=\Theta(k^{-1/2})\) and “grows quadratically”; the table numbers themselves match the cubic formula above.

## 2. Exact \( \kappa_n \) and its asymptotic rate

At \(C=1\), A1 holds with the optimal constant (ROW-2026-0254)
\[
\kappa_n=\min_{1\le a\le n-2}
\frac{-\ln|S_{0a}|^2}{h_a}
=\min_{1\le a\le n-2}
\frac{-\ln\!\bigl(\frac2n\sin^2\frac{\pi(a+1)}{n}\bigr)}
{\frac{a(a+2)}{4n}}.
\]
Put \(L=\ln(n/2)\) and \(x=(a+1)/n\in(0,1)\), so \(a(a+2)=n^2x^2-1\) and
\[
R_n(x):=\frac{-\ln|S_{0a}|^2}{h_a}
=\frac{4n\bigl(L-2\ln\sin(\pi x)\bigr)}{n^2x^2-1}.
\]
Since \(\sin(\pi x)\le1\), we have \(L-2\ln\sin(\pi x)\ge L\), hence for every admissible \(a\)
\[
R_n(x)\ge \frac{4nL}{n^2x^2}\ge\frac{4L}{n},
\qquad\text{so}\qquad
\kappa_n\ge \frac{4\ln(n/2)}{n}.
\tag{1}
\]

For the matching upper bound, for \(n\ge20\) set \(L=\ln(n/2)\) and
\[
c_n=\lceil n/L\rceil,\qquad a_n=n-c_n-1,\qquad y_n=c_n/n\in[1/L,\,1/L+1/n].
\]
Then \(1\le a_n\le n-2\), \(x_n=(a_n+1)/n=1-y_n\), \(y_n\le1/2\), and \(\sin(\pi y_n)\ge 2y_n\) (concavity of \(\sin\) on \([0,\pi/2]\)). Therefore
\[
-\ln|S_{0,a_n}|^2
=L-2\ln\sin(\pi y_n)
\le L-2\ln(2y_n)
\le L+2\ln(L/2),
\]
and
\[
\kappa_n\le R_n(x_n)
\le \frac{4n\,[L+2\ln(L/2)]}{n^2(1-y_n)^2-1}
=\frac{4(L+2\ln(L/2))}{n(1-y_n)^2}\,
\frac{1}{1-\frac{1}{n^2(1-y_n)^2}}.
\tag{2}
\]
As \(n\to\infty\): \(y_n\to0\), \(2\ln(L/2)/L\to0\), and the last factor tends to 1. Combining (1) and (2),
\[
\boxed{\;\kappa_n=\frac{4\ln(n/2)}{n}\,(1+o(1)).\;}
\tag{3}
\]

## 3. Asymptotics of the A1 threshold \( \Delta^*(n,\varepsilon) \)

Corollary 4.2 with \(C=1\), \(N=n-1\) gives
\[
\Delta^*(n,\varepsilon)=\frac{1}{\kappa_n}\ln\frac{N}{\varepsilon}
=\frac{1}{\kappa_n}\ln\frac{n-1}{\varepsilon}.
\]
Using (3),
\[
\Delta^*(n,\varepsilon)
=\frac{n}{4\ln(n/2)}\ln\frac{n-1}{\varepsilon}\,(1+o(1)).
\tag{4}
\]
For fixed \(\varepsilon>0\),
\[
\frac{\ln((n-1)/\varepsilon)}{\ln(n/2)}\longrightarrow1,
\qquad\text{hence}\qquad
\boxed{\;\Delta^*(n,\varepsilon)=\frac n4(1+o(1)).\;}
\tag{5}
\]
More generally, if \(\varepsilon_n=n^{-a}\) with \(a\ge0\) fixed, then
\(\Delta^*(n,\varepsilon_n)=\frac{1+a}{4}n(1+o(1))\).
Thus in this WZW family the A1 threshold grows **linearly** in \(n=k+2\) (not logarithmically in \(N\)); the small-\(k\) range \(k\le5\) in Table 6.2 still has logarithmic-looking growth, but the asymptotic rate \(\kappa_n\to0\) makes \(\Delta^*\) linear. This is consistent with ATT-H2 Corollary 4.2 (the threshold is \(\kappa^{-1}\log(CN/\varepsilon)\)) and with the unitarity identity \(D_{2,n}=1/|S_{00}|^2\).

## 4. Reproducible check

Checker `checker/s00_asymptotic_0255.py`:
- verifies row normalization \(\sum_{a=0}^{n-2}|S_{0a}|^2=1\) for \(n=3,\dots,52\);
- verifies \(D_{2,n}=n/(2\sin^2(\pi/n))\) against Table 6.2 values for \(k=1,\dots,5\);
- verifies (1) and (2) numerically for \(n\in\{20,50,100,200,500,1000,2000,5000,10000,20000\}\), with exact enumeration over all \(a\) for \(\kappa_n\);
- prints the ratio \(\kappa_n/(4L/n)\) decreasing toward 1 and \(\Delta^*(n,10^{-3})/(n/4)\) decreasing toward 1.

Output (two runs identical):

```
TABLE k=1 n=3 |S00|^2=0.50000000 D2=2.0000
TABLE k=2 n=4 |S00|^2=0.25000000 D2=4.0000
TABLE k=3 n=5 |S00|^2=0.13819660 D2=7.2361
TABLE k=4 n=6 |S00|^2=0.08333333 D2=12.0000
TABLE k=5 n=7 |S00|^2=0.05378717 D2=18.5918
S00_FORMULA=sqrt(2/n)*sin(pi/n) ASYMPTOTIC=sqrt(2)*pi*n^(-3/2)
n=20 kappa=1.05580308 lb=0.46051702 ratio=2.2926 Delta*=9.33 Delta*/(n/4)=1.8663
n=100 kappa=0.30397249 lb=0.15648092 ratio=1.9426 Delta*=37.84 Delta*/(n/4)=1.5137
n=1000 kappa=0.04228684 lb=0.02485843 ratio=1.7011 Delta*=326.69 Delta*/(n/4)=1.3067
n=20000 kappa=0.00283301 lb=0.00184207 ratio=1.5379 Delta*=5934.05 Delta*/(n/4)=1.1868
KAPPA_LOWER_BOUND=4*log(n/2)/n HOLDS_ALL
KAPPA_EXPLICIT_UPPER_BOUND=HOLDS_ALL
KAPPA_ASYMPTOTIC=4*log(n/2)/n*(1+o(1))
DELTA_ASYMPTOTIC=n/(4*log(n/2))*log((n-1)/eps)*(1+o(1)); fixed eps>0 => Delta*~n/4
N_SCANS=10 EPS=1e-03
RESULT: SU2_FAMILY_S00_AND_DELTA_ASYMPTOTIC
```

Checker SHA-256: `65de77c99956c8d1f6c98c213888173bfea1c4941e9163dbde602c01f50ce1e5`  
Stdout SHA-256 (LF-normalized): `1df52d977bfc1a2f62f2c536456ac05d337a73b5d2a2fa8d77a6e0b24cd73857`  
Verdict line: `RESULT: SU2_FAMILY_S00_AND_DELTA_ASYMPTOTIC`.

## 5. What this settles

- `ROW-2026-0255/A1-artifact`: explicit formula \(S_{00}^{(n)}=\sqrt{2/n}\sin(\pi/n)\) for \(n=k+2\), exact \(D_{2,n}\), matching two-sided rate bound \(4\ln(n/2)/n\le\kappa_n\le(4\ln(n/2)/n)(1+o(1))\), and asymptotics of \(\Delta^*(n,\varepsilon)\).
- State transition `SUSPENDED → VERIFIED` with Pi certificate (`auto_verifiable_tier: 0`).