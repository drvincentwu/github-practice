"""Officer synthetic-only integration checks; no investment or live-trading data."""
import json, math, os, pathlib, subprocess, sys, tempfile
P=pathlib.Path
ROOT=P("/opt/trading")
COMMIT="a3c9f7fc7d24713aa39b50c235d975105b8990b7"
SCRIPTS={"position":"position-sizer/scripts/position_sizer.py","exposure":"exposure-coach/scripts/calculate_exposure.py","backtest":"backtest-expert/scripts/evaluate_backtest.py"}
results={}
def invoke(kind, label, args, work, invalid=False):
    out=work/label
    out.mkdir()
    p=subprocess.run([sys.executable,"-B",str(ROOT/SCRIPTS[kind]),*args,"--output-dir",str(out)],capture_output=True,text=True,timeout=20)
    files=list(out.glob("*.json"))
    if invalid:
        assert p.returncode!=0 and not files, (label,p.returncode)
        return {"rejected":True}
    assert p.returncode==0, (label,p.returncode,p.stderr[:500])
    assert len(files)==1 and files[0].is_file() and not files[0].is_symlink()
    return json.loads(files[0].read_text())
def position(work):
    base=["--account-size","100000","--entry","100","--risk-pct","1"]
    a=invoke("position","position_base",base+["--stop","90"],work)
    b=invoke("position","position_cap",base+["--stop","90","--max-position-pct","5"],work)
    c=invoke("position","position_invalid",base+["--stop","100"],work,True)
    assert a["final_recommended_shares"]==100 and math.isclose(a["final_risk_dollars"],1000)
    assert b["final_recommended_shares"]==50 and math.isclose(b["final_risk_dollars"],500)
    return {"uncapped_shares":a["final_recommended_shares"],"uncapped_risk":a["final_risk_dollars"],"capped_shares":b["final_recommended_shares"],"capped_risk":b["final_risk_dollars"],"invalid_rejected":c["rejected"]}
def exposure(work):
    def scenario(label,scores):
        args=[]
        for name,value in scores.items():
            key={"breadth":"breadth_score","uptrend":"uptrend_score","regime":"regime_score","top-risk":"top_risk_score"}[name]
            p=work/f"{label}_{name}.json"
            p.write_text(json.dumps({key:value}))
            args += ["--"+name,str(p)]
        return invoke("exposure",label,args+["--json-only"],work)
    bull=scenario("bull",{"breadth":90,"uptrend":90,"regime":90,"top-risk":90})
    bear=scenario("bear",{"breadth":10,"uptrend":10,"regime":10,"top-risk":10})
    missing=scenario("missing",{})
    assert bull["exposure_ceiling_pct"]>bear["exposure_ceiling_pct"]
    assert bull["recommendation"]=="NEW_ENTRY_ALLOWED" and bear["recommendation"]=="CASH_PRIORITY"
    assert missing["confidence"]=="LOW" and missing["recommendation"]!="NEW_ENTRY_ALLOWED"
    assert {"breadth","regime","top_risk"}.issubset(missing["inputs_missing"])
    return {k:{x:v[x] for x in ("exposure_ceiling_pct","recommendation","confidence","inputs_missing")} for k,v in [("bull",bull),("bear",bear),("missing",missing)]}
def backtest(work):
    def scenario(label,n=200,win=60,avg_win=2,avg_loss=1,dd=15,years=6,slip=True):
        args=["--total-trades",str(n),"--win-rate",str(win),"--avg-win-pct",str(avg_win),"--avg-loss-pct",str(avg_loss),"--max-drawdown-pct",str(dd),"--years-tested",str(years),"--num-parameters","2"]
        if slip: args.append("--slippage-tested")
        return invoke("backtest",label,args,work)
    cases={"positive":scenario("positive"),"loss":scenario("loss",win=30,avg_win=1,avg_loss=2),"drawdown":scenario("drawdown",dd=55),"missing_costs":scenario("missing_costs",slip=False),"small_sample":scenario("small_sample",n=10),"too_good":scenario("too_good",win=95,dd=2)}
    expected={"loss":("REJECT","negative_expectancy"),"drawdown":("REJECT","excessive_drawdown"),"missing_costs":("VALIDATION_REQUIRED","no_slippage_test"),"small_sample":("NOT_EVALUABLE","small_sample"),"too_good":("VALIDATION_REQUIRED","too_good")}
    assert cases["positive"]["expectancy"]>0 and not cases["positive"]["blocking_reasons"]
    assert cases["loss"]["expectancy"]<0
    for k,(decision,reason) in expected.items():
        assert cases[k]["decision"]==decision and reason in cases[k]["blocking_reasons"],(k,cases[k]["decision"],cases[k]["blocking_reasons"])
    return {k:{x:v[x] for x in ("decision","blocking_reasons","expectancy","quality_score")} for k,v in cases.items()}
assert os.getuid()!=0
assert set(os.listdir("/sys/class/net"))=={"lo"}, "network isolation failed"
for kind,fn in [("position",position),("exposure",exposure),("backtest",backtest)]:
    try:
        with tempfile.TemporaryDirectory() as d:
            results[kind]={"status":"PASS","details":fn(P(d))}
    except Exception as exc:
        results[kind]={"status":"FAIL","error":str(exc)[:500]}
    print(kind,results[kind]["status"],flush=True)
report={"commit":COMMIT,"synthetic_only":True,"uid":os.getuid(),"network_interfaces":os.listdir("/sys/class/net"),"python":sys.version.split()[0],"results":results}
P("/output/verification.json").write_text(json.dumps(report,indent=2,allow_nan=False))
sys.exit(0 if all(x["status"]=="PASS" for x in results.values()) else 1)
