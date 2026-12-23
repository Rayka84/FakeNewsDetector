# سامانه طبقه‌بندی و ارزیابی اعتبار اخبار فارسی
نصب: `pip install -r requirements.txt`
1. داده واقعی را در `data/raw/news.csv` بگذارید (ستون‌ها: id,title,text,source,date,label). فایل فعلی **دمو و ساختگی** است (`make_sample_data.py`) و دقت ۱۰۰٪ آن بی‌معنی است.
2. آموزش و ارزیابی: `python -m src.train` (خروجی: `reports/metrics.md`، ماتریس‌ها در `reports/figures`، خطاها در `reports/errors_*.csv`)
3. رابط: `streamlit run app/streamlit_app.py` ؛ API: `uvicorn app.api:app --reload`
4. تست: `pytest`

خروجی تخمین احتمالی است، نه تعیین قطعی حقیقت. گام بعد: Transformer فارسی (notebooks/04) و بازیابی شواهد.

## آموزش نصب‌
1. اجرای `installer.bat` 
2. خروجی: `dist\FakeNewsDetector.exe
