"""Read-only local source and optional dependency audit."""
import argparse,json,re,subprocess,sys
from pathlib import Path
SECRET=[("private-key",re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),("aws-access-key",re.compile(r"\\bAKIA[0-9A-Z]{16}\\b")),("token-assignment",re.compile(r"(?i)\\b(?:api[_-]?key|access[_-]?token|client[_-]?secret)\\s*[:=]\\s*['\\\"][A-Za-z0-9_\\-]{16,}['\\\"]"))]
RISK=[("dynamic-eval",re.compile(r"\\beval\\s*\\(")),("shell-true",re.compile(r"subprocess\\.(?:run|Popen|call)\\([^\\n]*shell\\s*=\\s*True")),("unsafe-deserialization",re.compile(r"\\bpickle\\.loads?\\s*\\(")),("disabled-tls-verification",re.compile(r"verify\\s*=\\s*False"))]
EXCLUDED={".git",".venv","venv","node_modules","__pycache__",".pytest_cache"}
def scan(root:Path):
    findings=[]; count=0
    for p in root.rglob("*"):
        if not p.is_file() or any(x in EXCLUDED for x in p.parts) or p.suffix.lower() not in {".py",".js",".ts",".json",".yml",".yaml",".toml",".env",".sh",".md"}: continue
        try: lines=p.read_text(errors="replace").splitlines()
        except OSError: continue
        count+=1
        for n,line in enumerate(lines,1):
            for severity,rules in (("high",SECRET),("review",RISK)):
                for name,rx in rules:
                    if rx.search(line): findings.append({"severity":severity,"rule":name,"path":str(p.relative_to(root)),"line":n,"snippet":line.strip()[:180]})
    return {"schema_version":1,"files_scanned":count,"findings":findings,"summary":{"high":sum(x['severity']=='high' for x in findings),"review":sum(x['severity']=='review' for x in findings)},"limitations":["Pattern matching is not proof of exploitability.","No project code is executed.","Manual review remains necessary."]}
def main():
    a=argparse.ArgumentParser(); a.add_argument("path",nargs="?",default="."); a.add_argument("--out",default="security-audit.json"); x=a.parse_args(); r=scan(Path(x.path).resolve()); Path(x.out).write_text(json.dumps(r,indent=2)+"\\n"); print(r["summary"]); return 1 if r["summary"]["high"] else 0
if __name__=="__main__": raise SystemExit(main())
