"""Optional Optuna tuning example from the course materials; runs grouped CV only."""
from pathlib import Path
import optuna, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedGroupKFold, cross_val_score
ROOT=Path(__file__).resolve().parents[1]
def main():
    df=pd.read_csv(ROOT/'data/messages.csv'); y=df.label.astype(int); groups=df.family_id.astype(str)
    cv=StratifiedGroupKFold(n_splits=4,shuffle=True,random_state=20261208)
    def objective(trial):
        model=Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,trial.suggest_int('ngram_max',1,2)),max_features=trial.suggest_categorical('max_features',[10000,20000,30000]),sublinear_tf=True)),
          ('classifier',LogisticRegression(C=trial.suggest_float('C',0.05,5,log=True),class_weight=trial.suggest_categorical('class_weight',[None,'balanced']),max_iter=2000,solver='liblinear'))])
        return cross_val_score(model,df.text,y,groups=groups,cv=cv,scoring='average_precision',n_jobs=-1).mean()
    study=optuna.create_study(direction='maximize',study_name='phishing-grouped-cv'); study.optimize(objective,n_trials=20)
    out={'best_value':study.best_value,'best_params':study.best_params,'trials':len(study.trials),'cv':'StratifiedGroupKFold','metric':'average_precision'}
    (ROOT/'reports/optuna_best.json').write_text(__import__('json').dumps(out,ensure_ascii=False,indent=2),encoding='utf-8'); print(out)
if __name__=='__main__':main()
