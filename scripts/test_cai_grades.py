from cai_grade import convert
for grade in range(1,9):
 r=convert(grade,300,.05) # A numerical fixture, not an adopted historical ruler.
 assert abs(r['cai_height_mm']/r['cai_thickness_mm']-1.5)<1e-9
 assert abs(r['freecad_MmPerFen']*15-r['cai_height_mm']*.05)<1e-9
assert abs(convert(7,300)['cai_height_mm']-157.5)<1e-9
assert abs(convert(7,300)['cai_thickness_mm']-105)<1e-9
for grade,chi,scale in [(0,300,1),(9,300,1),(1,0,1),(1,float('nan'),1),(1,300,-1)]:
 try:convert(grade,chi,scale)
 except ValueError:pass
 else:raise AssertionError('invalid conversion accepted')
print('PASS eight grades and explicit ruler/scale boundaries')
