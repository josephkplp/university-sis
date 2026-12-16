"""Measure response times of the local API: median and 95th percentile per endpoint.

Run against a local development server (Django runserver, PostgreSQL, same machine).
Login is measured with a handful of repeats only, because of the 10 per minute throttle.
"""
import json, statistics, time, urllib.request
BASE="http://localhost:8000/api"; H={"X-University":"demo","Content-Type":"application/json"}
def call(method, path, body=None, token=None):
    h=dict(H); 
    if token: h["Authorization"]="Bearer "+token
    req=urllib.request.Request(BASE+path, data=json.dumps(body).encode() if body else None, headers=h, method=method)
    t=time.perf_counter()
    with urllib.request.urlopen(req) as r: data=r.read()
    return (time.perf_counter()-t)*1000, json.loads(data)
def pct(v,p): v=sorted(v); return v[min(len(v)-1,int(round(p/100*(len(v)-1))))]
out={}
login=[]
for i in range(5):
    ms,d=call("POST","/auth/login/",{"email":"admin@demo.edu","password":"Demo@12345"}); login.append(ms)
tok=d["access"]; out["Sign-in (5 runs)"]=login
for name,path in [("Profile","/me/"),("Course offerings","/offerings/"),("Student list","/students/"),("Org tree","/org-units/tree/"),("Settings","/settings/"),("Roles","/roles/")]:
    call("GET",path,token=tok)  # warm-up
    out[name+" (100 runs)"]=[call("GET",path,token=tok)[0] for _ in range(100)]
print("| Request | Median (ms) | 95th percentile (ms) | Runs |\n| --- | --- | --- | --- |")
for k,v in out.items(): print(f"| {k.split(' (')[0]} | {statistics.median(v):.0f} | {pct(v,95):.0f} | {len(v)} |")
