import pytest
from src import config
from src.predict import predict_news
pytestmark = pytest.mark.skipif(not config.MODEL_PATH.exists(), reason='ابتدا python -m src.train')

def test_empty():
    assert predict_news('') is not None

def test_label_and_prob():
    r = predict_news('یک متن آزمایشی')
    assert r['label'] in ['fake', 'real']
    assert 0 <= r['fake_probability'] <= 1

def test_tasnim_source_accepted():
    from src.predict import predict_news
    r = predict_news('خبر آزمایشی', '', 'https://www.tasnimnews.ir/fa/news/1', online=False)
    assert r['label'] == 'real' and r['credibility_score'] >= 85
