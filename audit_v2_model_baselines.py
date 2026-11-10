"""Read-only audit of V2: test a mean-interval baseline as well as median.

This is an additional comparison on the SAME held-out windows, not independent
hardware validation, and does not alter the released simulation implementation.
"""
from collections import Counter
import json
from pathlib import Path
import random

from robot_comm_lab.capture_analysis import metadata
from robot_comm_lab.validation import train_validate


def mean_baseline(result):
    """Periodic arrivals using only the training mean; assumed random phase."""
    rng=random.Random(result['seed']);duration=round(result['test_window']['duration_s']*1e9)
    counts=Counter();hist=[0]*20
    for ident,p in sorted(result['fitted_parameters'].items(),key=lambda item:int(item[0])):
        period=max(1,round(p['interval_ns']['mean']))
        t=round(rng.random()*period)
        while t<duration:
            counts[ident]+=1;hist[min(19,t*20//duration)]+=1;t+=period
    actual=result['observed']
    error=sum(abs(counts[k]-actual['streams'].get(k,{}).get('records',0)) for k in set(counts)|set(actual['streams']))
    return dict(records=sum(counts.values()),count_absolute_error=error,
        histogram_mae_frames=sum(abs(a-b) for a,b in zip(hist,actual['histogram']))/20)


def _compare(rows,left,right,metric):
    return dict(improved=sum(r[left][metric]<r[right][metric] for r in rows),
        tied=sum(r[left][metric]==r[right][metric] for r in rows),
        degraded=sum(r[left][metric]>r[right][metric] for r in rows))


def main():
    root=Path(__file__).resolve().parent;rows=[]
    for db in sorted((root/'data/sessions').glob('*.sqlite')):
        m=metadata(db)
        for g in m['groups']:
            for fraction in (.5,.6,.7):
                for seed in (1,17,20261110):
                    result=train_validate(db,g['domain'],g['channel'],fraction,10.,seed)
                    def metrics(v):
                        return {k:v[k] for k in ('count_absolute_error','histogram_mae_frames')}
                    rows.append(dict(dataset_id=m['meta']['dataset_id'],domain=g['domain'],channel=g['channel'],
                        records=g['records'],fraction=fraction,seed=seed,
                        training_hash=result['training_hash'],test_window=result['test_window'],
                        mean_periodic=mean_baseline(result),median_periodic=metrics(result['models']['periodic_median']),
                        empirical=metrics(result['models']['empirical_intervals'])))
    assert len(rows)==45
    report=dict(version='V2-baseline-audit-1',same_windows_as_v2=True,physical_hardware_tests='NOT_RUN',
        mean_baseline_definition='Per-ID training mean interval, periodic releases, random initial phase from fixed seed; no test-data fitting; no payload draws',
        caveats=['Exploratory extra baseline; same held-out windows, not independent validation',
            'Initial-phase RNG consumption differs between generation methods; comparisons include that variation',
            'Neither count error nor time-bin MAE establishes hardware latency accuracy'],
        empirical_vs_median={k:_compare(rows,'empirical','median_periodic',k) for k in ('count_absolute_error','histogram_mae_frames')},
        empirical_vs_mean={k:_compare(rows,'empirical','mean_periodic',k) for k in ('count_absolute_error','histogram_mae_frames')},checks=rows)
    path=root/'reports/V2-baseline-audit.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='checks'},ensure_ascii=False))


if __name__=='__main__':main()
