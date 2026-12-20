"""XML-preserving helpers for reviewed ST changes (no edits on import)."""
from pathlib import Path
import re,json,uuid
ROOT=Path(__file__).resolve().parents[1]
PLC=ROOT/'TwinCAT Project1'
MANIFEST=ROOT/'docs/diagnostic-review.json'

def path(name):
    paths=list(PLC.rglob(name+'.*'))
    assert len(paths)==1,(name,paths)
    return paths[0]
def read(name):return path(name).read_text(encoding='utf-8-sig')
def save(name,s):
    p=path(name);bom=p.read_bytes().startswith(b'\xef\xbb\xbf')
    p.write_text(s,encoding='utf-8-sig' if bom else 'utf-8',newline='\r\n')
def method(s,name,fn):
    pat=r'<Method\b[^>]*Name="'+re.escape(name)+r'"[\s\S]*?</Method>'
    s,n=re.subn(pat,lambda m:fn(m[0]),s);assert n==1,(name,n);return s
def body(m,fn):return re.sub(r'(<ST><!\[CDATA\[)([\s\S]*?)(\]\]></ST>)',lambda x:x[1]+fn(x[2])+x[3],m)
def declaration(m,fn):return re.sub(r'(<Declaration><!\[CDATA\[)([\s\S]*?)(\]\]></Declaration>)',lambda x:x[1]+fn(x[2])+x[3],m)
def output(m):
    def dec(d):
        if re.search(r'\bstDiagnostic\s*:',d):return d
        if 'VAR_OUTPUT' in d:return d.replace('VAR_OUTPUT','VAR_OUTPUT\n    stDiagnostic : ST_ExecutionError; // Invocation-correlated first failure.',1)
        return d+'VAR_OUTPUT\n    stDiagnostic : ST_ExecutionError; // Invocation-correlated first failure.\nEND_VAR\n'
    return declaration(m,dec)
def reset(b):return "// Each invocation starts with no failure; normal waiting/probes do not log.\nstDiagnostic.eCode := E_ExecutionError.NONE;\nstDiagnostic.nDeviceCode := 0;\nstDiagnostic.sMessage := '';\n"+b
def failure(code,msg,category='INVALID_PARAMETERS',channel='stDiagnostic'):
    expr=msg if msg.startswith(('CONCAT(',"'")) else "'"+msg.replace("'","''")+"'"
    return f'// Rejection {code}: first violated prerequisite; returned through {channel}.\n{channel}.eCode := E_ExecutionError.{category};\n{channel}.nDeviceCode := {code};\n{channel}.sMessage := {expr};\n'
def annotate(stem,name,code,messages,category='INVALID_PARAMETERS'):
    s=read(stem)
    def edit(m):
        m=output(m)
        def change(b):
            for i,msg in enumerate(messages):
                b,n=re.subn(r'THEN\s*RETURN;',lambda x:'THEN\n'+failure(code+i,msg,category)+'RETURN;',b,count=1)
                assert n==1,(stem,name,i)
            return reset(b)
        return body(m,change)
    save(stem,method(s,name,edit))
    record(stem,name,'invocation',list(range(code,code+len(messages))),messages)
def record(stem,name,kind,codes=None,reasons=None):
    data=json.loads(MANIFEST.read_text(encoding='utf-8')) if MANIFEST.exists() else {}
    data[stem+'.'+name]={'kind':kind,'codes':codes or [],'reasons':reasons or [],'verification':'source tests; TwinCAT build/runtime pending'}
    MANIFEST.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
def forward(stem,name,callees):
    s=read(stem)
    def edit(m):
        def code(b):
            for callee in callees:
                # Balanced argument scan, including named and nested arguments.
                pattern=re.compile(r'(?<![\w])'+re.escape(callee)+r'\(')
                hits=list(pattern.finditer(b))
                for hit in reversed(hits):
                    pos=hit.end();depth=1;quoted=False
                    while depth:
                        c=b[pos]
                        if c=="'":quoted=not quoted
                        if not quoted:
                            if c=='(':depth+=1
                            elif c==')':depth-=1
                        pos+=1
                    args=b[hit.end():pos-1]
                    if 'stDiagnostic =>' not in args:
                        b=b[:pos-1]+(', ' if args.strip() else '')+'stDiagnostic => stDiagnostic'+b[pos-1:]
            return b
        return body(output(m),code)
    save(stem,method(s,name,edit))
