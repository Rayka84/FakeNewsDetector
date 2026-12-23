import re
import pandas as pd
_REPL = {'ي': 'ی', 'ى': 'ی', 'ك': 'ک', 'ۀ': 'ه', 'ة': 'ه', '\u200c': ' '}
_DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')

def normalize_persian_text(text) -> str:
    text = '' if text is None or (isinstance(text, float) and pd.isna(text)) else str(text)
    for old, new in _REPL.items():
        text = text.replace(old, new)
    text = re.sub('<.*?>', ' ', text)
    text = re.sub('https?://\\S+', ' ', text)
    text = re.sub('[\\u064B-\\u0652\\u0640]', '', text)
    text = text.translate(_DIGITS)
    return re.sub('\\s+', ' ', text).strip()

def combine_title_text(title, text) -> str:
    return normalize_persian_text(title) + ' [SEP] ' + normalize_persian_text(text)

def load_and_clean(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.dropna(subset=['title', 'text', 'label'])
    df['label'] = df['label'].str.strip().str.lower()
    df = df[df['label'].isin(['fake', 'real'])]
    df['content'] = [combine_title_text(t, x) for t, x in zip(df['title'], df['text'])]
    df = df[df['content'].str.len() > 10].drop_duplicates(subset='content')
    return df.reset_index(drop=True)
