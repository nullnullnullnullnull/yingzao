from screen_print_features import samples
from build_models import Part
for thickness in [.5,2]:
 r=samples(Part.makeBox(10,10,thickness),24)
 assert abs(r['minimum_sampled_span_mm']-thickness)<1e-5,r
 assert r['covered_faces']==6 and not r['global_minimum_proven']
print('PASS inward spans: 0.5 and 2mm slabs')
