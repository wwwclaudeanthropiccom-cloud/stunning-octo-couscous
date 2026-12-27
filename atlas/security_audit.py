"""Authorization-gated, low-impact HTTP/TCP security posture checks."""
from __future__ import annotations
import argparse, concurrent.futures, ipaddress, json, socket, ssl, sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

VERSION = "2.0.0"
MAX_PORTS, MAX_WORKERS, MAX_BODY, MAX_REDIRECTS = 128, 16, 8192, 5
PORTS = {21:"FTP",22:"SSH",23:"Telnet",25:"SMTP",53:"DNS",80:"HTTP",110:"POP3",143:"IMAP",443:"HTTPS",445:"SMB",587:"SMTP submission",993:"IMAPS",995:"POP3S",1433:"MSSQL",1521:"Oracle",3306:"MySQL",3389:"RDP",5432:"PostgreSQL",5900:"VNC",6379:"Redis",8080:"HTTP alternate",8443:"HTTPS alternate"}

@dataclass(frozen=True)
class Finding:
    finding_id: str
    target: str
    title: str
    severity: str
    description: str
    recommendation: str
    evidence: dict[str, Any] = field(default_factory=dict)
    category: str = "configuration"
    def __post_init__(self):
        if self.severity not in {"HIGH","MEDIUM","LOW","INFO"}: raise ValueError("invalid severity")

@dataclass
class ScanResult:
    schema_version: str
    scanner_version: str
    target: str
    started_at: str
    finished_at: str
    authorization_scope: str
    http: dict[str, Any] | None = None
    open_ports: list[dict[str, Any]] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    def to_dict(self):
        d = asdict(self)
        d["summary"] = {"finding_count":len(self.findings),"open_port_count":len(self.open_ports),
            "error_count":len(self.errors),"by_severity":{s:sum(f.severity==s for f in self.findings) for s in ("HIGH","MEDIUM","LOW","INFO")}}
        return d

def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def normalize_url(value):
    value=value.strip(); value=value if "://" in value else "https://"+value; p=urlsplit(value)
    if p.scheme.lower() not in {"http","https"} or not p.hostname: raise ValueError("only valid HTTP(S) URLs are supported")
    if p.username is not None or p.password is not None: raise ValueError("embedded URL credentials are prohibited")
    try: port=p.port
    except ValueError as exc: raise ValueError("invalid URL port") from exc
    if port is not None and not 1<=port<=65535: raise ValueError("URL port out of range")
    return urlunsplit((p.scheme.lower(),p.netloc,p.path or "/",p.query,""))
def safe_url(value):
    p=urlsplit(value); return f"{p.scheme}://{p.netloc}/" if p.scheme and p.netloc else "[URL omitted]"
def resolve(host):
    try: return sorted({x[4][0] for x in socket.getaddrinfo(host,0,type=socket.SOCK_STREAM)})
    except socket.gaierror as exc: raise ValueError(f"cannot resolve host {host!r}: {exc}") from exc
def is_loopback_target(host):
    addresses=resolve(host)
    return bool(addresses) and all(ipaddress.ip_address(x.split("%",1)[0]).is_loopback for x in addresses)
def require_authorization(host, authorized=False):
    if is_loopback_target(host): return "loopback-only"
    if not authorized: raise PermissionError("remote target blocked; assess only systems you own or have explicit permission to assess")
    return "user-asserted-authorized-remote"
def make_finding(target, fid, title, severity, desc, fix, evidence=None, category="configuration"):
    return Finding(fid,target,title,severity,desc,fix,evidence or {},category)

class SameOriginRedirects(HTTPRedirectHandler):
    def __init__(self): super().__init__(); self.history=[]
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if len(self.history)>=MAX_REDIRECTS or urlsplit(req.full_url).netloc.lower()!=urlsplit(newurl).netloc.lower():
            raise HTTPError(req.full_url,code,"redirect limit or cross-origin redirect blocked",headers,fp)
        self.history.append(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def audit_http(value, timeout=5.0, authorized_remote=False):
    if not 0.1<=timeout<=15: raise ValueError("HTTP timeout must be 0.1-15 seconds")
    url=normalize_url(value); parsed=urlsplit(url); require_authorization(parsed.hostname or "",authorized_remote)
    origin=f"{parsed.scheme}://{parsed.netloc}"; redirects=SameOriginRedirects()
    opener=build_opener(redirects)
    req=Request(url,headers={"User-Agent":f"Atlas-Defensive-Audit/{VERSION}","Accept":"text/html,application/json;q=.9,*/*;q=.1","Range":f"bytes=0-{MAX_BODY-1}","Connection":"close"},method="GET")
    meta={"requested_url":safe_url(url),"method":"GET","redirects":[],"body_bytes_sampled":0,"set_cookie_count":0}; findings=[]
    try: response=opener.open(req,timeout=timeout)
    except HTTPError as exc: response=exc
    except (URLError,TimeoutError,OSError,ssl.SSLError) as exc:
        meta["error"]=type(exc).__name__
        findings.append(make_finding(origin,"HTTP-CONNECTION-FAILED","HTTP inspection failed","INFO",
            f"Connection or TLS validation failed ({type(exc).__name__}).","Check reachability and certificate validity; TLS validation is not bypassed.",{"error_type":type(exc).__name__},"availability"))
        return meta,findings
    try:
        h=response.headers
        allowed={"strict-transport-security","content-security-policy","x-frame-options","x-content-type-options","referrer-policy","permissions-policy","server","x-powered-by","x-aspnet-version"}
        headers={k.lower():v.strip() for k,v in h.items() if k.lower() in allowed}
        cookies=h.get_all("Set-Cookie",[]) if hasattr(h,"get_all") else []
        raw_final=response.geturl()
        meta.update(final_url=safe_url(raw_final),status=int(getattr(response,"status",getattr(response,"code",0))),headers=headers,
                    set_cookie_count=len(cookies),redirects=[safe_url(x) for x in redirects.history])
        meta["body_bytes_sampled"]=len(response.read(MAX_BODY))
    finally: response.close()
    final=urlsplit(raw_final); target=f"{final.scheme}://{final.netloc}"; h=meta["headers"]
    if parsed.scheme=="https" and final.scheme=="http":
        findings.append(make_finding(origin,"HTTPS-DOWNGRADE","HTTPS redirected to HTTP","HIGH",
            "Final destination used plaintext HTTP.","Keep the complete redirect chain on HTTPS.",{"redirects":meta["redirects"]},"transport"))
    if final.scheme=="https" and not h.get("strict-transport-security"):
        findings.append(make_finding(target,"HSTS-MISSING","HSTS missing","MEDIUM","HTTPS response omitted HSTS.","Stage HSTS after verifying subdomains support HTTPS.",{},"transport"))
    checks=[
      ("CSP-MISSING","Content-Security-Policy missing","MEDIUM","No enforcing CSP observed.","Test a restrictive CSP in report-only mode first.",not h.get("content-security-policy")),
      ("FRAME-GUARD-MISSING","Frame restriction missing","LOW","No X-Frame-Options or CSP frame-ancestors observed.","Set an explicit frame-ancestors policy.",not h.get("x-frame-options") and "frame-ancestors" not in h.get("content-security-policy","").lower()),
      ("NOSNIFF-MISSING","X-Content-Type-Options missing","LOW","nosniff not observed.","Set X-Content-Type-Options: nosniff.",h.get("x-content-type-options","").lower()!="nosniff"),
      ("REFERRER-POLICY-MISSING","Referrer-Policy missing","LOW","No explicit referrer policy observed.","Consider strict-origin-when-cross-origin.","referrer-policy" not in h),
      ("PERMISSIONS-POLICY-MISSING","Permissions-Policy missing","INFO","No Permissions-Policy observed.","Disable browser features not required.","permissions-policy" not in h)]
    for fid,title,sev,desc,fix,missing in checks:
        if missing: findings.append(make_finding(target,fid,title,sev,desc,fix,{},"browser-security"))
    observed=[]
    for raw in cookies:
        parts=[x.strip() for x in raw.split(";")]; name=parts[0].split("=",1)[0].strip()
        attrs={x.split("=",1)[0].lower() for x in parts[1:] if x}
        same=next((x.split("=",1)[1] for x in parts[1:] if x.lower().startswith("samesite=")),None)
        observed.append({"name":name,"secure":"secure" in attrs,"httponly":"httponly" in attrs,"samesite":same})
        if final.scheme=="https":
            for attr,sev in (("secure","MEDIUM"),("httponly","LOW"),("samesite","LOW")):
                if not (same if attr=="samesite" else attr in attrs):
                    findings.append(make_finding(target,f"COOKIE-{attr.upper()}-MISSING",f"Cookie missing {attr}",sev,
                        f"Cookie {name!r} lacks {attr}.",f"Set {attr} where compatible.",{"cookie_name":name},"session-security"))
    meta["cookies"]=observed
    for key in ("server","x-powered-by","x-aspnet-version"):
        if h.get(key): findings.append(make_finding(target,"BANNER-"+key.upper(),f"Technology banner disclosed: {key}","INFO",
            f"Response disclosed {key}.","Remove unnecessary technology banners.",{"header_name":key,"header_value":h[key]},"information-disclosure"))
    meta["findings_count"]=len(findings)
    return meta,findings

def parse_ports(value):
    if not value: return list(PORTS)
    out=set()
    for token in value.split(","):
        t=token.strip()
        if not t: continue
        if "-" in t:
            a,b=t.split("-",1)
            if not a.isdigit() or not b.isdigit(): raise ValueError("invalid port range")
            lo,hi=int(a),int(b)
            if lo<1 or hi>65535 or lo>hi or hi-lo+1>MAX_PORTS: raise ValueError("range invalid or exceeds 128-port cap")
            out.update(range(lo,hi+1))
        else:
            if not t.isdigit(): raise ValueError("invalid port")
            out.add(int(t))
        if len(out)>MAX_PORTS: raise ValueError("selection exceeds 128-port cap")
    if not out or min(out)<1 or max(out)>65535: raise ValueError("ports must be 1-65535")
    return sorted(out)

def scan_tcp_ports(host, ports=None, timeout=.5, workers=8, authorized_remote=False):
    require_authorization(host,authorized_remote); selected=set()
    for port in (ports if ports is not None else PORTS):
        if not isinstance(port,int) or isinstance(port,bool) or not 1<=port<=65535: raise ValueError("invalid TCP port")
        selected.add(port)
        if len(selected)>MAX_PORTS: raise ValueError("selection exceeds 128-port cap")
    if not selected or not .1<=timeout<=3 or not 1<=workers<=MAX_WORKERS: raise ValueError("invalid ports, timeout, or worker count")
    addr=resolve(host)[0]; family=socket.AF_INET6 if ":" in addr else socket.AF_INET
    def check(port):
        try:
            with socket.socket(family,socket.SOCK_STREAM) as sock:
                sock.settimeout(timeout); endpoint=(addr,port,0,0) if family==socket.AF_INET6 else (addr,port)
                if sock.connect_ex(endpoint)==0: return {"port":port,"protocol":"tcp","state":"open","service_hint":PORTS.get(port,"unknown")}
        except OSError: pass
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        rows=[x for x in pool.map(check,sorted(selected)) if x]
    return sorted(rows,key=lambda x:x["port"])

def render_markdown(report):
    lines=["# Atlas Defensive Security Posture Report","",f"Target: {safe_url(report.target)}",f"Started UTC: {report.started_at}",
      f"Finished UTC: {report.finished_at}",f"Authorization: {report.authorization_scope}","",
      "> Low-impact posture review only—not a penetration test or proof of exploitability.","",
      f"Findings: {len(report.findings)} | Open TCP ports: {len(report.open_ports)}","","## TCP ports","","| Port | Protocol | State | Service hint |","|---:|---|---|---|"]
    lines += [f"| {x['port']} | TCP | open | {x['service_hint']} |" for x in report.open_ports] or ["| — | — | none observed | — |"]
    lines += ["","## Findings",""]
    for f in report.findings: lines += [f"### [{f.severity}] {f.title}",f"ID: {f.finding_id}",f.description,f"Fix: {f.recommendation}",f"Evidence: {json.dumps(f.evidence,sort_keys=True)}",""]
    if not report.findings: lines.append("No posture findings generated.")
    lines += ["","## Limits","- Open ports show connectability, not vulnerabilities.","- Header checks do not establish policy quality or exploitability.",
      "- No authentication, crawling, fuzzing, exploitation, UDP scanning, or banner grabbing.","- Severity labels are triage guidance, not CVSS scores.",""]
    return "\n".join(lines)

def write_reports(report,directory):
    path=Path(directory).expanduser(); path.mkdir(parents=True,exist_ok=True)
    stem="atlas_security_audit_"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    jp=path/(stem+".json"); mp=path/(stem+".md")
    jp.write_text(json.dumps(report.to_dict(),indent=2,sort_keys=True)+"\n",encoding="utf-8")
    mp.write_text(render_markdown(report),encoding="utf-8")
    return jp,mp

def main(argv=None):
    parser=argparse.ArgumentParser(description="Low-impact security posture checks for authorized systems")
    parser.add_argument("--url",default="http://127.0.0.1:8000"); parser.add_argument("--ports")
    parser.add_argument("--no-ports",action="store_true"); parser.add_argument("--no-http",action="store_true")
    parser.add_argument("--timeout",type=float,default=.5); parser.add_argument("--http-timeout",type=float,default=5)
    parser.add_argument("--workers",type=int,default=8); parser.add_argument("--output-dir",default="./security-reports")
    parser.add_argument("--acknowledge-authorization",action="store_true"); parser.add_argument("--authorization-note",default="")
    args=parser.parse_args(argv)
    try:
        url=normalize_url(args.url); host=urlsplit(url).hostname or ""; remote=not is_loopback_target(host)
        if remote and not (args.acknowledge_authorization and args.authorization_note.strip()):
            raise PermissionError("remote target requires explicit authorization acknowledgement and note")
        scope=require_authorization(host,args.acknowledge_authorization)
        report=ScanResult("1.0",VERSION,safe_url(url),now(),"",scope)
        if not args.no_http:
            report.http,findings=audit_http(url,args.http_timeout,args.acknowledge_authorization); report.findings.extend(findings)
        if not args.no_ports:
            report.open_ports=scan_tcp_ports(host,parse_ports(args.ports),args.timeout,args.workers,args.acknowledge_authorization)
        report.finished_at=now(); jp,mp=write_reports(report,args.output_dir)
        print(json.dumps({"status":"completed","findings":len(report.findings),"open_ports":len(report.open_ports),
            "json_report":str(jp),"markdown_report":str(mp)},indent=2)); return 0
    except (ValueError,PermissionError) as exc:
        print(f"error: {exc}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
