from src.preprocessing import normalize_persian_text

def test_persian_normalization():
    assert 'ک' in normalize_persian_text('كلمات عربي')
    assert 'ي' not in normalize_persian_text('عربي')

def test_none_and_url():
    assert normalize_persian_text(None) == ''
    assert 'http' not in normalize_persian_text('سلام http://a.com دنیا')
