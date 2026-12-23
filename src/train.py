import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from . import config
from .evaluate import evaluate_model, save_report
from .feature_extraction import HandFeatures
from .preprocessing import load_and_clean

def tfidf():
    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=50000)

def build(kind: str):
    if kind == 'logreg':
        return Pipeline([('tfidf', tfidf()), ('clf', LogisticRegression(max_iter=1000, class_weight='balanced'))])
    if kind == 'svm':
        return Pipeline([('tfidf', tfidf()), ('clf', CalibratedClassifierCV(LinearSVC(class_weight='balanced'), cv=3))])
    if kind == 'logreg_features':
        feats = FeatureUnion([('tfidf', tfidf()), ('hand', Pipeline([('f', HandFeatures()), ('s', StandardScaler())]))])
        return Pipeline([('feats', feats), ('clf', LogisticRegression(max_iter=2000, class_weight='balanced'))])
    raise ValueError(kind)

def main():
    df = load_and_clean(config.RAW_DATA)
    df.to_csv(config.PROCESSED_DATA, index=False)
    print('توزیع کلاس\u200cها:\n', df['label'].value_counts())
    X_tr, X_te, y_tr, y_te = train_test_split(df['content'], df['label'], test_size=0.2, stratify=df['label'], random_state=config.RANDOM_STATE)
    results, models = ({}, {})
    for kind in ['logreg', 'svm', 'logreg_features']:
        m = build(kind).fit(X_tr, y_tr)
        models[kind] = m
        results[kind] = evaluate_model(m, X_te, y_te, kind)
    save_report(results)
    best = max(results, key=lambda k: results[k]['f1_fake'])
    print('بهترین مدل:', best)
    joblib.dump(models[best], config.MODEL_PATH)
    joblib.dump(models['logreg'], config.MODEL_PATH.with_name('baseline_logreg.pkl'))
if __name__ == '__main__':
    main()
