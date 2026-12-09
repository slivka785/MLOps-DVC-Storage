import argparse,json
from pathlib import Path
import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset
from src.features import extract_features
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--reference',default=str(ROOT/'data/messages.csv'));p.add_argument('--current',default=str(ROOT/'data/current_messages.csv'));p.add_argument('--out',default=str(ROOT/'reports/drift_report.html'));a=p.parse_args()
 ref=pd.read_csv(a.reference);cur=pd.read_csv(a.current);rf=extract_features(ref);cf=extract_features(cur)
 result=Report([DataDriftPreset()]).run(reference_data=rf,current_data=cf);Path(a.out).parent.mkdir(parents=True,exist_ok=True);result.save_html(a.out)
 summary={'reference_rows':len(ref),'current_rows':len(cur),'reference_phishing_share':float(ref.label.mean()),'current_phishing_share':float(cur.label.mean()),'feature_means_reference':rf.mean().round(4).to_dict(),'feature_means_current':cf.mean().round(4).to_dict(),'note':'Feature drift is not itself proof of lower model quality; evaluate labelled current data separately. Current batch is deliberately synthetic and has a changed class prior.'}
 (ROOT/'reports/drift_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2));print('Evidently HTML:',a.out)
if __name__=='__main__':main()
