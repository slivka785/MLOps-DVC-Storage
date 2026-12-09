from pathlib import Path
import random, pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def main():
    rng=random.Random(44); base=pd.read_csv(ROOT/'data/messages.csv')
    # Deliberate distribution/content shift: phishing prevalence rises from 10% to 30%,
    # with more URL-heavy and account-verification phrasing. All examples remain synthetic.
    ph=base[base.label==1].sample(n=72,replace=True,random_state=44).copy()
    leg=base[base.label==0].sample(n=168,replace=True,random_state=45).copy()
    ph['text']=ph.text.map(lambda s: 'Проверка безопасности: '+s+' Дополнительное подтверждение требуется для продолжения.')
    leg['text']=leg.text.map(lambda s: s+' Справочная ссылка: https://intranet.example/status.')
    cur=pd.concat([ph,leg],ignore_index=True).sample(frac=1,random_state=46).reset_index(drop=True)
    cur['id']=[f'current_{i+1:04d}' for i in range(len(cur))]
    cur['family_id']=[f'current_{i+1:04d}' for i in range(len(cur))]
    cur['source']='synthetic_drift_demo'
    out=ROOT/'data/current_messages.csv';cur.to_csv(out,index=False,encoding='utf-8')
    print(f'Created {len(cur)} drift-demo rows: {int(cur.label.sum())} phishing / {len(cur)-int(cur.label.sum())} legitimate -> {out}')
if __name__=='__main__':main()
