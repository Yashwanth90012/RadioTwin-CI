"""Exercise the real dashboard routing, verification and withholding states."""
from streamlit.testing.v1 import AppTest

app = AppTest.from_file("dashboard.py",default_timeout=45).run()
app.sidebar.radio[0].set_value("Reliability Audit").run()
for status,element in (("REJECT","error"),("PASS","success"),("INSUFFICIENT EVIDENCE","warning")):
    app.sidebar.radio[1].set_value(status).run()
    assert not app.exception,app.exception
    assert getattr(app,element)[0].value.startswith(status)
    assert bool(app.dataframe)==(element!="warning")
    print(status,app.sidebar.selectbox[-1].value)
