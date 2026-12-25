import csv, statistics as st, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os; os.makedirs("fig",exist_ok=True)
rows=list(csv.DictReader(open('data/rekap.csv')))
for r in rows:
    r['rep']=r['skenario'][:2]; r['beban']=int(r['skenario'].split('-')[-1])
    for k in ['avg_ms','p90_ms','p95_ms','throughput','error_pct','cpu_rata2','cpu_puncak','instance_rata2','instance_maks','biaya_usd','rds_cpu_puncak']:
        r[k]=float(r[k])
    r['tp_ok']=r['throughput']*(1-r['error_pct']/100)
    r['eff']=r['tp_ok']/r['biaya_usd']
    for k in ['reaksi_detik','scaling_latency_detik']:
        r[k]=float(r[k]) if r[k] else None
POL=['simple','step','target']; NAMA={'simple':'Simple','step':'Step','target':'Target Tracking'}
agg={}
for b in (100,500,1000):
    for p in POL:
        g=[r for r in rows if r['beban']==b and r['kebijakan']==p]
        d={}
        for k in ['avg_ms','p95_ms','throughput','tp_ok','error_pct','cpu_rata2','instance_rata2','instance_maks','biaya_usd','eff','reaksi_detik','scaling_latency_detik','rds_cpu_puncak']:
            v=[x[k] for x in g if x[k] is not None]
            d[k]=(st.mean(v), st.stdev(v) if len(v)>1 else 0, v) if v else None
        agg[(b,p)]=d
json.dump({f'{b}-{p}':{k:(v[:2] if v else None) for k,v in d.items()} for (b,p),d in agg.items()},open('agg.json','w'),indent=1)
for (b,p),d in agg.items():
    print(b,p,{k:(round(v[0],2),round(v[1],2)) if v else None for k,v in d.items()})

# ---- charts
C={'simple':'#2a78d6','step':'#eb6834','target':'#1baf7a'}
LS={'simple':'-','step':'--','target':':'}
MK={'simple':'o','step':'s','target':'^'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#888','axes.labelcolor':'#333','xtick.color':'#52514e','ytick.color':'#52514e'})
def load(fn):
    R=list(csv.DictReader(open('data/'+fn)))
    return [float(x['instance_inservice']) for x in R],[ (100*int(x['error'])/int(x['request'])) if int(x['request']) else 0 for x in R],[float(x['cpu_rata2']) for x in R]
code={(500,'simple'):'S4',(500,'step'):'S5',(500,'target'):'S6',(1000,'simple'):'S7',(1000,'step'):'S8',(1000,'target'):'S9'}
for b in (500,1000):
  for metric,idx,ylab,fn in [('inst',0,'Jumlah instance InService','instance'),('err',1,'Error rate per menit (%)','error')]:
    fig,axes=plt.subplots(1,3,figsize=(12.5,3.6),sharey=True)
    for ax,rep in zip(axes,['R1','R2','R3']):
        for p in POL:
            y=load(f'{rep}-{code[(b,p)]}-{p}-{b}-permenit.csv')[idx]
            y=y[:-1]  # drop trailing idle minute
            ax.plot(range(len(y)),y,LS[p],color=C[p],lw=2,marker=MK[p],ms=4,label=NAMA[p],drawstyle='steps-post' if idx==0 else 'default')
        ax.set_title(f'Ulangan {rep[1]}',fontsize=10,color='#0b0b0b'); ax.set_xlabel('Menit sejak pengujian dimulai')
        ax.axvspan(0,10,color='#eeeeee',zorder=0); ax.text(5,ax.get_ylim()[1]*0.97 if idx else 5.35,'ramp-up',ha='center',va='top',fontsize=8,color='#777')
        ax.grid(axis='y',color='#e5e5e5',lw=0.8); ax.set_xlim(0,31)
        if idx==0: ax.set_ylim(0.5,5.6); ax.set_yticks(range(1,6))
    axes[0].set_ylabel(ylab)
    axes[2].legend(frameon=False,loc='lower right' if idx==0 else 'upper right',fontsize=9)
    fig.tight_layout(); fig.savefig(f'fig/{fn}_{b}.png',dpi=200); plt.close(fig)
# bar charts error & cost & eff
for key,ylab,fn,fmt in [('error_pct','Error rate (%)','bar_error','{:.1f}'),('biaya_usd','Biaya EC2 per pengujian (USD)','bar_biaya','{:.3f}'),('p95_ms','P95 response time (detik)','bar_p95','{:.1f}')]:
    fig,ax=plt.subplots(figsize=(7,3.6)); w=0.26
    for i,p in enumerate(POL):
        xs=[j+(i-1)*w for j in range(3)]
        m=[agg[(b,p)][key][0]/(1000 if key=='p95_ms' else 1) for b in (100,500,1000)]
        s=[agg[(b,p)][key][1]/(1000 if key=='p95_ms' else 1) for b in (100,500,1000)]
        bars=ax.bar(xs,m,w-0.03,color=C[p],label=NAMA[p],yerr=s,capsize=3,error_kw={'ecolor':'#555','lw':1})
        for x,v,e in zip(xs,m,s): ax.text(x,v+e+(ax.get_ylim()[1]*0.01),fmt.format(v),ha='center',va='bottom',fontsize=7.5,color='#333')
    ax.set_xticks(range(3)); ax.set_xticklabels(['100 pengguna','500 pengguna','1.000 pengguna']); ax.set_ylabel(ylab)
    ax.grid(axis='y',color='#e5e5e5',lw=0.8); ax.set_axisbelow(True); ax.legend(frameon=False,fontsize=9)
    fig.tight_layout(); fig.savefig(f'fig/{fn}.png',dpi=200); plt.close(fig)
