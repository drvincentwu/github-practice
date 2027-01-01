"""Officer synthetic smoke tests; source scripts reviewed and fixed by SHA.
No patient data, API credentials, AI agent invocation, or statistics on real data."""
import os, sys, json, tempfile, pathlib, shutil, runpy, traceback, hashlib
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from pypdf import PdfReader

ROOT=pathlib.Path('/opt/academic')
OUT=pathlib.Path('/output')
REF='1df9940dd01ac939f072b12fe28d6353b79b90f9'
rng=np.random.default_rng(1601)
n=120
null=pd.DataFrame({'gene':[f'P{i:03d}' for i in range(n)],'log2FC':np.linspace(-0.85,0.85,n),'padj':np.linspace(.10,.95,n)})
positive=null.copy()
positive.loc[:11,'log2FC']=np.r_[np.linspace(-2,-1.1,6),np.linspace(1.1,2,6)]
positive.loc[:11,'padj']=np.linspace(.001,.012,12)
fpr=np.array([0.,.1,.2,.4,.6,.8,1.])
strong=np.array([0.,.5,.7,.84,.92,.97,1.])
weak=fpr.copy()
# These are supplied synthetic ROC coordinates, not estimated predictions.
roc=pd.DataFrame({'FPR':fpr,'Null':weak,'Illustrative':strong})
# True negative example: all six proteins display only small differences.
heat=np.array([[-.06,.02,-.01,.03],[-.02,.04,-.05,.01],[.02,-.03,.04,-.02],[.01,.03,-.02,-.04],[-.05,.01,.03,.02],[.04,-.02,.01,-.03]])
stats={}
def pdf_png(prefix,expected_width=None):
    pdf=OUT/(prefix+'.pdf'); png=OUT/(prefix+'.png')
    assert pdf.is_file() and png.is_file()
    r=PdfReader(pdf); assert len(r.pages)==1
    page=r.pages[0]; width=float(page.mediabox.width)*25.4/72
    height=float(page.mediabox.height)*25.4/72
    assert 30<width<260 and 20<height<260,(width,height)
    if expected_width is not None:
        assert abs(width-expected_width)<.1,(width,expected_width)
    fonts=page['/Resources']['/Font'].get_object()
    embedded=0
    for f in fonts.values():
        v=f.get_object()
        for descendant in v.get('/DescendantFonts',[]) or [v]:
            x=descendant.get_object()
            if '/FontDescriptor' in x:
                desc=x['/FontDescriptor'].get_object()
                embedded+=any(k in desc for k in ['/FontFile','/FontFile2','/FontFile3'])
    assert embedded>0, 'No embedded font'
    with Image.open(png) as im:
        im.load();dpi=im.info.get('dpi',(0,0))
        assert min(dpi)>=299,(dpi,im.size)
        assert abs(im.width-width/25.4*300)<4,(im.width,width)
        assert im.getbbox()
        assert len(im.getcolors(maxcolors=2000000))>10
        pixels=list(im.size)
    return {'width_mm':round(width,2),'height_mm':round(height,2),'dpi':round(dpi[0]),'pixels':pixels,'embedded_font_count':embedded}

def volcano():
    source=(ROOT/'assets/figures/volcano/rnaseq_deseq2_standard.py').read_text()
    for label,data in [('null',null),('positive',positive)]:
        with tempfile.TemporaryDirectory() as tmp:
            work=pathlib.Path(tmp); data.to_csv(work/'synthetic.csv',index=False)
            # Adapt only the documented data-entry block; retain upstream plotting logic.
            start=source.index('np.random.seed(42)')
            end=source.index('# ============================================================\n# DATA PREPROCESSING',start)
            adapted=source[:start]+'df = pd.read_csv("synthetic.csv")\n\n'+source[end:]
            # Add visible test-only marker, without altering significance or data.
            adapted=adapted.replace('fig.savefig("volcano_deseq2.pdf"', 'ax.set_title("Synthetic data: '+label+'", fontsize=7)\nfig.savefig("volcano_deseq2.pdf"')
            old=os.getcwd()
            try:
                os.chdir(work)
                scope={'__name__':'__main__'}
                exec(compile(adapted,'reviewed-volcano-adapted','exec'),scope)
            finally: os.chdir(old)
            pd.testing.assert_frame_equal(scope['df'][['gene','log2FC','padj']].reset_index(drop=True),data,check_exact=False,rtol=1e-12,atol=1e-12)
            pts=np.concatenate([np.asarray(c.get_offsets()) for c in scope['ax'].collections])
            wanted=np.c_[data.log2FC,-np.log10(data.padj)]
            assert len(pts)==n
            assert np.allclose(pts[np.argsort(pts[:,0])],wanted[np.argsort(wanted[:,0])])
            sig=int((data.padj<.05).sum()); assert sig==(0 if label=='null' else 12)
            assert scope['n_up']+scope['n_dn']==sig
            for ext in ('pdf','png'): shutil.copyfile(work/f'volcano_deseq2.{ext}',OUT/f'volcano_{label}.{ext}')
            stats['volcano_'+label]={'n':n,'significant_FDR_lt_0.05':sig,'original_skill_gate_pass':10<=sig<=.8*n,'output':pdf_png('volcano_'+label)}
            plt.close('all')
    return 'Original volcano renderer, adapted CSV input: all 120 rows kept in each scenario, 0 and 12 significant features exactly.'

def roc_test():
    with tempfile.TemporaryDirectory() as tmp:
        work=pathlib.Path(tmp); (work/'data').mkdir()
        roc.to_csv(work/'data/dataset.csv',index=False)
        code=(ROOT/'assets/figures/AUROC/plot_AUROC1.py').read_text()
        code=code.replace('plt.title("Death")','plt.title("Synthetic PA biomarker ROC")')
        old=os.getcwd()
        try:
            os.chdir(work)
            mpl.rcParams.update({'pdf.fonttype':42,'svg.fonttype':'none','font.family':'Liberation Sans'})
            scope={'__name__':'__main__'}
            exec(compile(code,'reviewed-roc-adapted','exec'),scope)
            ax=plt.gca(); lines=ax.lines
            assert len(lines)==3
            for i,target in enumerate([weak,strong]):
                assert np.allclose(lines[i].get_xdata(),fpr) and np.allclose(lines[i].get_ydata(),target)
                val=float(np.trapezoid(target,fpr))
                assert f'AUC={val:.3f}' in lines[i].get_label()
            assert abs(float(np.trapezoid(weak,fpr))-.5)<1e-12
            shutil.copyfile(work/'AUROC.pdf',OUT/'roc.pdf');shutil.copyfile(work/'图1.png',OUT/'roc.png')
        finally: os.chdir(old);plt.close('all')
    stats['roc']={'n_coordinates_per_curve':len(fpr),'auc_null':float(np.trapezoid(weak,fpr)),'auc_illustrative':float(np.trapezoid(strong,fpr)),'original_null_gate_pass':bool(np.max(weak-fpr)>=.15),'original_illustrative_gate_pass':bool(np.max(strong-fpr)>=.15),'output':pdf_png('roc')}
    return 'Upstream ROC script preserved chance-level and better-than-chance curves and AUC; no observations invented.'

def multi():
    sys.path.insert(0,str(ROOT/'scripts'))
    import compose
    observed={}
    def heat_panel(ax,spec):
        im=ax.imshow(heat,cmap='RdBu_r',vmin=-.2,vmax=.2,aspect='auto')
        observed['heat']=np.asarray(im.get_array())
        ax.set_xticks(range(4),['A1','A2','B1','B2'])
        ax.set_yticks(range(6),[f'P{i+1}' for i in range(6)])
        ax.set_title('Synthetic low-variance heatmap',pad=8)
        ax.set_xlabel('Samples')
        cb=ax.figure.colorbar(im,ax=ax,shrink=.78,pad=.04);cb.set_label('Centered NPX (simulated)')
    def null_panel(ax,spec):
        p=ax.scatter(null.log2FC,-np.log10(null.padj),s=5,color='#777777',alpha=.8)
        observed['null']=np.asarray(p.get_offsets())
        ax.axhline(-np.log10(.05),color='#999999',ls='--',lw=.6)
        ax.set(xlabel='log2 fold change',ylabel='-log10(FDR)',title='Null: 0 significant')
    def roc_panel(ax,spec):
        a=ax.plot(fpr,weak,color='#777777',ls='--',label='Null 0.500')[0]
        b=ax.plot(fpr,strong,color='#2166AC',label=f'Illustrative {np.trapezoid(strong,fpr):.3f}')[0]
        observed['roc']=[np.asarray(x.get_ydata()) for x in (a,b)]
        ax.set(xlabel='FPR',ylabel='TPR',xlim=(0,1),ylim=(0,1),title='Synthetic ROC')
        ax.legend(loc='lower right',fontsize=6)
    with tempfile.TemporaryDirectory() as tmp:
        prefix=str(pathlib.Path(tmp)/'original')
        fig=compose.compose_figure([heat_panel,null_panel,roc_panel],['heatmap','volcano','roc'],fig_width_mm=183,archetype='asymmetric_mixed',output_prefix=prefix)
        assert np.array_equal(observed['heat'],heat)
        assert np.allclose(observed['null'],np.c_[null.log2FC,-np.log10(null.padj)])
        assert np.allclose(observed['roc'],[weak,strong])
        assert len(fig.axes)==4 # 3 panels plus colorbar
        original_width=float(PdfReader(prefix+'.pdf').pages[0].mediabox.width)*25.4/72
        # Upstream tight-bbox export can change page dimensions. Hold the canvas to
        # 183 mm explicitly while retaining the upstream composed figure.
        fig.canvas.draw()
        fig.set_size_inches(183/25.4,fig.get_size_inches()[1])
        with mpl.rc_context({'savefig.bbox':None,'pdf.fonttype':42}):
            fig.savefig(OUT/'multipanel.pdf',dpi=300,bbox_inches=None)
            fig.savefig(OUT/'multipanel.png',dpi=300,bbox_inches=None)
        plt.close(fig)
    stats['multipanel']={'all_heat_cells':int(heat.size),'mean_row_sd':float(np.std(heat,axis=1).mean()),'original_heatmap_gate_pass':bool(np.std(heat,axis=1).mean()>.2),'original_tight_width_mm':round(original_width,2),'output':pdf_png('multipanel',183)}
    return 'Upstream Python compose engine; custom synthetic panels; 24 heatmap cells, 120 null volcano points, two ROC series; fixed 183-mm output.'

report={'source_commit':REF,'source_signature':'unsigned','test_scope':'Python subset only; no AI agent; no R; synthetic inputs','results':{},'statistics':stats}
skill=(ROOT/'SKILL.md').read_text()
assert '(padj < 0.05).sum() ≥ 10' in skill and '(tpr - fpr).max() ≥ 0.15' in skill and 'np.std(data, axis=1).mean() > 0.2' in skill
report['original_rule_audit']='Original instruction-level thresholds confirmed; they would reject null data. Harness deliberately does not enforce effect-size gates; no changes to upstream files.'
for name,fn in [('Volcano positive and null',volcano),('ROC weak and better',roc_test),('Multipanel low-variance heatmap',multi)]:
    try: report['results'][name]={'status':'PASS','detail':fn()}
    except Exception as e:
        traceback.print_exc()
        report['results'][name]={'status':'FAIL','detail':str(e)[:500] or type(e).__name__}
        names={'Volcano positive and null':['volcano_null','volcano_positive'],'ROC weak and better':['roc'],'Multipanel low-variance heatmap':['multipanel']}[name]
        for prefix in names:
            for ext in ('pdf','png'): (OUT/f'{prefix}.{ext}').unlink(missing_ok=True)
    print(name,report['results'][name],flush=True)
(OUT/'verification.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(json.dumps(report,indent=2,ensure_ascii=False))
