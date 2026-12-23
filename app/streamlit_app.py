import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import streamlit as st
from src.predict import predict_news
st.markdown('<style>body,.stApp{direction:rtl;text-align:right}</style>', unsafe_allow_html=True)
st.title('Fake News Detector')
title = st.text_input('عنوان خبر')
text = st.text_area('متن خبر', height=200)
source = st.text_input('URL یا دامنه منبع (اختیاری)')
if st.button('تحلیل خبر'):
    if not (title or text).strip():
        st.warning('لطفاً عنوان یا متن را وارد کنید.')
    else:
        r = predict_news(title, text, source or None)
        st.subheader('برچسب: ' + ('جعلی' if r['label'] == 'fake' else 'معتبر'))
        st.metric('امتیاز اعتبار', f"{r['credibility_score']}/100", r['level'])
        st.write(f"احتمال جعلی: {r['fake_probability']:.2%} | احتمال معتبر: {r['real_probability']:.2%}")
        st.write('**خبرهای مشابه یافت\u200cشده:** ' + r['similar_verdict'])
        if r['similar_news']:
            [st.write('- ' + x) for x in r['similar_news']]
        if r['reasons']:
            st.write('**دلایل/نشانه\u200cها:**')
            [st.write('- ' + x) for x in r['reasons']]
        if r['influential_words']:
            st.write('**کلمات مؤثر:** ' + '، '.join(r['influential_words']))
        st.info(r['disclaimer'] + ' لطفاً منابع معتبر را بررسی کنید.')
