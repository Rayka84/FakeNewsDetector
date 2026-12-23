import re
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
EMOTIONAL = ['فوری', 'باورنکردنی', 'شوک', 'شوکه', 'افشاگری', 'وحشتناک', 'فاجعه', 'رسوایی', 'جنجال']
CERTAINTY = ['حتما', 'قطعی', 'صددرصد', '100%', 'بدون شک', 'تضمینی']
VAGUE_SRC = ['منابع آگاه', 'منبع آگاه', 'به نقل از یک منبع', 'گفته می\u200cشود', 'گفته میشود']
FEATURE_NAMES = ['word_count', 'log_chars', 'exclamations', 'questions', 'digits', 'urls', 'quotes', 'emotional', 'certainty', 'vague_source', 'caps_ratio']

def extract_features(content: str) -> list:
    words = content.split()
    n = max(len(words), 1)
    cnt = lambda lst: sum((content.count(w) for w in lst))
    return [len(words), np.log1p(len(content)), content.count('!') + content.count('❗'), content.count('?') + content.count('؟'), len(re.findall('\\d+', content)), len(re.findall('https?://\\S+', content)), content.count('«') + content.count('"'), cnt(EMOTIONAL), cnt(CERTAINTY), cnt(VAGUE_SRC), sum((1 for w in words if w.isupper() and len(w) > 1)) / n]

class HandFeatures(BaseEstimator, TransformerMixin):

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.array([extract_features(x) for x in X], dtype=float)
