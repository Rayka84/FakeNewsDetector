"""تنظیمات و ثوابت پروژه تشخیص خبر جعلی."""
from pathlib import Path
import sys

# مسیرهای پروژه
ROOT = Path(__file__).resolve().parent.parent
RAW_DATA = ROOT / 'data/raw/news.csv'
PROCESSED_DATA = ROOT / 'data/processed/news.csv'

# در حالت build شده (PyInstaller) مسیر موقت را استفاده کن
ROOT = Path(getattr(sys, '_MEIPASS', ROOT))
MODEL_PATH = ROOT / 'models/fake_news_model.pkl'
FIG_DIR = ROOT / 'reports/figures'
REPORT_PATH = ROOT / 'reports/metrics.md'
SOURCE_SCORES_PATH = ROOT / 'data/external/source_scores.csv'

# پارامترهای آموزش
RANDOM_STATE = 42
LABELS = ['fake', 'real']

# وزن‌های ترکیب امتیازها در predict_news
# این وزن‌ها تجربی هستند و بر اساس آزمون دستی تنظیم شده‌اند
SCORE_WEIGHTS = {
    'ml': 0.1,        # وزن مدل یادگیری ماشین
    'language': 0.2,  # وزن انسجام زبانی و املا
    'web': 0.55,      # وزن بررسی وب و منابع مشابه (بیشترین تأثیر)
    'source': 0.15    # وزن اعتبار دامنه منبع
}

# آستانه‌های تصمیم‌گیری
FAKE_THRESHOLD = 50  # امتیاز زیر این عدد = جعلی
LOW_CREDIBILITY = 40
MEDIUM_CREDIBILITY = 65

# حداکثر امتیاز در شرایط مختلف (کاهش سقف امتیاز در صورت نشانه‌های مشکوک)
CAP_NO_ONLINE = 69      # حداکثر امتیاز وقتی جست‌وجوی آنلاین انجام نشده
CAP_NO_SOURCE = 50      # وقتی منبع خطرناک است
CAP_RISKY_DOMAIN = 50
CAP_NOT_IN_SOURCE = 35  # وقتی خبر در سایت منبع پیدا نشد
CAP_LOW_COHERENCE = 30  # وقتی انسجام متن پایین است
CAP_NO_MATCH = 45       # وقتی هیچ خبر مشابهی پیدا نشد
CAP_CONTRADICTION = 40  # وقتی اعداد با گزارش‌های دیگر نمی‌خواند
CAP_DEBUNK = 15         # وقتی تکذیبیه یافت شد

# حداقل امتیاز وقتی شواهد قوی وجود دارد
MIN_STRONG_EVIDENCE = 60

# آستانه‌های بررسی وب
WEB_STRONG_DOMAINS = 3    # حداقل تعداد دامنه برای شاهد قوی
WEB_STRONG_TRUSTED = 1    # حداقل تعداد منبع معتبر
WEB_STRONG_SUPPORT = 0.6  # حداقل میزان پشتیبانی

# آستانه‌های similarity و claim_fit
SIM_THRESHOLD = 0.5           # حداقل شباهت برای خبر مرتبط
ALTERED_RATIO = 0.75          # حداقل نسبت تشابه برای کشف تغییر کلمات کلیدی
CLAIM_BIGRAM_STRICT = 0.99    # آستانه bigram برای ادعاهای کوتاه
CLAIM_BIGRAM_NORMAL = 0.6     # آستانه bigram برای ادعاهای بلند
CLAIM_MIN_COVERAGE = 0.6      # حداقل پوشش کلمات برای تطابق

# تعریف سن خبر کهنه (روز)
OLD_NEWS_DAYS = 120
