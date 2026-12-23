import csv, sys, collections
from src.predict import predict_news
rows = list(csv.DictReader(open('data/eval/claims.csv', encoding='utf-8')))
tp = fp = tn = fn = 0
bad = []
for r in rows:
    p = predict_news(r['claim'], '', None)['label']
    ok = p == r['label']
    if r['label'] == 'real':
        tp += ok
        fn += not ok
    else:
        tn += ok
        fp += not ok
    if not ok:
        bad.append((r['kind'], r['label'], p, r['claim']))
n = len(rows)
print(f'نمونه\u200cها={n}  دقت={(tp + tn) / n:.2%}')
print(f'خبر درست ردشده (FN)={fn}   خبر جعلی پذیرفته\u200cشده (FP)={fp}')
for b in bad:
    print('خطا:', *b)
