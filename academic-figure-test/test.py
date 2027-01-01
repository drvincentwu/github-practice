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
from matplotlib.text import Text
from matplotlib.font_manager import findfont
from importlib.metadata import version
from itertools import combinations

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
DPI=300
FONT='Liberation Sans'
def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(data):
    return hashlib.sha256(canonical(data).encode()).hexdigest()
def validate_values(values):
    a=np.asarray(values,dtype=float)
    assert a.size and np.isfinite(a).all(), 'Empty or nonfinite input: report; never silently drop'
    return a
def volcano_accept(data):
    assert data.gene.is_unique and data.gene.notna().all()
    p=validate_values(data.padj); validate_values(data.log2FC)
    assert ((p>0)&(p<=1)).all(), 'Invalid/zero FDR requires explicit documented handling'
    return int((p<.05).sum()) # no minimum/maximum significant hits
def roc_accept(x,y):
    x=validate_values(x); y=validate_values(y)
    assert x.shape==y.shape and len(x)>=2
    assert ((x>=0)&(x<=1)&(y>=0)&(y<=1)).all()
    assert (np.diff(x)>=0).all() and (np.diff(y)>=0).all()
    assert x[0]==y[0]==0 and x[-1]==y[-1]==1
    return float(np.trapezoid(y,x)) # no performance gate
def heat_accept(a):
    a=validate_values(a)
    assert a.ndim==2
    return a.size # no variation gate
def layout_check(fig):
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer(); texts=[]
    def add(t):
        if t.get_visible() and t.get_text().strip() and t not in texts: texts.append(t)
    for t in fig.texts: add(t)
    for ax in fig.axes:
        if not ax.get_visible(): continue
        for t in [ax.title,ax._left_title,ax._right_title,ax.xaxis.label,ax.yaxis.label,*ax.texts]: add(t)
        for axis,limits in [(ax.xaxis,ax.get_xlim()),(ax.yaxis,ax.get_ylim())]:
            lo,hi=sorted(limits)
            for tick in axis.get_major_ticks()+axis.get_minor_ticks():
                if lo-1e-9<=tick.get_loc()<=hi+1e-9:
                    add(tick.label1); add(tick.label2)
            add(axis.offsetText)
        legend=ax.get_legend()
        if legend and legend.get_visible():
            for t in [legend.get_title(),*legend.get_texts()]: add(t)
    for legend in fig.legends:
        for t in [legend.get_title(),*legend.get_texts()]: add(t)
    bboxes=[(t.get_text(),t.get_window_extent(renderer)) for t in texts]
    border=fig.bbox
    clipped=[label for label,b in bboxes if b.x0<border.x0-.5 or b.y0<border.y0-.5 or b.x1>border.x1+.5 or b.y1>border.y1+.5]
    collisions=[]
    for (a,x),(b,y) in combinations(bboxes,2):
        if min(x.x1,y.x1)-max(x.x0,y.x0)>0.8 and min(x.y1,y.y1)-max(x.y0,y.y0)>0.8: collisions.append([a,b])
    assert not clipped and not collisions, {'clipped':clipped,'overlaps':collisions}
    return {'checked_text_elements':len(texts),'clipped':clipped,'overlaps':collisions}
def export(fig,prefix,w,h):
    fig.set_size_inches(w/25.4,h/25.4)
    fig.set_dpi(DPI)
    for t in fig.findobj(Text):
        t.set_fontfamily(FONT)
        t.set_fontstyle('normal')
    checked=layout_check(fig)
    with mpl.rc_context({'savefig.bbox':None,'pdf.fonttype':42,'font.family':FONT}):
        for ext in ['pdf','png']: fig.savefig(OUT/f'{prefix}.{ext}',dpi=DPI,bbox_inches=None)
    result=pdf_png(prefix,w,h)
    result['layout']=checked
    return result
def self_checks():
    # Edge cases for the corrected scientific validity rules, including all significant
    assert volcano_accept(null)==0 and volcano_accept(positive)==12
    all_sig=null.copy();all_sig['padj']=.001
    assert volcano_accept(all_sig)==120
    assert roc_accept(fpr,weak)==.5 and abs(roc_accept(fpr,strong)-.801)<1e-12
    assert heat_accept(heat)==24 and heat_accept(np.zeros((2,2)))==4
    try: validate_values([0,float('nan')])
    except AssertionError: pass
    else: raise AssertionError('Nonfinite input accepted')
    fig=plt.figure()
    fig.text(.5,.5,'collision');fig.text(.5,.5,'collision')
    try: layout_check(fig)
    except AssertionError: pass
    else: raise AssertionError('Overlap detector failed its positive control')
    finally: plt.close(fig)
    fig,ax=plt.subplots()
    ax.set_title('Overlapping long center title '*3,loc='center');ax.set_title('Overlapping long left title '*3,loc='left')
    try: layout_check(fig)
    except AssertionError: pass
    else: raise AssertionError('Title collision detector failed its positive control')
    finally: plt.close(fig)

def pdf_png(prefix,expected_width=None,expected_height=None):
    pdf=OUT/(prefix+'.pdf'); png=OUT/(prefix+'.png')
    assert pdf.is_file() and png.is_file()
    r=PdfReader(pdf); assert len(r.pages)==1
    page=r.pages[0]; width=float(page.mediabox.width)*25.4/72
    height=float(page.mediabox.height)*25.4/72
    assert 30<width<260 and 20<height<260,(width,height)
    if expected_width is not None:
        assert abs(width-expected_width)<.1,(width,expected_width)
    if expected_height is not None: assert abs(height-expected_height)<.1,(height,expected_height)
    fonts=page['/Resources']['/Font'].get_object()
    embedded=0
    for f in fonts.values():
        v=f.get_object()
        for descendant in v.get('/DescendantFonts',[]) or [v]:
            x=descendant.get_object()
            if '/FontDescriptor' in x:
                desc=x['/FontDescriptor'].get_object()
                embedded+=any(k in desc for k in ['/FontFile','/FontFile2','/FontFile3'])
    assert embedded>0 and embedded==len(fonts), ('Missing embedded font',embedded,len(fonts))
    with Image.open(png) as im:
        im.load();dpi=im.info.get('dpi',(0,0))
        assert min(dpi)>=299,(dpi,im.size)
        assert abs(im.width-width/25.4*300)<2 and abs(im.height-height/25.4*300)<2,(im.size,width,height)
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
            sig=volcano_accept(data); assert sig==(0 if label=='null' else 12)
            assert scope['n_up']+scope['n_dn']==sig
            fig=scope['fig']; ax=scope['ax']
            # Keep every plotted row and threshold. Move crowded point labels to
            # a clearly labeled, ranked list below the plot; no data selection.
            for t in list(ax.texts): t.remove()
            ax.set_title('')
            ax.set_position([.18,.32,.77,.53])
            ax.set_ylim(0,max(1.5,float((-np.log10(data.padj)).max())*1.10))
            ax.get_legend().remove()
            handles,_=ax.get_legend_handles_labels()
            counts=data.assign(category=scope['df']['category']).category.value_counts()
            ax.figure.legend(handles,[f"NS ({counts.get('NS',0)})",f"Sig low FC ({counts.get('Sig_lowFC',0)})",f"Sig high FC ({counts.get('Sig_highFC',0)})"],loc='center',bbox_to_anchor=(.51,.22),ncol=3,fontsize=5.5,frameon=False,handletextpad=.3,columnspacing=.8)
            fig.text(.5,.955,'Synthetic volcano: '+label,ha='center',va='top',fontsize=8)
            fig.text(.5,.9,f"Up: {scope['n_up']}  |  Down: {scope['n_dn']}",ha='center',fontsize=7)
            fig.text(.5,.155,'FDR < 0.05; |log2FC| >= 1',ha='center',fontsize=6)
            hits=scope['top_hits'].gene.tolist()
            if hits:
                fig.text(.5,.105,'Top hits (ranked by FDR):',ha='center',fontsize=6)
                for i in range(0,len(hits),5):
                    fig.text(.5,.073-.032*(i//5),', '.join(hits[i:i+5]),ha='center',fontsize=6)
            output=export(fig,'volcano_'+label,89,104)
            assert np.array_equal(scope['df']['gene'].to_numpy(),data.gene.to_numpy())
            stats['volcano_'+label]={'n':n,'significant_FDR_lt_0.05':sig,'original_skill_gate_pass':10<=sig<=.8*n,'output':output,'officer_gate_pass':True,'input_sha256':digest(data.to_dict('records')),'label_policy':'Ranked list of up to 10 high-FC hits; all points retained'}
            plt.close('all')
    return 'Original volcano renderer, adapted CSV input: all 120 rows kept in each scenario, 0 and 12 significant features exactly.'

def roc_test():
    with tempfile.TemporaryDirectory() as tmp:
        work=pathlib.Path(tmp); (work/'data').mkdir()
        assert roc_accept(fpr,weak)==.5 and abs(roc_accept(fpr,strong)-.801)<1e-12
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
            fig=ax.figure;ax.set_position([.19,.16,.76,.73])
            ax.set(title='Synthetic PA biomarker ROC',xlabel='False-positive rate (FPR)',ylabel='True-positive rate (TPR)')
            ax.title.set_fontsize(8)
            ax.xaxis.label.set_fontsize(7);ax.yaxis.label.set_fontsize(7)
            ax.tick_params(labelsize=6)
            # Make the chance-level curve visible above the reference diagonal.
            lines[0].set(color='#2166AC',linewidth=1.3,zorder=4)
            lines[1].set(color='#D55E00',linewidth=1.3,zorder=3)
            lines[2].set(color='#777777',linewidth=.7,zorder=5,linestyle='--')
            ax.legend(loc='lower right',frameon=False,fontsize=6)
            output=export(fig,'roc',89,89)
        finally: os.chdir(old);plt.close('all')
    stats['roc']={'n_coordinates_per_curve':len(fpr),'auc_null':float(np.trapezoid(weak,fpr)),'auc_illustrative':float(np.trapezoid(strong,fpr)),'original_null_gate_pass':bool(np.max(weak-fpr)>=.15),'original_illustrative_gate_pass':bool(np.max(strong-fpr)>=.15),'output':output,'officer_gate_pass':True,'input_sha256':digest(roc.to_dict('records'))}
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
        # Explicit physical layout fixes the upstream tight crop and stacked titles.
        hax,cax,vax,rax=fig.axes
        hax.set_position([.085,.14,.30,.74])
        cax.set_position([.414,.24,.018,.53])
        vax.set_position([.62,.61,.34,.27])
        rax.set_position([.62,.12,.34,.29])
        for ax,title in [(hax,'a  Low-variance heatmap'),(vax,'b  Null: 0 significant'),(rax,'c  Synthetic ROC')]:
            for t in list(ax.texts): t.remove()
            ax.set_title('',loc='center')
            ax.set_title('',loc='right')
            ax.set_title(title,loc='left',fontsize=8,pad=6)
            ax.xaxis.label.set_fontsize(7);ax.yaxis.label.set_fontsize(7)
            ax.tick_params(labelsize=6)
        cax.set_ylabel('Centered NPX (simulated)',fontsize=7,labelpad=3)
        cax.tick_params(labelsize=6)
        output=export(fig,'multipanel',183,155)
        assert np.array_equal(observed['heat'],heat)
        assert heat_accept(heat)==24
        plt.close(fig)
    stats['multipanel']={'all_heat_cells':int(heat.size),'mean_row_sd':float(np.std(heat,axis=1).mean()),'original_heatmap_gate_pass':bool(np.std(heat,axis=1).mean()>.2),'original_tight_width_mm':round(original_width,2),'output':output,'officer_gate_pass':True,'input_sha256':digest(heat.tolist())}
    return 'Upstream Python compose engine; custom synthetic panels; 24 heatmap cells, 120 null volcano points, two ROC series; fixed 183-mm output.'

self_checks()
inputs={'volcano_null':null.to_dict('records'),'volcano_positive':positive.to_dict('records'),'roc':roc.to_dict('records'),'heatmap':heat.tolist()}
report={'edition':'Vin-Cent Academic Figure — Officer Edition v1.0.1','self_checks':'PASS: null/all-significant, ROC chance, constant heatmap, reject NaN, detect overlapping text and titles','provenance':{'source':'Deterministic synthetic fixtures defined in test.py; no patients','inputs':inputs,'sha256':{k:digest(v) for k,v in inputs.items()},'parameters':{'FDR_threshold':0.05,'absolute_log2FC_cutoff':1,'heatmap_color_limits':[-0.2,0.2],'dpi':DPI,'font':FONT,'width_height_mm':{'volcano_null':[89,104],'volcano_positive':[89,104],'roc':[89,89],'multipanel':[183,155]}},'versions':{p:version(p) for p in ['numpy','pandas','matplotlib','scikit-learn','Pillow','pypdf']},'font_file':pathlib.Path(findfont(FONT,fallback_to_default=False)).name},'source_commit':REF,'source_signature':'unsigned','test_scope':'Python subset only; no AI agent; no R; synthetic inputs','results':{},'statistics':stats}
skill=(ROOT/'SKILL.md').read_text()
assert '(padj < 0.05).sum() ≥ 10' in skill and '(tpr - fpr).max() ≥ 0.15' in skill and 'np.std(data, axis=1).mean() > 0.2' in skill
report['original_rule_audit']='Original instruction-level thresholds confirmed; they would reject null data. Officer edition validates structure/ranges and row/coordinate fidelity, not effect size. Upstream files remain unmodified.'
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
print(json.dumps({'results':report['results'],'statistics':stats,'self_checks':report['self_checks']},indent=2,ensure_ascii=False))
