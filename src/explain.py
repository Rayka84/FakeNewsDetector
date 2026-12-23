import re
from .feature_extraction import EMOTIONAL, CERTAINTY, VAGUE_SRC

def rule_reasons(title: str, text: str, source: str | None) -> list[str]:
    full = f'{title} {text}'
    r = []
    if any((w in title for w in EMOTIONAL)) or title.count('!') >= 1:
        r.append('تیتر احساسی یا اغراق\u200cآمیز')
    if any((w in full for w in VAGUE_SRC)):
        r.append('استناد به منبع نامشخص')
    if full.count('!') >= 3:
        r.append('علامت تعجب زیاد')
    if not source and (not re.search('https?://', full)):
        r.append('نبود منبع مشخص')
    if len(text.split()) < 20:
        r.append('متن بسیار کوتاه؛ اطمینان مدل کمتر است')
    return r

def top_words(model, content: str, k: int=5) -> list[str]:
    try:
        vec, clf = (model.named_steps['tfidf'], model.named_steps['clf'])
        X = vec.transform([content])
        names = vec.get_feature_names_out()
        sign = 1 if clf.classes_[1] == 'fake' else -1
        contrib = X.multiply(clf.coef_[0] * sign).tocoo()
        pairs = sorted(zip(contrib.data, contrib.col), reverse=True)[:k]
        return [names[c] for v, c in pairs if v > 0]
    except Exception:
        return []
