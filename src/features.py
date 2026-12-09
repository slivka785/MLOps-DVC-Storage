import pandas as pd
SUSPICIOUS=("срочно","подтверд","парол","код","заблок","оплат","аккаунт","войти","кошелек","seed")
def extract_features(frame):
    texts=frame["text"].fillna("").astype(str)
    out=pd.DataFrame(index=frame.index)
    out["text_length"]=texts.str.len()
    out["url_count"]=texts.str.count(r"https?://|www\.")
    out["suspicious_term_count"]=texts.str.lower().apply(lambda s:sum(s.count(t) for t in SUSPICIOUS))
    out["uppercase_ratio"]=texts.apply(lambda s:sum(c.isupper() for c in s)/max(len(s),1))
    out["exclamation_count"]=texts.str.count("!")
    out["has_url"]=texts.str.contains(r"https?://|www\.",case=False).astype(int)
    return out.astype(float)
