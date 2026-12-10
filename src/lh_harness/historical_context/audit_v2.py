"""Read-only comparison with the protection inventory captured before V2 edits."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path

from .legacy_runtime import ROOT
from .storage import atomic_json


def protection_report(before_path):
    before=json.loads(Path(before_path).read_text())
    records=[]
    for key,expected in before.items():
        parts=key.split('::')
        path=Path(parts[0]);path=path if path.is_absolute() else ROOT/path
        try:
            if len(parts)==1:
                actual=hashlib.sha256(path.read_bytes()).hexdigest()
            else:
                source=path.read_text();tree=ast.parse(source)
                if parts[1]=='constant':
                    record=next(n for n in tree.body if isinstance(n,(ast.Assign,ast.AnnAssign)) and n.lineno==int(parts[2]))
                    value=ast.dump(record,include_attributes=False)
                else:
                    record=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==parts[1])
                    value=ast.get_source_segment(source,record)
                actual=hashlib.sha256(value.encode()).hexdigest()
            records.append({'protected_item':key,'expected_sha256':expected,'actual_sha256':actual,'unchanged':expected==actual})
        except (OSError,StopIteration):
            records.append({'protected_item':key,'unchanged':False,'error':'protected item unavailable'})
    return {'scope':'Before/after V2 development; existing V1 working-tree changes are the baseline',
            'protected_items':len(records),'all_unchanged':all(r['unchanged'] for r in records),'records':records}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before',type=Path,default=ROOT/'docs/historical_context_v2_protection_before.json')
    parser.add_argument('--output',type=Path,default=ROOT/'docs/historical_context_v2_protection_report.json')
    args=parser.parse_args()
    report=protection_report(args.before);atomic_json(args.output,report)
    print(json.dumps({k:v for k,v in report.items() if k!='records'},ensure_ascii=False))
    return 0 if report['all_unchanged'] else 1


if __name__=='__main__':raise SystemExit(main())
