"""Full source breadth inventory. Text matches are evidence, never proof of PLC behavior."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
PLC=ROOT/'TwinCAT Project1'
API_HEADER=['project','file','object','api','visibility','coverage','review_kind','review_basis','returns','false_tokens','else_tokens','codes','literal_reasons','result_channel','display_path','test','verification','source_sha256']
BRANCH_HEADER=['project','file','object','api','implementation_line','source','classification','context','api_codes','result_channel','review']
def clean(code):
 return re.sub(r"'(?:(?:'')|[^'])*'|//[^\n]*|\(\*[\s\S]*?\*\)",lambda m:'' if m[0].startswith(('//','(*')) else m[0],code)
def implementations():
 for p in sorted(PLC.rglob('*.TcPOU')):
  obj=ET.parse(p).find('POU')
  if obj is None:continue
  for node in [obj]+obj.findall('Method'):
   yield p,node,node.findtext('Declaration') or '',node.findtext('Implementation/ST') or ''
def fingerprint(decl,code):
 return hashlib.sha256((decl.replace('\r\n','\n')+'\n'+code.replace('\r\n','\n')).encode()).hexdigest()
def role(name,decl,code,explicit):
 if explicit:return explicit['kind'],'Targeted source edit/query analysis recorded in diagnostic-review.json'
 if not clean(code).strip():return 'empty-body','No executable rejection; methods/inherited cycle owner implement behavior'
 if name.startswith('HMI_Update') or name in {'GetHmiStatus','UpdateCellStatus','ReadEntry','UpdateFrameDisplay'}:return 'status-projection','Copies result/diagnostic snapshots; validity and readiness are status, not admission'
 if name=='BindSettings':return 'settings-binding','Selects settings pointer; Setup/Config/readiness checks own binding rejection'
 if name=='CategorizeError':return 'error-classification','Maps native policy/category and preserves supplied native description'
 if 'ST_ExecutionError' in decl or 'ST_CheckReport' in decl:return 'typed-result','Invocation error/check output or typed return; see concrete codes and source contexts'
 if re.search(r':\s*ST_(?:ExecutionReceipt|RequestReceipt|ResourceReservation)\b',decl):return 'receipt','Admission/result returned with request/execution/reservation identity'
 if name in {'HMI_ReadControl','ReadCellHMI'}:return 'hmi-mailbox','No trigger is quiet; fresh requests use receipts or existing diagnostic status'
 if re.search(r'\b(?:Fail\w*|ReportFault|ReportDiagnostic|ReportDetailedDiagnostic|Reject\w*)\s*\(',code):return 'driver-with-failure-path','Existing execution/request/native result and Messenger carry failures; waiting requires evidence'
 if re.search(r'\bFUNCTION\s+',decl):return 'pure-function','Value/predicate/format helper, not request admission; checked callers validate finite/domain values'
 if re.match(r'(?:Get|Read|Is|Has|Can|Check|Supports|Confirm|Wait|All|Any|Find|Owns|Active|Current|NextId|SafetyStop|Operational|TCP|Native|Sensor|GripMatches|GripperMatches|ObjectConfirmed|SamePhotoPose)',name):return 'query-or-confirmation','FALSE/empty means absent or unconfirmed evidence; action caller owns refusal/timeout'
 if re.search(r'\b(?:Start|Stop|Reset|Recover|Connect|Disconnect|Reconnect|Complete|Control)\s*:=\s*\w+\(',code):return 'result-forwarder','Returns subordinate receipt/result without replacing its cause'
 if name.startswith(('On','HW_')):return 'callback-or-hardware-hook','Optional hooks may be quiet; dispatcher handles synchronous action-hook failure'
 return 'internal-control','State/storage/transport helper; source contexts distinguish wait, bookkeeping and failure propagation'
BEHAVIORAL={
 'F_ConvertUnit.F_ConvertUnit':'test_executed_st_diagnostics: conversion, finite/enum/overflow rejection and atomic output',
 'F_CheckMotionLimits.F_CheckMotionLimits':'test_executed_st_diagnostics: axis bounds, finite settings and unknown command',
 'FB_F2_Jog.SetLinearVelocity':'test_executed_st_diagnostics: setter acceptance/rejection without mutation',
 'FB_D2_MotionDevice.PollCommandExecution':'test_motion_stop_regression: cancellation correlation, root fault and hold evidence',
 'FB_U_RequestManager.Complete':'test_request_completion_compatibility: legacy calls, typed cause and fresh defaults',
 'FB_U_RequestManager.CompleteWithFailure':'test_request_completion_compatibility and test_executed_st_diagnostics: typed cause and explicit missing-detail fallback',
 'F_CombineResults.F_CombineResults':'test_executed_st_diagnostics: accepted/pending/failed results and unknown enum rejection',
 'FB_F3_UnitCommunication.HW_PauseMotion':'test_executed_st_diagnostics: unimplemented hook returns typed unsupported reason',
 'FB_F3_UnitCommunication.HW_ResumeMotion':'test_executed_st_diagnostics: unimplemented hook returns typed unsupported reason',
 'FB_E4_ChangeTool.OnAcceptParameters':'test_diagnostic_breadth: sequential point loads preserve first cause',
 'FB_E4_Landmark.OnExecute':'test_diagnostic_breadth: sequential decode/geometry preserve first cause'}
def generate():
 review=json.loads((ROOT/'docs/diagnostic-review.json').read_text(encoding='utf-8'));rows=[];branches=[]
 for p,node,decl,original in implementations():
  code=clean(original);lexical=re.sub(r"'(?:(?:'')|[^'])*'","''",code)
  name=node.get('Name');stem=p.stem;key=stem+'.'+name;kind,basis=role(name,decl,code,review.get(key))
  codes=sorted(set(re.findall(r'(?:nErrorId|nDeviceCode|nDiagnosticId|nID|nCode)\s*:=\s*(16#[0-9A-Fa-f]+|[1-9]\d*)\b',code)+re.findall(r'\b(?:ReportFault|ReportDiagnostic|ReportDetailedDiagnostic|CellRequestFailed|FailCommand|FailLink|SetOverflow)\(\s*(16#[0-9A-Fa-f]+|[1-9]\d*)\b',code)))
  reasons=list(dict.fromkeys(re.findall(r"(?:sReason|sMessage|sErrorText|sDescription|sText)\s*:=\s*'((?:''|[^'])+)'",code)+re.findall(r"\bFail\(\s*'((?:''|[^'])+)'",code)))
  channels=sorted(set(re.findall(r'\bST_(?:ExecutionError|ExecutionReceipt|RequestReceipt|RequestResult|CommandResult|CommandStatus|ResourceReservation|CheckReport|TransitionVote)\b',decl)))
  if re.search(r'stDiagnostic\s*=>|stError\s*=>',code):channels.append('typed child output forwarded/captured')
  if re.search(r'\b(?:Fail\w*|ReportFault|ReportDiagnostic|ReportDetailedDiagnostic)\(',code):channels.append('existing execution/native/request state + Messenger')
  if 'HMI_' in code:channels.append('existing HMI status')
  channel='; '.join(channels) or 'value/query/driver state; no standalone admission receipt'
  display='HMI snapshot present; live UI/ADS layout unverified' if 'HMI_' in code else 'owning caller/component forwards result; live display chain unverified'
  if kind in {'pure-function','query-or-confirmation','read-only-query-proof','normal-query','empty-body','settings-binding'}:display='no independent error event; checked/action caller owns display'
  evidence='test_diagnostic_breadth: XML/ST structure, known enum references, declarations and inventory parity'
  if key in BEHAVIORAL:evidence+='; '+BEHAVIORAL[key]
  if stem=='FB_U_Resource' and name in {'BindResource','ReserveResource','DelegateResource','RevokeResource','ReleaseResource'}:evidence+='; test_executed_st_diagnostics: selected ownership/delegation/ID/first-failure cases'
  file=p.relative_to(ROOT).as_posix();project=p.relative_to(PLC).parts[0]
  visibility='PUBLIC' if 'METHOD PUBLIC' in decl else ('PROTECTED' if 'METHOD PROTECTED' in decl else 'internal/function/cyclic')
  rows.append([project,file,stem,name,visibility,'BREADTH_SOURCE_CHECKED',kind,basis,len(re.findall(r'\bRETURN\b',lexical)),len(re.findall(r'\bFALSE\b',lexical)),len(re.findall(r'\bELSE\b',lexical)),'; '.join(codes),' | '.join(reasons),channel,display,evidence,'static breadth; selected behavioral tests only; TwinCAT/runtime unverified',fingerprint(decl,original)])
  lines=original.splitlines()
  for line_no,line in enumerate(lines,1):
   text=clean(line);without_strings=re.sub(r"'(?:(?:'')|[^'])*'","''",text)
   if not re.search(r'\b(?:RETURN|FALSE|ELSE|FAILURE|ERROR|REJECTED|FAILED)\b|\b(?:Fail\w*|Reject\w*|ReportFault)\s*\(',without_strings,re.I):continue
   context=' '.join(x.strip() for x in lines[max(0,line_no-4):min(len(lines),line_no+4)])
   if kind in {'read-only-query-proof','normal-query','query-or-confirmation','pure-function'}:classification='query/value/confirmation; action caller decides admission'
   elif re.search(r'\b(?:Fail\w*|Reject\w*|ReportFault)\s*\(|\.eCode\s*:=\s*E_ExecutionError\.(?!NONE)',text,re.I):classification='failure/cause handling; see code/message/output in context'
   elif 'RETURN' in without_strings.upper():classification='early return; predicate and retained/forwarded result shown in context'
   elif 'ELSE' in without_strings.upper():classification='alternative/default branch; selector and result shown in context'
   else:classification='boolean/status/result assignment; not itself proof of rejection'
   branches.append([project,file,stem,name,line_no,line.strip(),classification,context,'; '.join(codes),channel,'full static breadth scan; not exhaustively executed'])
 return rows,branches

def run():
 rows,branches=generate()
 for name,header,data in [('diagnostic-api-matrix.csv',API_HEADER,rows),('diagnostic-branch-inventory.csv',BRANCH_HEADER,branches)]:
  with (ROOT/'docs'/name).open('w',encoding='utf-8-sig',newline='') as f:
   writer=csv.writer(f);writer.writerow(header);writer.writerows(data)
 print('Implementations:',len(rows),'branch candidates:',len(branches))
 print('Project counts:',dict(Counter(row[0] for row in rows)))
 print('Review roles:',dict(Counter(row[6] for row in rows)))
if __name__=='__main__':run()
