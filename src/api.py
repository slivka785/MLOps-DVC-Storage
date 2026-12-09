import os,time,json
from pathlib import Path
import joblib
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field
from prometheus_client import Counter,Histogram,Gauge,generate_latest,CONTENT_TYPE_LATEST
from starlette.responses import Response
ROOT=Path(__file__).resolve().parents[1]; MODEL_PATH=Path(os.getenv('MODEL_PATH',str(ROOT/'models/phishing_pipeline.joblib')))
app=FastAPI(title='MLOps Phishing Detector API',version='1.0.0')
PRED=Counter('phishing_predictions_total','Number of predictions',['class_name']); LAT=Histogram('phishing_prediction_latency_seconds','Prediction latency'); LOADED=Gauge('phishing_model_loaded','Whether model is loaded'); MODEL=None
THRESHOLD=0.5
class Message(BaseModel):id:str|None=None;text:str=Field(min_length=3,max_length=10000)
@app.on_event('startup')
def startup():
    global MODEL,THRESHOLD
    threshold_path=MODEL_PATH.parent/'decision_threshold.json'
    if threshold_path.exists():
        try: THRESHOLD=float(json.loads(threshold_path.read_text(encoding='utf-8'))['threshold'])
        except Exception: THRESHOLD=0.5
    if MODEL_PATH.exists():MODEL=joblib.load(MODEL_PATH);LOADED.set(1)
    else:LOADED.set(0)
@app.get('/health')
def health():return {'status':'ok' if MODEL is not None else 'degraded','model_loaded':MODEL is not None}
@app.get('/version')
def version():return {'model_file':MODEL_PATH.name,'model_loaded':MODEL is not None,'model_name':'phishing-message-classifier','decision_threshold':THRESHOLD}
@app.post('/predict')
def predict(item:Message):
    if MODEL is None:raise HTTPException(503,'Model is not loaded; run START_PROJECT.ps1 first')
    start=time.perf_counter()
    with LAT.time():prob=MODEL.predict_proba([item.text])[0];label=int(float(prob[1])>=THRESHOLD)
    name='phishing' if label==1 else 'legitimate';PRED.labels(name).inc()
    return {'id':item.id,'label':label,'class_name':name,'phishing_probability':round(float(prob[1]),6),'decision_threshold':THRESHOLD,'latency_ms':round((time.perf_counter()-start)*1000,3)}
@app.get('/metrics')
def metrics():return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)
