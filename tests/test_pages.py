import pytest
from streamlit.testing.v1 import AppTest
from src.data.store import OUT
@pytest.mark.skipif(not (OUT/'market.parquet').exists(),reason='Run update first')
@pytest.mark.parametrize('page',['overview','history','cds','warning','quant','tech','sources'])
def test_view(page):
    app=AppTest.from_file('app.py',default_timeout=30).run()
    if page!='overview':app.switch_page('pages/'+page+'.py').run()
    assert not app.exception
    assert app.title
