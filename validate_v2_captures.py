"""Reproduce V2 checks on local indexed captures; never sends frames."""
from pathlib import Path
import json
import time
from robot_comm_lab.capture_analysis import metadata
from robot_comm_lab.validation import content_budget, train_validate, simulate_bus, public_validation_report, repeat_validation
from robot_comm_lab.reference_validation import reference_template, compare_reference


def main():
    root=Path(__file__).resolve().parent;start=time.perf_counter();results=[]
    for db in sorted((root/'data/sessions').glob('*.sqlite')):
        m=metadata(db)
        for g in m['groups']:
            group=dict(dataset_id=m['meta']['dataset_id'],domain=g['domain'],channel=g['channel'],records=g['records'])
            group['content_budget']=content_budget(db,g['domain'],g['channel'],bitrate=1_000_000,
                assume_standard_classic=g['domain'].startswith('gateway:'))
            try:
                traffic=train_validate(db,g['domain'],g['channel'])
                group['held_out']=public_validation_report(traffic)
                group['repeated_checks']=repeat_validation(db,g['domain'],g['channel'])
                group['scenarios']={mode:{k:v for k,v in simulate_bus(traffic['models']['empirical_intervals']['arrivals'],
                    traffic['test_window']['duration_s'],1_000_000,assume_standard_classic=g['domain'].startswith('gateway:'),
                    length_model=mode).items() if k!='trace'} for mode in ('content','structural_upper')}
            except ValueError as exc:group['held_out_unavailable']=str(exc)
            end=min(10.,(g['last_ns']-g['first_ns']+1)/1e9)
            template=reference_template(m['meta']['dataset_id'],g['domain'],g['channel'],0,end)
            comparison=compare_reference(db,template)
            assert comparison['verdict']=='NOT_ELIGIBLE'
            group['independent_reference']=dict(verdict=comparison['verdict'],difference_pp=comparison['difference_pp'],
                reason='No independent measurement supplied; template remains unfilled')
            assert group['content_budget']['measured_bus_utilization'] is None
            results.append(group)
    report=dict(version='1.2.0',stage='V2_RECORD_CONSTRAINED_SIMULATION',groups=results,
        elapsed_s=time.perf_counter()-start,physical_hardware_tests='NOT_RUN',physical_tx_count=0,
        bitrate_basis='1Mbit/s scenario assumption only; not inferred from data',independent_references=0)
    (root/'reports/V2-real-data.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(dict(groups=len(results),elapsed_s=report['elapsed_s'],records=sum(x['records'] for x in results),
        independent_references=0),ensure_ascii=False))


if __name__=='__main__':main()
