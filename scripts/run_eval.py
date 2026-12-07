from pathlib import Path
import json, subprocess, sys, xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
report=ROOT/'docs'/'evaluation_report.json'
cmd=[sys.executable,'-m','pytest','-q','tests/test_app.py',f'--junitxml={ROOT / "docs" / "eval_junit.xml"}']
result=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True)
xml_path=ROOT/'docs'/'eval_junit.xml'
cases=[]
if xml_path.exists():
    root=ET.parse(xml_path).getroot()
    for case in root.iter('testcase'):
        failed=case.find('failure') is not None or case.find('error') is not None
        cases.append({'scenario':case.attrib.get('name','unnamed'),'result':'FAIL' if failed else 'PASS','duration_seconds':float(case.attrib.get('time','0'))})
passed=sum(x['result']=='PASS' for x in cases); total=len(cases)
data={'evaluation':'Sahulat AI Option 4 - automated evaluation','core_scenarios_required':10,'automated_checks_including_regressions':total,'pass_count':passed,'scenario_count':total,'pass_rate_percent':round((passed/total*100) if total else 0,1),'overall_status':'PASS' if total>=10 and passed==total else 'NEEDS ATTENTION','scenarios':cases,'pytest_exit_code':result.returncode,'stdout':result.stdout.strip(),'stderr':result.stderr.strip()}
report.write_text(json.dumps(data,indent=2),encoding='utf-8')
print(json.dumps(data,indent=2))
sys.exit(result.returncode)
