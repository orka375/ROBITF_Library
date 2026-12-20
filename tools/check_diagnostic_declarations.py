"""Static TwinCAT declaration checks; no compiler, installation or PLC connection."""
from pathlib import Path
import re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
PLC=ROOT/'TwinCAT Project1'
def clean(s):
 s=re.sub(r'\(\*[\s\S]*?\*\)|//[^\n]*|\{[^}]*\}','',s)
 return s

def signature(decl):
 d=clean(decl)
 ret=re.search(r'METHOD\s+(?:(?:PUBLIC|PRIVATE|PROTECTED|INTERNAL|FINAL|ABSTRACT)\s+)*\w+\s*(?::\s*(\w+))?',d,re.I)
 args=[]
 for block in re.finditer(r'VAR_(INPUT|OUTPUT|IN_OUT)\b([\s\S]*?)END_VAR',d,re.I):
  for variable in block[2].split(';'):
   if not variable.strip():continue
   pair=re.match(r'\s*([\w\s,]+)\s*:\s*([^:=]+)',variable)
   if pair:
    for name in pair[1].split(','):args.append((block[1].upper(),name.strip().lower(),' '.join(pair[2].lower().split())))
 return ((ret[1] or '').lower() if ret else '',tuple(args))

def inspect():
 objects={}
 for p in list(PLC.rglob('*.TcPOU'))+list(PLC.rglob('*.TcIO')):
  tree=ET.parse(p);node=tree.find('POU')
  if node is None:node=tree.find('Itf')
  if node is None:continue
  d=re.split(r'\bVAR\w*\b',clean(node.findtext('Declaration') or ''),maxsplit=1)[0]
  methods={m.get('Name').lower():signature(m.findtext('Declaration') or '') for m in node.findall('Method')}
  base=re.search(r'\bEXTENDS\s+([\w.,\s]+?)(?:\bIMPLEMENTS\b|\bVAR\b|$)',d)
  bases=re.findall(r'\w+(?:\.\w+)*',base[1]) if base else []
  itfs=re.search(r'\bIMPLEMENTS\s+([\w.,\s]+?)(?:\bVAR\b|$)',d)
  interfaces=re.findall(r'\w+(?:\.\w+)*',itfs[1]) if itfs else []
  objects[p.stem.lower()]={'path':p,'methods':methods,'bases':[b.split('.')[-1].lower() for b in bases], 'interfaces':[i.split('.')[-1].lower() for i in interfaces]}
 def inherited(name,visited=None):
  visited=set() if visited is None else visited
  if name not in objects or name in visited:return {}
  visited.add(name);obj=objects[name];out={}
  for base in obj['bases']:out.update(inherited(base,visited))
  out.update(obj['methods']);return out
 failures=[]
 for name,obj in objects.items():
  own=inherited(name)
  for parent in obj['bases']+obj['interfaces']:
   for method,sig in inherited(parent).items():
    if method not in own:failures.append((name,method,'missing method for '+parent))
    elif own[method]!=sig:failures.append((name,method,'signature differs from '+parent,own[method],sig))
 return failures
if __name__=='__main__':
 result=inspect()
 for error in result:print(error)
 print('Declaration mismatches:',len(result))
 raise SystemExit(bool(result))
