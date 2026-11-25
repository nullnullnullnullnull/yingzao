"""Refresh selected saved production CAD profiles without rebuilding nominal CAD."""
import argparse,json
from build_models import ROOT
from export_web import DEST,dump
from export_printing import export_printing
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='+');args=p.parse_args();catalog=json.loads((DEST/'catalog.json').read_text());selected=[a for a in catalog['assemblies'] if not args.only or a['id'] in args.only];catalog['printing']=export_printing(selected,catalog['parts']);dump(DEST/'catalog.json',catalog)
