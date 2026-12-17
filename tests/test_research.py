from io import StringIO
import numpy as np
import pandas as pd
import pytest
from src.data.store import cds,load,OUT
from src.analytics.risk import indicators,regime,weighted,research,LABELS
from src.models.validate import validate

def test_momentum():
    v=indicators(pd.Series(np.arange(300.)))
    assert v.iloc[-1]['Δ252']==252
    assert v.iloc[-1].Acceleration==0
    assert v.iloc[-1].Percentile==100
    assert np.isnan(v.iloc[250].Percentile)
def test_boundaries():
    assert list(regime([25,50,75,100]))==LABELS
def test_missing_weight():
    s=weighted(pd.DataFrame({'a':[80,np.nan],'b':[np.nan,np.nan]}),{'a':6,'b':4})
    assert s[0]==80 and np.isnan(s[1])
@pytest.mark.parametrize('line',['2020-01-01,HY,15','2020-01-01,CDX_HY,-2','2020-01-01,CDX_IG,inf','2020-01-01,CDX_IG,2\n2020-01-01,CDX_IG,3'])
def test_invalid(line):
    with pytest.raises(ValueError):cds(StringIO('date,instrument,bps\n'+line))
def test_contract():
    assert cds(StringIO('date,instrument,bps\n2020-01-01,CDS_MSFT_5Y,17')).iloc[0,0]==17
@pytest.mark.skipif(not (OUT/'market.parquet').exists(),reason='Run update first')
def test_no_future():
    a,_=load()
    f,p=research(a)
    if len(f)<3000:pytest.skip('Short sample')
    cut=f.index[-300]
    old,_=research(a.loc[:cut])
    pd.testing.assert_frame_equal(f.loc[:cut],old,check_freq=False)
    o,_,_=validate(f,a)
    assert (o['Train end']<o.index).all()
    for t,row in o.iloc[::20].iterrows():
        assert row.Loss==pytest.approx(f.Nasdaq.loc[t:].iloc[1:22].min()/f.Nasdaq[t]-1)
