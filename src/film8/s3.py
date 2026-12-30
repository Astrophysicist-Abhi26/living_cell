# s3.py — small reader for the open Janelia bucket: list, attributes, sizes, N5 blocks
import urllib.request as U, urllib.parse as P, re, json, concurrent.futures as F
B='https://janelia-cosem-datasets.s3.amazonaws.com/'
def get(k,t=60,n=4):
    for i in range(n):
        try: return U.urlopen(B+P.quote(k),timeout=t).read()
        except Exception as e:
            if '404' in str(e) or '403' in str(e): return None
    raise RuntimeError(k)
def ls(p,delim='/',cap=10**9):
    out=[];tok=''
    while True:
        x=U.urlopen(B+'?list-type=2&max-keys=1000&prefix='+P.quote(p)+('&delimiter='+delim if delim else '')+('&continuation-token='+P.quote(tok) if tok else ''),timeout=60).read().decode()
        out+=[(q,-1) for q in re.findall(r'<CommonPrefixes><Prefix>([^<]+)</Prefix>',x)]+[(k,int(s)) for k,s in re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>',x,re.S)]
        m=re.search(r'<NextContinuationToken>([^<]+)<',x)
        if not m or len(out)>cap: return out
        tok=m[1]
