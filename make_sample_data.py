import random, pandas as pd
random.seed(0)
topics = ['قیمت بنزین', 'مدارس', 'بورس', 'هواشناسی', 'مترو', 'دانشگاه', 'واکسن', 'نرخ ارز', 'سد', 'فوتبال']
real_t = ['{t}: وزارتخانه مربوط امروز در نشست خبری جزئیات جدید را اعلام کرد', 'بر اساس گزارش رسمی، تغییرات {t} از ابتدای هفته آینده اجرایی می\u200cشود']
real_b = ['سخنگوی دستگاه مربوطه در گفت\u200cوگو با خبرگزاری رسمی گفت این تصمیم پس از بررسی\u200cهای کارشناسی و با هماهنگی نهادهای ذی\u200cربط اتخاذ شده است و آمار منتشرشده 12 درصد تغییر را نشان می\u200cدهد. جزئیات بیشتر در گزارش رسمی آمده است.']
fake_t = ['فوری!!! افشاگری شوکه\u200cکننده درباره {t}', 'باورنکردنی: حقیقت وحشتناک {t} که پنهان کردند!']
fake_b = ['منابع آگاه می\u200cگویند حتما اتفاق بزرگی در راه است و صددرصد همه چیز عوض می\u200cشود! قبل از حذف شدن این خبر را برای همه بفرستید!!! مسئولان بدون شک پنهان\u200cکاری می\u200cکنند.']
rows = []
for i in range(300):
    t = random.choice(topics)
    rows.append((random.choice(real_t).format(t=t), random.choice(real_b) + f' مورد {i % 7} {t}', 'irna.ir', 'real'))
    rows.append((random.choice(fake_t).format(t=t), random.choice(fake_b) + f' مورد {i % 5} {t}', 'unknown-site.com', 'fake'))
random.shuffle(rows)
df = pd.DataFrame(rows, columns=['title', 'text', 'source', 'label'])
df.insert(0, 'id', range(len(df)))
df.to_csv('data/raw/news.csv', index=False)
