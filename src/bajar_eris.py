import urllib.request, os, sys, bz2, calendar
from concurrent.futures import ThreadPoolExecutor
F="20200630 20200731 20200831 20200930 20201030 20201130 20201231 20210129 20210226 20210331 20210430 20210528 20210630 20210730 20210831 20210930 20211029 20211130 20211231 20220131 20220228 20220331 20220429 20220531 20220630 20220729 20220831 20220930 20221031 20221130 20221230 20230131 20230228 20230331 20230428 20230531 20230630 20230731 20230831 20230929 20231031 20231130 20231229 20240131 20240229 20240328 20240430 20240531 20240628 20240731 20240830 20240930 20241031 20241129 20241231 20250131 20250228 20250331 20250430 20250530 20250630 20250731 20250829 20250930 20251031 20251128 20251231 20260130 20260227 20260331 20260430 20260529 20260630 20260731 20260831 20260930 20261030 20261130".split()
B="https://files.erisfutures.com/ftp/"
def bajar(f):
    out=f"sofr_{f}.csv"
    if os.path.exists(out): return f,"ya"
    y,m=f[:4],int(f[4:6])
    nombre=f"Eris_{f}_EOD_ParCouponCurve_SOFR.csv"
    carpeta=f"archives/{y}/{m:02d}-{calendar.month_name[m]}/"
    for u in [B+carpeta+nombre, B+carpeta+nombre+".bz2", B+nombre]:
        try:
            d=urllib.request.urlopen(u,timeout=30).read()
            if u.endswith(".bz2"): d=bz2.decompress(d)
            open(out,"wb").write(d); return f,"ok"
        except Exception as e: pass
    return f,"FALTA"
with ThreadPoolExecutor(8) as ex:
    for f,s in ex.map(bajar,F):
        if s!="ok": print(f,s)
print(len([x for x in os.listdir('.') if x.startswith('sofr_')]))
