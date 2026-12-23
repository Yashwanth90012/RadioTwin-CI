"""Exercise the real entry point. Also usable without local artifacts in CI."""
from pathlib import Path
import csv
import json
from streamlit.testing.v1 import AppTest

app = AppTest.from_file("dashboard.py", default_timeout=60).run()


def clean():
    assert not app.exception,app.exception
    assert not app.error,[v.value for v in app.error]


clean()
root_dir = Path("demo-output" if Path("demo-output").is_dir() else "runs")
if not (root_dir/"dev/manifest.json").exists():
    assert app.info
    print("Empty workspace handled")
else:
    for name,page in [("dev","Overview"),("dev","Benchmarks"),("candidate","Regression Gate"),("repeat","Regression Gate"),
                      ("final","Regression Gate"),("final","Benchmarks"),("dev","Digital Twin")]:
        if not (root_dir/name/"manifest.json").exists():
            continue
        app.sidebar.selectbox[0].select(name).run()
        app.sidebar.radio[0].set_value(page).run()
        clean()
        print(name,page,[v.value for v in app.metric])
        root = root_dir/name
        if page=="Regression Gate":
            if (root/"checks.csv").exists():
                with (root/"checks.csv").open() as handle:
                    flags = [r["passed"]=="True" for r in csv.DictReader(handle)]
                assert [v.value for v in app.metric]==["PASS" if all(flags) else "FAIL",
                          str(len(flags)),str(sum(flags)),str(flags.count(False))]
            else:
                assert app.info and not app.metric
        if page in ("Benchmarks","Overview"):
            rows = json.loads((root/"metrics.json").read_text())
            rows = [r for r in rows if r["scenario"]==app.sidebar.selectbox[1].value
                    and r["load"]==app.sidebar.radio[1].value and r["pattern"]==app.sidebar.radio[2].value]
            table = next(d.value for d in app.dataframe if "Handovers" in d.value.columns)
            for r in rows:
                displayed = table.loc[r["policy"]]
                assert displayed["Missing"]==r["missing"] and displayed["Low SINR"]==r["low"]
                assert displayed["Handovers"]==r["handovers"]
                assert abs(displayed["P5 SINR (dB)"]-r["p05_db"])<1e-10
    for view in ["Association","Overhead hit","Strongest RSS"]:
        app.main.selectbox[1].select(view).run()
        app.sidebar.radio[2].set_value("columns").run()
        app.sidebar.toggle[0].set_value(True).run()
        app.main.toggle[0].set_value(True).run()
        clean()
