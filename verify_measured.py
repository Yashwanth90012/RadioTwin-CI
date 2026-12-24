from streamlit.testing.v1 import AppTest
from measured.source import ROOT
if not (ROOT/"study"/"manifest.json").exists():
    raise RuntimeError("Build the measured study first")
app = AppTest.from_file("dashboard.py",default_timeout=45).run()
app.sidebar.radio[0].set_value("Measured traces").run()
for kind in ("energy","mobility"):
    app.sidebar.radio[1].set_value(kind).run()
    assert not app.exception and not app.error,(app.exception,app.error)
    assert len(app.metric)==4
    app.slider[0].set_value(8).run()
    assert not app.exception and app.dataframe[0].value.shape[0]==1
    print(kind,[m.value for m in app.metric])
