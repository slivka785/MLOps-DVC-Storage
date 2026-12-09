"""Coursework model-comparison example: TF-IDF -> TruncatedSVD -> GradientBoostingClassifier."""
from pathlib import Path
import json, pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedGroupKFold, cross_validate
ROOT=Path(__file__).resolve().parents[1]
def main():
    df=pd.read_csv(ROOT/'data/messages.csv'); y=df.label.astype(int); groups=df.family_id.astype(str)
    model=Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2),max_features=12000,sublinear_tf=True)),('svd',TruncatedSVD(n_components=80,random_state=20261208)),('classifier',GradientBoostingClassifier(n_estimators=100,learning_rate=0.05,max_depth=2,random_state=20261208))])
    cv=StratifiedGroupKFold(n_splits=4,shuffle=True,random_state=20261208)
    scores=cross_validate(model,df.text,y,groups=groups,cv=cv,scoring={'precision':'precision','recall':'recall','f1':'f1','pr_auc':'average_precision'},n_jobs=1)
    report={k:{'mean':float(v.mean()),'std':float(v.std())} for k,v in scores.items() if k.startswith('test_')}
    report.update({'model':'TF-IDF + TruncatedSVD + GradientBoostingClassifier','cv':'StratifiedGroupKFold(4)','note':'Comparison baseline only; LogisticRegression remains production model unless validation proves otherwise.'})
    (ROOT/'reports/gbc_comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
