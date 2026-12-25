import csv, statistics as st
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
D='data/'
import os; os.makedirs('gambar',exist_ok=True)
rows=list(csv.DictReader(open(D+'rekap.csv')))
POL=['simple','step','target']; NAMA={'simple':'Simple','step':'Step','target':'Target Tracking'}
C={'simple':'#2a78d6','step':'#eb6834','target':'#1baf7a'}
LS={'simple':'-','step':'--','target':':'}; MK={'simple':'o','step':'s','target':'^'}
HT={'simple':'','step':'////','target':'....'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#888','axes.labelcolor':'#111','xtick.color':'#222','ytick.color':'#222','hatch.color':'white','hatch.linewidth':0.6})
CM=1/2.54
code={(500,'simple'):'S4',(500,'step'):'S5',(500,'target'):'S6',(1000,'simple'):'S7',(1000,'step'):'S8',(1000,'target'):'S9'}
for b in (500,1000):
    fig,axes=plt.subplots(1,3,figsize=(16*CM,6.3*CM),sharey=True)
    for ax,rep in zip(axes,['R1','R2','R3']):
        for p in POL:
            R=list(csv.DictReader(open(D+f'{rep}-{code[(b,p)]}-{p}-{b}-permenit.csv')))
            y=[float(x['instance_inservice']) for x in R][:-1]
            ax.plot(range(len(y)),y,LS[p],color=C[p],lw=1.6,marker=MK[p],ms=2.8,markevery=2,label=NAMA[p],drawstyle='steps-post')
        ax.set_title(f'Ulangan {rep[1]}',fontsize=8.5,pad=3)
        ax.axvspan(0,10,color='#eeeeee',zorder=0); ax.text(5,5.45,'ramp-up',ha='center',va='top',fontsize=7.5,color='#555')
        ax.grid(axis='y',color='#e5e5e5',lw=0.6); ax.set_xlim(0,31); ax.set_xticks([0,10,20,30]); ax.set_ylim(0.5,5.6); ax.set_yticks(range(1,6))
    axes[0].set_ylabel('Instance InService')
    fig.supxlabel('Menit sejak pengujian dimulai',fontsize=8,y=0.13)
    h,l=axes[0].get_legend_handles_labels()
    fig.legend(h,l,loc='lower center',ncol=3,frameon=False,fontsize=8,handlelength=3,bbox_to_anchor=(0.5,-0.015))
    fig.tight_layout(rect=(0,0.07,1,1),h_pad=0.3,w_pad=0.6); fig.savefig(f'gambar/instance_{b}.png',dpi=400); plt.close(fig)
for key,ylab,fn,dec in [('error_pct','Error rate (%)','bar_error',1),('biaya_usd','Biaya EC2 per pengujian (USD)','bar_biaya',3)]:
    fig,ax=plt.subplots(figsize=(13*CM,6.6*CM)); w=0.28; top=0
    for i,p in enumerate(POL):
        m=[];s=[]
        for b in (100,500,1000):
            v=[float(r[key]) for r in rows if r['kebijakan']==p and r['skenario'].endswith(f'-{b}')]
            assert len(v)==3
            m.append(st.mean(v)); s.append(st.stdev(v))
        print(fn,p,[round(x,4) for x in m],[round(x,4) for x in s])
        xs=[j+(i-1)*w for j in range(3)]
        ax.bar(xs,m,w-0.02,color=C[p],hatch=HT[p],label=NAMA[p],yerr=s,capsize=2.5,error_kw={'ecolor':'#333','lw':0.8})
        top=max(top,max(a+c for a,c in zip(m,s)))
        off=max(a+c for a,c in zip(m,s))
        for x,v,e in zip(xs,m,s): ax.text(x,v+e,f'{v:.{dec}f}'.replace('.',','),ha='center',va='bottom',fontsize=6.8 if dec==3 else 7.2)
    ax.set_ylim(0,top*(1.22 if fn=='bar_error' else 1.15))
    ax.set_xticks(range(3)); ax.set_xticklabels(['100 pengguna','500 pengguna','1.000 pengguna']); ax.set_ylabel(ylab)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v,_:(f'{v:.2f}' if fn=='bar_biaya' else f'{v:.0f}').replace('.',',')))
    ax.grid(axis='y',color='#e5e5e5',lw=0.6); ax.set_axisbelow(True); ax.legend(frameon=False,fontsize=7.8,loc='upper left')
    fig.tight_layout(); fig.savefig(f'gambar/{fn}.png',dpi=400); plt.close(fig)
