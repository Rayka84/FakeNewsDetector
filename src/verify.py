"""
ماژول راستی‌آزمایی وب و بررسی منابع خبری.

شامل جستجوی آنلاین، تحلیل شباهت متن، کشف تغییرات کلیدی و ارزیابی اعتبار منابع.
"""
import math
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from . import config

# کلمات ایست فارسی (برای فیلتر کردن در تحلیل کلمات کلیدی)
STOP = set('و در به از که این آن را با برای است بود شد شده می های ها یک تا هم بر یا اما اگر هر نیز پس چون وی او ما شما آنها خود بین بعد قبل همه کرد کرده کند گفت باید دارد دارند می‌شود نمی'.split())

# هدر HTTP برای درخواست‌های وب
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) FakeNewsChecker'}

# غلط‌های املایی رایج فارسی
COMMON_ERRORS = {
    'اطلاغات': 'اطلاعات', 'مطمعن': 'مطمئن', 'مسعول': 'مسئول', 'مسول': 'مسئول',
    'خاستن': 'خواستن', 'خاهد': 'خواهد', 'خوداحافظ': 'خداحافظ',
    'درصورتیکه': 'درصورتی‌که', 'انشالله': 'ان‌شاءالله', 'بلخره': 'بالاخره',
    'بلاخره': 'بالاخره', 'ضروت': 'ضرورت', 'اتفقات': 'اتفاقات',
    'مصاحبع': 'مصاحبه', 'احتیات': 'احتیاط', 'تاحال': 'تاکنون',
    'مسعولین': 'مسئولین', 'اینکع': 'اینکه', 'کع': 'که', 'بع': 'به',
    'آنکع': 'آنکه', 'هسنتد': 'هستند', 'میباشد': 'می‌باشد'
}

# الگوهای املایی غیرممکن در فارسی
IMPOSSIBLE = re.compile(r'(ءء|ةة|ًً|ٌٌ|[آ]ا|ئئ|ؤؤ|اآ|ژژ|ظظ|طط|صص|ثث|ذذ|ضض)|^[ًٌٍَُِّْ]|[ءئؤ]{2}')

# کلمات نشانگر تردید و شایعه
HEDGE = ('احتمال', 'شایعه', 'ادعا', 'گمانه', 'پیش‌بینی', 'پیشگویی', 'ممکن است', 'قرار است', '؟', '?')

# کلمات نشانگر تکذیب
DEBUNK = ('تکذیب', 'شایعه', 'کذب', 'جعلی', 'فیک', 'نادرست', 'ادعای کذب',
          'صحت ندارد', 'واقعیت ندارد', 'فاکت چک', 'راستی‌آزمایی', 'دروغ')

# امتیاز اعتبار دامنه‌های خبری شناخته‌شده (0 تا 1)
TRUSTED = {
    'irna.ir': 0.9, 'isna.ir': 0.9, 'mehrnews.com': 0.85,
    'tasnimnews.ir': 0.85, 'tasnimnews.com': 0.8, 'farsnews.ir': 0.75,
    'khabaronline.ir': 0.8, 'hamshahrionline.ir': 0.8, 'ilna.ir': 0.8,
    'ana.press': 0.75, 'yjc.ir': 0.8, 'eghtesadonline.com': 0.75,
    'donya-e-eqtesad.com': 0.85, 'shana.ir': 0.8, 'snn.ir': 0.75,
    'bbc.com': 0.9, 'euronews.com': 0.85, 'dw.com': 0.88,
    'iranintl.com': 0.7, 'reuters.com': 0.95, 'ir.voanews.com': 0.8,
    'radiofarda.com': 0.8, 'irinn.ir': 0.8, 'iribnews.ir': 0.8,
    'tabnak.ir': 0.65, 'namnak.com': 0.6, 'entekhab.ir': 0.7, 'asriran.com': 0.65
}

# رسانه‌های اصلی ایران (برای جستجوی هدفمند)
IR_NEWS = [
    'irna.ir', 'isna.ir', 'tasnimnews.ir', 'tasnimnews.com', 'mehrnews.com',
    'farsnews.ir', 'khabaronline.ir', 'hamshahrionline.ir', 'yjc.ir',
    'ilna.ir', 'shana.ir', 'iribnews.ir', 'tabnak.ir'
]

# جدول تبدیل اعداد فارسی/عربی به لاتین
_DIG = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def tokens(t: str) -> list[str]:
    """تبدیل متن به لیست توکن‌های فارسی، انگلیسی و عددی."""
    return re.findall(r'[\u0600-\u06FF]+|[A-Za-z]+|\d+', t.replace('\u200c', ' '))


def keywords(t: str) -> set[str]:
    """استخراج کلمات کلیدی (حذف ایست‌واژه‌ها و اعداد)."""
    return {w for w in tokens(t) if len(w) > 2 and w not in STOP and not w.isdigit()}


def norm(t: str) -> str:
    """نرمال‌سازی متن: تبدیل اعداد، یکسان‌سازی حروف، حذف اعراب."""
    t = t.translate(_DIG).replace('ي', 'ی').replace('ك', 'ک').replace('\u200c', ' ')
    t = re.sub(r'[\u064B-\u0652\u0640]', '', t)  # حذف اعراب
    return re.sub(r'[^\w\s]', ' ', t.lower())


def stem(w: str) -> str:
    """ریشه‌یابی ساده فارسی (حذف پسوندهای رایج)."""
    for suf in ('های', 'ها', 'ات', 'ان', 'ای'):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w


def kw_stem(t: str) -> set:
    """استخراج ریشه کلمات کلیدی."""
    return {stem(w) for w in keywords(norm(t))}


def numbers(t: str) -> set:
    """استخراج همه اعداد از متن."""
    return set(re.findall(r'\d+(?:\.\d+)?', norm(t)))


def _grams(t: str, n=3) -> Counter:
    """تولید character n-grams از کلمات کلیدی مرتب‌شده."""
    t = ' '.join(sorted(kw_stem(t)))
    return Counter(t[i:i + n] for i in range(max(len(t) - n + 1, 0)))


def cosine(a: str, b: str) -> float:
    """محاسبه شباهت کسینوسی بین دو متن بر اساس character trigrams."""
    A, B = _grams(a), _grams(b)
    dot = sum(A[k] * B[k] for k in A)
    norm_a = math.sqrt(sum(v * v for v in A.values()))
    norm_b = math.sqrt(sum(v * v for v in B.values()))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


def similarity(claim: str, cand: str) -> float:
    """
    محاسبه شباهت معنایی بین دو متن.
    
    ترکیب از coverage کلمات کلیدی (60%) و شباهت کسینوسی (40%).
    """
    q = kw_stem(claim)
    if not q:
        return 0.0
    cov = len(q & kw_stem(cand)) / len(q)
    return 0.6 * cov + 0.4 * cosine(claim, cand)


def spelling_check(text: str) -> dict:
    """
    بررسی املای فارسی و کشف مشکلات نگارشی.
    
    Returns:
        dict با کلیدهای score (0-1), issues (لیست مشکلات), bad_words (نمونه‌ها)
    """
    words = [w for w in tokens(text) if re.match(r'[\u0600-\u06FF]+$', w)]
    if not words:
        return {'score': 0.5, 'issues': [], 'bad_words': []}
    
    bad, issues = [], []
    
    for w in words:
        # تکرار حروف یا الگوهای غیرممکن
        if re.search(r'(.)\1{2,}', w) or IMPOSSIBLE.search(w):
            bad.append(w)
        # غلط‌های املایی شناخته‌شده
        elif w in COMMON_ERRORS:
            bad.append(f'{w} (درست: {COMMON_ERRORS[w]})')
        # استفاده از ی/ک عربی به جای فارسی
        elif re.search('[يك]', w):
            bad.append(w)
        # کلمات بدون مصوت (مشکوک)
        elif len(w) >= 4 and not re.search('[اآوی]', w) and w not in STOP and len(set(w)) >= 4:
            bad.append(w)
    
    ratio = len(bad) / len(words)
    if bad:
        issues.append(f'{len(bad)} کلمه مشکوک به غلط املایی ({ratio:.0%})')
    
    # ترکیب نامتعارف فارسی-لاتین
    mixed = [w for w in re.findall(r'\S+', text) 
             if re.search('[A-Za-z]', w) and re.search(r'[\u0600-\u06FF]', w)]
    if mixed:
        issues.append('ترکیب نامعمول حروف فارسی و لاتین در یک کلمه')
    
    # علامت‌گذاری افراطی
    if re.search(r'[!؟?]{3,}', text):
        issues.append('علامت‌گذاری افراطی')
    
    # فاصله‌گذاری نادرست
    if re.search(r'\s[،.؛:!؟]', text):
        issues.append('فاصله‌گذاری نادرست پیش از علامت نگارشی')
    
    score = max(0.0, 1 - 5 * ratio - (0.2 if mixed else 0))
    return {'score': score, 'issues': issues, 'bad_words': bad[:8]}


def coherence_check(title: str, text: str) -> dict:
    """
    بررسی انسجام و ساختار منطقی متن.
    
    بررسی نسبت کلمات ربط، طول جملات، ارتباط عنوان-متن و طول کلمات.
    
    Returns:
        dict با کلیدهای score (0-1), issues (لیست مشکلات), short (آیا متن کوتاه است)
    """
    toks = tokens(text)
    issues = []
    score = 1.0
    
    if len(toks) < 8:
        return {'score': 0.7, 'short': True, 'issues': []}
    
    # بررسی نسبت کلمات ربط/دستوری
    stop_ratio = sum(w in STOP for w in toks) / len(toks)
    if stop_ratio < 0.08:
        score -= 0.35
        issues.append('نسبت کلمات ربط/دستوری بسیار پایین؛ متن شبیه فهرست کلمات بی‌ربط است')
    
    # بررسی طول جملات
    sents = [s for s in re.split(r'[.!؟?\n]+', text) if s.strip()]
    avg_sent_len = len(toks) / max(len(sents), 1)
    if avg_sent_len > 60:
        score -= 0.15
        issues.append('جمله‌های بسیار طولانی و بدون نقطه‌گذاری')
    
    # بررسی ارتباط عنوان با متن
    if title:
        tk, xk = keywords(title), keywords(text)
        if tk and len(xk) > 5:
            overlap = len(tk & xk) / len(tk)
            if overlap < 0.15:
                score -= 0.25
                issues.append('عنوان با متن خبر ارتباط معنایی ندارد')
    
    # بررسی طول متوسط کلمات
    avg_len = sum(map(len, toks)) / len(toks)
    if avg_len < 2.3 or avg_len > 9:
        score -= 0.2
        issues.append('طول کلمات غیرعادی (احتمال متن بی‌معنی)')
    
    return {'score': max(score, 0.0), 'issues': issues}


def claim_fit(claim: str, cand: str, head: str = '') -> dict:
    """
    بررسی دقیق تطابق ادعا با یک گزارش خبری.
    
    تحلیل coverage کلمات، تطابق bigram، کشف تردید و تغییرات کلیدی.
    
    Args:
        claim: ادعای اصلی (عنوان یا جمله کلیدی)
        cand: متن کاندید (عنوان + خلاصه خبر)
        head: عنوان خبر کاندید (برای کشف تغییرات)
    
    Returns:
        dict با کلیدهای cov, bi, hedge, ok, missing, broken
    """
    # توکنیزه و ریشه‌یابی ادعا
    ct = [stem(w) for w in tokens(norm(claim)) 
          if len(w) > 2 and w not in STOP and not w.isdigit()]
    if not ct:
        return {'cov': 0.0, 'bi': 0.0, 'hedge': False, 'ok': False, 'missing': []}
    
    # کلمات کاندید
    cs = {stem(w) for w in tokens(norm(cand))}
    
    # کلمات گم‌شده (موجود در ادعا ولی نه در کاندید)
    miss = [w for w in dict.fromkeys(ct) if w not in cs]
    cov = 1 - len(miss) / len(set(ct))
    
    # تطابق bigram (توالی دو کلمه)
    cb = {(a, b) for a, b in zip(ct, ct[1:])}
    cl = [stem(w) for w in tokens(norm(cand)) 
          if len(w) > 2 and w not in STOP and not w.isdigit()]
    rb = {(a, b) for a, b in zip(cl, cl[1:])}
    bi = len(cb & rb) / len(cb) if cb else 1.0
    
    # کشف لحن تردید
    hedge = any(h in cand for h in HEDGE) and not any(h in claim for h in HEDGE)
    
    # بررسی تطابق با عنوان (در صورت وجود)
    if head:
        ht = [stem(w) for w in tokens(norm(head)) 
              if len(w) > 2 and w not in STOP and not w.isdigit()]
        hb = set(zip(ht, ht[1:]))
        bi = min(bi, len(cb & hb) / len(cb)) if cb else bi
    
    # کلمات حساس (اعداد و واحدها)
    NUMW = {'میلیون', 'میلیارد', 'هزار', 'درصد', 'صد', 'نفر', 'برابر', 'دوم', 'سوم', 'اول'}
    
    # آستانه‌های تطابق
    allowed_missing = 1 if len(set(ct)) >= 6 else 0
    bi_threshold = config.CLAIM_BIGRAM_STRICT if len(set(ct)) <= 4 else config.CLAIM_BIGRAM_NORMAL
    
    # تصمیم نهایی: آیا تطابق قابل قبول است؟
    ok = (
        len(miss) <= allowed_missing and
        not any(m in NUMW for m in miss) and
        bi >= bi_threshold and
        not hedge
    )
    
    return {
        'cov': cov,
        'bi': bi,
        'hedge': hedge,
        'ok': ok,
        'missing': miss,
        'broken': []
    }


def domain_of(u: str) -> str:
    """استخراج دامنه از URL."""
    u = u if '//' in u else '//' + u
    return urllib.parse.urlparse(u).netloc.lower().removeprefix('www.')


def trust_of(dom: str) -> float | None:
    """دریافت امتیاز اعتبار دامنه از دیکشنری TRUSTED."""
    for d, v in TRUSTED.items():
        d = d.strip()
        if dom == d or dom.endswith('.' + d):
            return v
    return None


def domain_risk(dom: str) -> list[str]:
    """
    بررسی نشانه‌های خطر در دامنه منبع.
    
    کشف punycode، پسوندهای پرریسک، ساختار غیرعادی و شباهت به دامنه‌های معتبر.
    """
    out = []
    if not dom:
        return out
    
    # Punycode (احتمال جعل هویت)
    if 'xn--' in dom:
        out.append('نشانی منبع از نوع punycode (احتمال جعل هویت دامنه) است')
    
    # ساختار غیرعادی
    if dom.count('-') >= 3 or len(dom) > 40:
        out.append('ساختار نشانی منبع غیرعادی است')
    
    # پسوندهای پرریسک
    risky_tlds = {'xyz', 'top', 'click', 'buzz', 'icu', 'tk', 'ml', 'ga', 'cf', 'gq', 'work', 'rest'}
    if dom.rsplit('.', 1)[-1] in risky_tlds:
        out.append('پسوند دامنه منبع پرریسک است')
    
    # شباهت به دامنه‌های معتبر (typosquatting)
    base = dom.split('.')[0]
    if trust_of(dom) is None:
        for t in TRUSTED:
            tb = t.split('.')[0]
            if len(tb) >= 5 and base != tb and _lev(base, tb) <= 2:
                out.append(f'نشانی منبع شبیه {t} است ولی همان نیست (احتمال جعل)')
                break
    
    return out


def _lev(a: str, b: str) -> int:
    """محاسبه فاصله Levenshtein (ویرایش) بین دو رشته."""
    p = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        c = [i]
        for j, cb in enumerate(b, 1):
            c.append(min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (ca != cb)))
        p = c
    return p[-1]


def _domain_is_tasnim(dom: str | None) -> bool:
    """بررسی تعلق دامنه به خبرگزاری تسنیم."""
    return bool(dom) and (dom == 'tasnimnews.ir' or dom.endswith('.tasnimnews.ir'))


def clean_title(t: str) -> str:
    """
    پاکسازی عنوان خبر از نام رسانه و متن اضافی.
    
    حذف بخش‌های انتهایی کوتاه که معمولاً نام رسانه است.
    """
    t = (t or '').strip()
    parts = re.split(r'\s+[-–|•»]\s+', t)
    while len(parts) > 1 and len(parts[-1].split()) <= 5:
        parts.pop()
    return ' '.join(parts)


def _words(t: str) -> list[str]:
    """
    توکنیزاسیون دقیق برای مقایسه عنوان‌ها.
    
    حفظ «می» + فعل به عنوان یک توکن واحد.
    """
    t = (t or '').translate(str.maketrans('يك۰۱۲۳۴۵۶۷۸۹', 'یک0123456789'))
    t = re.sub(r'[\u064B-\u065F\u0670\u200c\u200f]', '', t)
    t = re.sub(r'[\s،؛؟!.:,\"«»()\-–_/]+', ' ', t)
    
    out, i = [], 0
    ws = tokens(t)
    while i < len(ws):
        if ws[i] in ('می', 'نمی') and i + 1 < len(ws):
            out.append(ws[i] + ws[i + 1])
            i += 2
        else:
            out.append(ws[i])
            i += 1
    return out


def _same_words(a: str, b: str) -> bool:
    """بررسی تطابق دقیق توکن‌های دو عنوان."""
    wa, wb = _words(a), _words(b)
    return bool(wa) and wa == wb


def altered_variant(title: str, cand_title: str) -> dict | None:
    """
    کشف تغییر کلمات کلیدی در عنوان.
    
    استفاده از SequenceMatcher برای یافتن تفاوت‌های جزئی که معنا را تغییر می‌دهند.
    
    Returns:
        dict حاوی changes یا None در صورت عدم تطابق
    """
    import difflib
    
    a, b = _words(title), _words(clean_title(cand_title))
    if not a or not b or a == b:
        return None
    
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if sm.ratio() < config.ALTERED_RATIO:
        return None
    
    changes = []
    neg = {'نمی', 'نه', 'هیچ', 'عدم', 'بدون', 'ن'}
    
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            continue
        
        ours, theirs = a[i1:i2], b[j1:j2]
        
        # نادیده گرفتن تغییرات صرفاً در کلمات ربط (غیر از نفی)
        if all(w in STOP and w not in neg for w in ours + theirs):
            continue
        
        changes.append({'yours': ' '.join(ours), 'site': ' '.join(theirs)})
    
    return {'changes': changes} if changes else None


class _Text(HTMLParser):
    """پارسر HTML برای استخراج متن و عنوان صفحه."""
    
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []
        self.title = ''
        self._t = False
    
    def handle_starttag(self, tag, attrs):
        self.skip += tag in ('script', 'style', 'noscript')
        self._t = tag == 'title'
    
    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript') and self.skip > 0:
            self.skip -= 1
        self._t = False
    
    def handle_data(self, d):
        if self._t:
            self.title += d
        elif not self.skip:
            self.parts.append(d)


def _get(url: str, timeout=9) -> bytes:
    """دریافت محتوای URL با timeout."""
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(1500000)  # محدودیت 1.5 مگابایت


def _decode(b: bytes) -> str:
    """تلاش برای decode با چند encoding رایج."""
    for enc in ('utf-8', 'cp1256'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode('utf-8', 'ignore')


def fetch_page(url: str) -> tuple[str, str]:
    """
    دانلود و پارس صفحه وب.
    
    Returns:
        (title, body_text)
    """
    p = _Text()
    p.feed(_decode(_get(url)))
    return p.title.strip(), ' '.join(p.parts)


def _age_days(d: str | None) -> int | None:
    """محاسبه سن خبر به روز از تاریخ pubDate."""
    try:
        dt = parsedate_to_datetime(d)
        return (datetime.now(timezone.utc) - dt).days
    except Exception:
        return None


def _bing(q: str) -> list[dict]:
    """جستجوی خبر در Bing News RSS."""
    url = 'https://www.bing.com/news/search?' + urllib.parse.urlencode({
        'q': q, 'format': 'rss', 'setlang': 'fa', 'cc': 'IR'
    })
    root = ET.fromstring(_get(url))
    
    out = []
    for it in root.iter('item'):
        link = it.findtext('link') or ''
        # استخراج URL واقعی از لینک redirect بینگ
        real = urllib.parse.parse_qs(urllib.parse.urlparse(link).query).get('url', [link])[0]
        out.append({
            'title': it.findtext('title') or '',
            'desc': it.findtext('description') or '',
            'link': real,
            'domain': domain_of(real),
            'date': it.findtext('pubDate'),
            'engine': 'bing'
        })
    return out


def _google(q: str) -> list[dict]:
    """جستجوی خبر در Google News RSS."""
    url = 'https://news.google.com/rss/search?' + urllib.parse.urlencode({
        'q': q, 'hl': 'fa', 'gl': 'IR', 'ceid': 'IR:fa'
    })
    root = ET.fromstring(_get(url))
    
    out = []
    for it in root.iter('item'):
        src = it.find('source')
        dom = domain_of(src.get('url')) if src is not None and src.get('url') else ''
        out.append({
            'title': it.findtext('title') or '',
            'desc': '',
            'link': it.findtext('link') or '',
            'domain': dom,
            'date': it.findtext('pubDate'),
            'engine': 'google'
        })
    return out


def multi_search(queries: list[str]) -> list[dict]:
    """
    جستجوی موازی در چند موتور جستجو.
    
    Args:
        queries: لیست عبارات جستجو
    
    Returns:
        لیست نتایج (بدون تکرار)
    """
    jobs = [(f, q) for q in queries for f in (_bing, _google)]
    
    def run(j):
        try:
            return j[0](j[1])
        except Exception:
            return None
    
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(run, jobs))
    
    if all(r is None for r in res):
        raise ConnectionError('no search engine reachable')
    
    # حذف تکرار بر اساس عنوان
    seen, out = set(), []
    for r in res:
        for x in r or []:
            k = norm(x['title'])[:60]
            if k not in seen:
                seen.add(k)
                out.append(x)
    return out


def check_source_page(url: str, title: str, text: str) -> dict:
    """
    بررسی تطابق خبر با صفحه منبع.
    
    دانلود صفحه و محاسبه شباهت عنوان و بدنه متن.
    """
    try:
        ptitle, page = fetch_page(url)
    except Exception as e:
        return {
            'status': 'unreachable',
            'detail': f'باز کردن صفحه منبع ممکن نشد ({type(e).__name__})'
        }
    
    # شباهت عنوان
    m_title = similarity(title, ptitle + ' ' + page) if title else 0
    
    # شباهت بدنه (30 کلمه کلیدی اول)
    body = ' '.join(sorted(keywords(text), key=len, reverse=True)[:30])
    pk, bk = kw_stem(page), kw_stem(body)
    m_body = len(pk & bk) / len(bk) if bk else 0
    
    best = max(m_title, m_body)
    return {
        'status': 'ok',
        'match': best,
        'detail': f'تطابق محتوای خبر با صفحه منبع: {best:.0%}'
    }


def corroborate(title: str, text: str, source: str | None) -> dict:
    """
    راستی‌آزمایی جامع خبر از طریق جستجوی آنلاین.
    
    مراحل:
    1. جستجوی خبرهای مشابه در موتورهای جستجو
    2. بررسی صفحه منبع (در صورت وجود URL)
    3. تحلیل تطابق و کشف تکذیبیه/تناقض
    4. محاسبه امتیاز پشتیبانی (support)
    
    Args:
        title: عنوان خبر
        text: متن خبر
        source: URL منبع (اختیاری)
    
    Returns:
        dict جامع حاوی matches, support, contradictions و سایر شواهد
    """
    # مقداردهی اولیه گزارش
    ev = {
        'status': 'ok',
        'page': None,
        'matches': [],
        'debunks': [],
        'notes': [],
        'contradictions': [],
        'domains': 0,
        'trusted': 0,
        'site_hits': 0,
        'support': 0.0,
        'old': False,
        'deep': None
    }
    
    claim = (title or '') + ' ' + ' '.join((text or '').split()[:40])
    dom = domain_of(source) if source else None
    
    # بررسی صفحه منبع
    if source:
        path = urllib.parse.urlparse(source if '//' in source else '//' + source).path.strip('/')
        if path:
            ev['page'] = check_source_page(
                source if '//' in source else 'https://' + source,
                title, text
            )
    
    # ساخت کوئری‌های جستجو
    first = re.split(r'[.!؟?\n]', text or '')[0] if text else ''
    key = ' '.join(sorted(kw_stem(claim), key=len, reverse=True)[:7])
    base = title or first or key
    
    queries = [
        base,
        key,
        f'{base} تکذیب',
        f'{base} شایعه'
    ]
    
    # جستجوی هدفمند در سایت منبع
    if dom:
        queries.append(f'{base} site:{dom}')
    
    # جستجو در رسانه‌های اصلی ایران
    queries.append(base + ' ' + ' OR '.join(f'site:{d}' for d in IR_NEWS[:6]))
    queries += [f'{base} site:{d}' for d in IR_NEWS[:3]]
    
    # جستجوی ویژه در تسنیم
    queries += [
        f'{base} site:tasnimnews.ir',
        f'{base} site:tasnimnews.com',
        f'{base} خبرگزاری تسنیم',
        f'{key} site:tasnimnews.ir'
    ]
    
    queries = list(dict.fromkeys(q for q in queries if q.strip()))
    
    # انجام جستجو
    try:
        results = multi_search(queries)
    except Exception:
        ev['status'] = 'offline'
        ev['notes'].append('جست‌وجوی وب ممکن نشد؛ اتصال اینترنت را بررسی کنید.')
        return ev
    
    # محاسبه شباهت
    qnums = numbers(title + ' ' + text)
    scored = []
    for r in results:
        r['sim'] = similarity(base + ' ' + key, r['title'] + ' ' + r['desc'])
        scored.append(r)
    scored.sort(key=lambda r: r['sim'], reverse=True)
    
    # بررسی تطابق دقیق ادعا
    claim = title.strip() or re.split(r'[.!؟?\n]', text.strip())[0]
    for r in scored:
        r['fit'] = claim_fit(claim, r['title'] + ' ' + r['desc'], r['title'])
    
    # فیلتر خبرهای نزدیک و منطبق
    near = [r for r in scored if r['sim'] >= config.SIM_THRESHOLD]
    matches = [r for r in near if r['fit']['ok']][:8]
    
    # کشف تطابق دقیق عنوان
    ev['altered'], ev['exact'] = [], []
    if title:
        for r in scored:
            if not r.get('title') or not r['domain']:
                continue
            ct = clean_title(r['title'])
            if _same_words(title, ct):
                ev['exact'].append(r)
        
        # کشف تغییر کلمات کلیدی
        if not ev['exact']:
            for r in scored:
                if not r.get('title') or not r['domain']:
                    continue
                v = altered_variant(title, r['title'])
                if v:
                    ev['altered'].append({
                        'domain': r['domain'],
                        'title': clean_title(r['title']),
                        **v
                    })
    
    # کشف تطابق دقیق با تسنیم
    ev['tasnim_exact'] = [
        r for r in ev['exact']
        if _domain_is_tasnim(r['domain']) and 
        (not text or not r.get('desc') or _same_words(text[:200], r['desc']))
    ]
    
    ev['related_only'] = [r for r in near if not r['fit']['ok']][:5]
    ev['matches'] = matches
    
    # آمار دامنه‌ها
    doms = {r['domain'] for r in matches if r['domain']}
    ev['domains'] = len(doms)
    tr = [trust_of(d) for d in doms if trust_of(d)]
    ev['trusted'] = len(tr)
    
    # تعداد گزارش‌ها در سایت منبع
    if dom:
        ev['site_hits'] = sum(
            1 for r in matches if r['domain'] and 
            (r['domain'] == dom or r['domain'].endswith('.' + dom))
        )
    
    # جستجوی تکذیبیه
    own = norm(title + ' ' + text)
    for r in [] if ev['exact'] else scored:
        if r['sim'] >= 0.45:
            blob = r['title']
            if any(d in blob for d in DEBUNK) and not any(d in own for d in DEBUNK):
                ev['debunks'].append(r)
    
    # کشف تناقض در اعداد
    for r in matches[:5]:
        rn = numbers(r['title'] + ' ' + r['desc'])
        if qnums and rn and not (qnums & rn) and len(qnums) >= 1:
            ev['contradictions'].append(
                f"عدد/تاریخ در خبر ({'، '.join(sorted(qnums)[:3])}) "
                f"با گزارش {r['domain'] or 'رسانه'} "
                f"({'، '.join(sorted(rn)[:3])}) نمی‌خواند"
            )
            break
    
    # بررسی قدیمی بودن خبرها
    ages = [a for a in (_age_days(r['date']) for r in matches) if a is not None]
    if ages and min(ages) > config.OLD_NEWS_DAYS:
        ev['old'] = True
    
    # تطابق عمیق با متن کامل (برای 2 خبر اول)
    deep = []
    for r in matches[:2]:
        if r['link'].startswith('http') and 'news.google.com' not in r['link']:
            try:
                _, page = fetch_page(r['link'])
                body = ' '.join(sorted(keywords(text or title), key=len, reverse=True)[:30])
                bk = kw_stem(body)
                deep.append(len(bk & kw_stem(page)) / len(bk) if bk else 0)
            except Exception:
                pass
    if deep:
        ev['deep'] = max(deep)
    
    # محاسبه امتیاز پشتیبانی نهایی
    top = matches[0]['sim'] if matches else 0
    sup = (
        0.45 * min(1, top / 0.8) +
        0.3 * min(1, len(doms) / 3) +
        0.25 * (max(tr) if tr else 0)
    )
    if ev['deep'] is not None:
        sup = 0.8 * sup + 0.2 * min(1, ev['deep'] / 0.6)
    
    ev['support'] = sup
    return ev
