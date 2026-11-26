"""Validate the acquisition ledger and the unchanged v0.2 evidence-stage baseline."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    ledger = json.loads((root / 'data/buildings/evidence/ZG-DL-original-evidence.json').read_text())
    baseline = json.loads((root / ledger['baseline']).read_text())
    errors = []
    sources = {s['id']: s for s in ledger['sources']}
    if len(sources) != len(ledger['sources']):
        errors.append('duplicate source id')
    expected = {'ZG-CORNER', 'ZG-INTERCOLUMN', 'ZG-ANG-REAR',
                'DL-CORNER', 'DL-INTERCOLUMN', 'DL-REAR-BEAM'}
    if {n['id'] for n in ledger['nodes']} != expected or len(ledger['nodes']) != 6:
        errors.append('missing or duplicate node')
    for node in ledger['nodes']:
        if not set(node['sourceIds']) <= sources.keys():
            errors.append(f"unknown source: {node['id']}")
        # This checker validates the acquisition-only stage, not future CAD acceptance.
        if node['v03Eligible'] or node['retainedDetailGrade'] != 'D' or node['reviewedOriginalPlateIds']:
            errors.append(f"acquisition-only gate changed: {node['id']}")
        if not node['requiredEvidence'] or not node['unresolved']:
            errors.append(f"missing requirements: {node['id']}")
    if ledger['v03GeometryStarted']:
        errors.append('geometry started before original-plate stage accepted')
    changed, unavailable_backups = [], []
    for rel, digest in baseline['files'].items():
        path = root / rel
        if not path.is_file() and path.suffix == '.FCBak':
            # Ignored local recovery files do not travel with a Git checkout.
            # The tracked FCStd source and its original hash remain mandatory.
            unavailable_backups.append(rel)
            continue
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            changed.append(rel)
    errors.extend(f'v0.2 baseline changed/missing: {p}' for p in changed)
    local_checked, unavailable = [], []
    for source in sources.values():
        if 'localPath' not in source:
            continue
        path = root / source['localPath']
        if not path.is_file():
            unavailable.append(source['id'])  # Downloaded papers are deliberately not redistributed.
        elif hashlib.sha256(path.read_bytes()).hexdigest() != source['sha256']:
            errors.append(f"local paper hash mismatch: {source['id']}")
        else:
            local_checked.append(source['id'])
    report = dict(schemaVersion=1, checkedOn=ledger['checkedOn'], passed=not errors,
                  stage='acquisition_only_v03_not_started', sourceCount=len(sources),
                  nodeCount=len(ledger['nodes']), eligibleNodeCount=0,
                  baselineFilesChecked=len(baseline['files']) - len(unavailable_backups), baselineChanges=changed,
                  localRecoveryBackupsUnavailable=unavailable_backups,
                  localPaperHashesChecked=local_checked, localPapersUnavailable=unavailable,
                  limitations='核验证据登记与文件哈希；不验证历史构造正确性、图版充分性或结构安全',
                  errors=errors)
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(bool(errors))


if __name__ == '__main__':
    main()
