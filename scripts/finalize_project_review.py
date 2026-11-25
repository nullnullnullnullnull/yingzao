"""Consolidate completed checks without turning issue processing into closure."""
import json,hashlib
from pathlib import Path
from issue_evidence import check_inputs
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())
def main():
 archives=read('reports/all-zip-payload-validation.json');assert archives['crc_all_passed'] and archives['source_payloads_match']
 for r in archives['archives']:
  assert hashlib.sha256((ROOT/'web/generated/files'/r['file']).read_bytes()).hexdigest()==r['sha256'],r['file']
 http=read('reports/production-web-validation.json');assert http['http_assets_checked']==http['local_assets'] and http['http_assets_checked']>0
 native=read('reports/project-native-validation.json');software=read('reports/software-validation.json');assert native['complete'] and native['all_passed'] and software['all_passed']
 for n in [7,8,11,12,13,14]:check_inputs(read(f'reports/issues/{n:02}.json'))
 for ident in ['FG-2007','FG-TALK']:check_inputs(read(f'reports/issues/15-{ident}.json'))
 browser=read('reports/issues/16.json');check_inputs(browser);assert browser['temporary_profile_removed'];assert browser['status']=='verified' and not browser['uncaught_exceptions'] and not browser['console_errors'] and not browser['http_errors']
 envelopes_screen=read('reports/print-envelope-screening.json');check_inputs(envelopes_screen);assert len(envelopes_screen['parts'])==339
 packages=read('reports/shared-templates-package-validation.json');candidates=read('reports/candidate-package-validation.json');buildings=read('reports/building-package-validation.json');envelopes=read('reports/envelopes/validation.json');assets=read('reports/all-assets-validation.json');transaction=read('reports/profile-transaction-validation.json')
 assert len(assets['parts'])==95 and len(assets['canonical_families'])==7
 assert len(packages['shared_specification_zips'])==47 and len(packages['research_assembly_zips'])==9 and len(packages['production_assembly_zips'])==9
 assert len(buildings['variants'])==2 and packages['source_payloads_match'] and buildings['source_payloads_match']
 assert len(candidates['packages'])==16 and candidates['payload_matches_source'] and candidates['dependencies_inside_extraction']
 assert transaction['invalid_replacement_preserved_previous'] and not (ROOT/'production/ASM-001/profiles/review-smoke').exists()
 production=[read(f'reports/production/ASM-{i:03}.json') for i in range(1,10)];assert sum(len(r['cases']) for r in production)==54
 cal=read('reports/production/calibration.json');assert len(cal['fixtures'])==16 and sum(len(r['cases']) for r in cal['fixtures'])==32 and not cal['printed']
 assert envelopes['research_lock_unchanged']==653 and envelopes['old_candidate_files_byte_unchanged']==32 and envelopes['research_geometry_files_byte_unchanged']==659
 out=dict(all_delivered_zip_count=archives['total'],scope='All ledger numbers processed; automated checks passed within their stated limits. Ten issue groups remain open.',processed_issue_numbers=list(range(1,17)),closed_issue_numbers=[1,2,3,4,5,16],remaining_issue_numbers=list(range(6,16)),http_validation_report='reports/production-web-validation.json',native_checks=native,software_checks=software,largest_saved_axis_part_envelope_mm=envelopes_screen['parts'][0]['longest_axis_mm'],device_build_volume_verified=False,source_models_checked=95,canonical_families_checked=7,research_assemblies=9,research_instances=349,production_instances=339,production_parameter_states=54,calibration_pairs=16,calibration_scale_states=32,browser_checks=len(browser['checks']),browser_errors=0,shared_specification_packages=47,research_assembly_packages=9,production_assembly_packages=9,candidate_packages=16,building_packages=2,calibration_package_native_files=16,research_lock_files=653,retained_d1_files=32,original_research_geometry_files=659,remaining_compensation_regions=11,remaining_continuous_pair_paths=35,thin_feature_warning_instances=8,whole_building_cross_member_intersections={r['variant']:r['positive_count'] for r in read('reports/issues/15.json')['variants']},physical_printing_verified=False,printer_and_material_calibrated=False,all_historical_details_finalized=False,all_issues_resolved=False,remaining_report='docs/remaining-issues.md')
 (ROOT/'reports/full-project-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('FULL REVIEW complete; 16 numbers processed, 10 groups remain open')
if __name__=='__main__':main()
