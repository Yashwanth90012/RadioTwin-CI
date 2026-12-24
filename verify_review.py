"""Check the actual Streamlit decision states and independent evidence validators."""
from streamlit.testing.v1 import AppTest
from release_evidence import calibration,policy

calibration()
policy()
app = AppTest.from_file("dashboard.py",default_timeout=60).run()
app.sidebar.radio[0].set_value("Operator review").run()
for split in ("new_sites","future"):
    app.sidebar.radio[1].set_value(split).run()
    assert not app.exception and len(app.error)==1 and app.error[0].value.startswith("REJECT")
    assert len(app.metric)==4
    assert bool(app.warning)==(split=="new_sites")
    print(split,[v.value for v in app.metric])
