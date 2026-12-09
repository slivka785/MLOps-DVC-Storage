import argparse,json,os,uuid
from kafka import KafkaProducer
def main():
 p=argparse.ArgumentParser();p.add_argument('--text',required=True);p.add_argument('--id',default=None);p.add_argument('--bootstrap',default=os.getenv('KAFKA_BOOTSTRAP','localhost:9092'));a=p.parse_args()
 msg={'id':a.id or str(uuid.uuid4()),'text':a.text};k=KafkaProducer(bootstrap_servers=a.bootstrap,value_serializer=lambda v:json.dumps(v,ensure_ascii=False).encode('utf-8'),acks='all',retries=5);m=k.send('messages',msg).get(timeout=20);k.flush();k.close();print(json.dumps({'status':'sent','topic':m.topic,'partition':m.partition,'offset':m.offset,'message':msg},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
