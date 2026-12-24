"""Run ChangeGuard through the Streamlit application, using saved benchmark inputs."""
from streamlit.testing.v1 import AppTest

app = AppTest.from_file("dashboard.py",default_timeout=45).run()
app.sidebar.radio[0].set_value("ChangeGuard").run()
for controller in ["guarded","fixed"]:
    for evidence in ["Reduced failure","Original failure","Benchmark panel"]:
        app.sidebar.radio[1].set_value(controller).run()
        app.sidebar.radio[2].set_value(evidence).run()
        assert not app.exception,app.exception
        assert not app.error,[e.value for e in app.error]
        assert len(app.metric)==4
        print(controller,evidence,[m.value for m in app.metric])
        if evidence=="Reduced failure":
            app.main.button[0].click().run()
            assert app.session_state.guard_play
            app.main.button[0].click().run()
            assert not app.session_state.guard_play
