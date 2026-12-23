"""
ماژول پیش‌بینی و تحلیل اخبار.

ترکیب امتیازات از مدل یادگیری ماشین، بررسی زبانی، راستی‌آزمایی وب و اعتبار منبع.
"""
import csv
from urllib.parse import urlparse
import joblib
from . import config
from .explain import rule_reasons, top_words
from .preprocessing import combine_title_text
from .verify import _domain_is_tasnim, coherence_check, corroborate, domain_of, domain_risk

_model = None
TASNIM = ('tasnimnews.ir', 'tasnimnews.com')


def get_model():
    """بارگذاری تنبل مدل آموزش‌دیده از دیسک."""
    global _model
    if _model is None:
        _model = joblib.load(config.MODEL_PATH)
    return _model


def source_score(source: str | None) -> float:
    """
    امتیاز اعتبار منبع خبر را از فایل source_scores.csv برمی‌گرداند.
    
    Args:
        source: URL یا دامنه منبع
    
    Returns:
        امتیاز بین 0 تا 1 (پیش‌فرض 0.4 برای منابع ناشناس)
    """
    if not source:
        return 0.4
    dom = urlparse(source if '//' in source else '//' + source).netloc.lower().removeprefix('www.')
    try:
        with open(config.SOURCE_SCORES_PATH, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                if row['domain'] == dom:
                    return float(row['source_score'])
    except FileNotFoundError:
        pass
    return 0.4


def predict_news(title: str = '', text: str = '', source: str | None = None, online: bool = True) -> dict:
    """
    تحلیل جامع خبر و تعیین احتمال جعلی/معتبر بودن آن.
    
    Args:
        title: عنوان خبر
        text: متن خبر
        source: URL یا دامنه منبع (اختیاری)
        online: انجام راستی‌آزمایی آنلاین (پیش‌فرض True)
    
    Returns:
        دیکشنری حاوی برچسب، امتیازات، دلایل و شواهد
    """
    title, text = (title or '', text or '')
    content = combine_title_text(title, text)
    model = get_model()
    classes = list(model.classes_)
    ml_real = float(model.predict_proba([content])[0][classes.index('real')])
    
    # جمع‌آوری دلایل و نشانه‌های مشکوک
    reasons = rule_reasons(title, text, source)
    evidence = []  # توضیحات فنی برای نمایش در گزارش
    
    # بررسی انسجام زبانی
    coh = coherence_check(title, text)
    reasons += coh['issues']
    language = coh['score']
    
    # پیش‌فرض‌های راستی‌آزمایی وب
    web, web_known = (0.5, False)
    tasnim_exact = False
    ev = {}
    cap = 100.0  # سقف امتیاز (کاهش می‌یابد در صورت نشانه‌های منفی)
    similar_all = []
    n_dom = n_trusted = 0
    
    # بررسی ریسک دامنه منبع
    if source:
        for x in domain_risk(domain_of(source)):
            reasons.append(x)
            cap = min(cap, config.CAP_RISKY_DOMAIN)
    
    # راستی‌آزمایی آنلاین (جستجو در منابع خبری)
    if online and (title or text):
        ev = corroborate(title, text, source)
        if ev['status'] == 'offline':
            evidence += ev['notes']
        else:
            web_known = True
            tasnim_exact = bool(ev.get('tasnim_exact'))
            web = ev['support']
            page = ev.get('page')
            
            # بررسی محتوای صفحه منبع
            if page:
                evidence.append(page['detail'])
                if page['status'] == 'ok':
                    web = 0.6 * web + 0.4 * min(1.0, page['match'] / 0.6)
                    if page['match'] < 0.25:
                        reasons.append('محتوای خبر در صفحه منبع پیدا نشد')
                        cap = min(cap, config.CAP_NOT_IN_SOURCE)
            
            # بررسی گزارش‌های مشابه در سایت منبع
            if source:
                evidence.append(f"گزارش‌های مرتبط در سایت منبع: {ev['site_hits']}")
                if ev['site_hits'] == 0 and not (page and page.get('match', 0) >= 0.4):
                    reasons.append('خبر در سایت منبع یافت نشد')
                    web *= 0.7
            
            # جمع‌آوری آمار خبرهای مشابه
            n_dom, n_trusted = (ev['domains'], ev['trusted'])
            similar_all = [f"{m['title']} ({m['domain'] or 'منبع نامشخص'})" for m in ev['matches']]
            evidence.append(f"گزارش‌های مشابه: {len(ev['matches'])} مورد از {ev['domains']} رسانه ({ev['trusted']} رسانه شناخته‌شده)")
            
            if ev['deep'] is not None:
                evidence.append(f"تطابق متن با مقاله‌ی رسانه‌ی مرجع: {ev['deep']:.0%}")
            
            # خبرهای هم‌موضوع بدون تأیید ادعای دقیق
            if not ev['matches'] and ev.get('related_only'):
                r0 = ev['related_only'][0]
                ms = '، '.join(r0['fit']['missing'][:4])
                reasons.append('خبرهای هم‌موضوع پیدا شد اما ادعای دقیق را تأیید نمی‌کنند' + 
                             (f' (واژه‌های بدون پشتوانه: {ms})' if ms else '') + 
                             ('؛ در گزارش‌ها لحن احتمالی/شایعه دیده می‌شود' if r0['fit']['hedge'] else ''))
            
            # عدم یافتن خبر مشابه
            if not ev['matches']:
                reasons.append('هیچ رسانه‌ای این خبر را گزارش نکرده است')
                web = min(web, 0.1)
                cap = min(cap, config.CAP_NO_MATCH)
            
            # یافتن تکذیبیه
            if ev['debunks']:
                d = ev['debunks'][0]
                reasons.append('برای این ادعا تکذیبیه/شایعه‌نما یافت شد: ' + d['title'])
                cap = min(cap, config.CAP_DEBUNK)
            
            # تناقض در اعداد/اطلاعات
            for c in ev['contradictions']:
                reasons.append(c)
                cap = min(cap, config.CAP_CONTRADICTION)
            
            # خبر کهنه
            if ev['old']:
                reasons.append('گزارش‌های مشابه قدیمی‌اند؛ احتمال بازنشر خبر کهنه')
                web *= 0.8
    
    # محاسبه امتیاز ترکیبی از چهار منبع
    src = source_score(source)
    w = {
        'ml': config.SCORE_WEIGHTS['ml'],
        'lang': config.SCORE_WEIGHTS['language'],
        'web': config.SCORE_WEIGHTS['web'] if web_known else 0.0,
        'src': config.SCORE_WEIGHTS['source']
    }
    tot = sum(w.values())
    score = 100 * (w['ml'] * ml_real + w['lang'] * language + w['web'] * web + w['src'] * src) / tot
    
    # کاهش سقف در صورت انسجام پایین
    if coh['score'] < 0.5 and not coh.get('short'):
        cap = min(cap, config.CAP_LOW_COHERENCE)
    
    # محدودیت در صورت عدم بررسی آنلاین
    if not web_known:
        cap = min(cap, config.CAP_NO_ONLINE)
        evidence.append('راستی‌آزمایی آنلاین انجام نشد؛ حداکثر امتیاز محدود شد.')
    
    # افزایش امتیاز در صورت شواهد قوی (تعداد منابع زیاد و معتبر)
    strong = (
        web_known and 
        n_dom >= config.WEB_STRONG_DOMAINS and 
        n_trusted >= config.WEB_STRONG_TRUSTED and 
        web >= config.WEB_STRONG_SUPPORT
    )
    if strong:
        score = max(score, config.MIN_STRONG_EVIDENCE + min(25, 5 * (n_dom - 3) + 8 * n_trusted))
        cap = max(cap, config.MIN_STRONG_EVIDENCE) if cap >= 45 else cap
    
    score = min(score, cap)
    
    # قاعده ۱: تطابق دقیق با تسنیم (قاعده کاربر، دست نزنید)
    if tasnim_exact:
        score = 100.0
        reasons.append('دقیقاً همین خبر با همین متن در تسنیم (tasnimnews.ir) منتشر شده؛ امتیاز ۱۰۰')
    
    # کشف تغییر کلمات کلیدی
    if ev.get('altered') and not tasnim_exact and web_known:
        a0 = ev['altered'][0]
        diff = '؛ '.join((f"«{c['yours']}» در خبر شما، «{c['site']}» در {a0['domain']}" for c in a0['changes'][:3]))
        score = min(score, 10.0)
        reasons.append('خبر شبیه گزارش ' + a0['domain'] + ' است ولی کلمه‌ی کلیدی تغییر کرده: ' + diff)
    
    # قاعده ۲: منبع تسنیم یا یافتن نسخه در تسنیم (قاعده کاربر، دست نزنید)
    tasnim_src = bool(source) and domain_of(source).endswith(TASNIM)
    tasnim_hit = any((_domain_is_tasnim(r['domain']) for r in ev.get('exact', [])))
    altered = bool(ev.get('altered')) and web_known
    if (tasnim_src or tasnim_hit) and not altered:
        score = max(score, 85.0)  # امتیاز ثابت برای تسنیم (قاعده کاربر)
        reasons.append('خبر در خبرگزاری تسنیم منتشر شده و طبق تنظیمات برنامه تأیید می‌شود' if tasnim_src 
                      else 'گزارش تطبیق‌یافته از خبرگزاری تسنیم پیدا شد')
    
    # تعیین وضعیت نهایی خبرهای مشابه
    if web_known:
        if altered:
            verdict = 'خبر مشابه پیدا شد ولی کلمه‌ی کلیدی آن با گزارش رسانه‌ها فرق دارد — شاهد به نفع جعلی بودن'
        elif similar_all:
            verdict = f'{len(similar_all)} خبر مشابه از {n_dom} رسانه پیدا شد ({n_trusted} رسانه شناخته‌شده) — شاهد به نفع صحت'
        else:
            verdict = 'هیچ خبر مشابهی پیدا نشد — شاهد به نفع جعلی بودن'
    else:
        verdict = 'جست‌وجوی خبرهای مشابه انجام نشد'
    
    # تعیین سطح اعتبار و برچسب نهایی
    level = (
        'اعتبار پایین' if score < config.LOW_CREDIBILITY 
        else 'نیازمند بررسی' if score < config.MEDIUM_CREDIBILITY 
        else 'اعتبار نسبتاً بالا'
    )
    fake_p = 1 - score / 100
    
    return {
        'label': 'fake' if score < config.FAKE_THRESHOLD else 'real',
        'fake_probability': fake_p,
        'real_probability': 1 - fake_p,
        'confidence': max(fake_p, 1 - fake_p),
        'credibility_score': round(score, 1),
        'level': level,
        'reasons': reasons,
        'evidence': evidence,
        'similar_news': similar_all,
        'similar_verdict': verdict,
        'influential_words': top_words(model, content),
        'components': {
            'ml': round(ml_real, 2),
            'language': round(language, 2),
            'web': round(web, 2) if web_known else None,
            'source': src
        },
        'disclaimer': 'این خروجی تخمین احتمالی است، نه تعیین قطعی حقیقت. همیشه منابع معتبر را بررسی کنید.'
    }
