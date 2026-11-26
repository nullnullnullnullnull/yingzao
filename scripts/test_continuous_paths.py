"""Native regression: a thin obstruction between old discrete test positions."""
from build_models import App,Part
from continuous_paths import segment_clear,translated,overlap_volume
male=Part.makeBox(1,1,1)
obstacle=Part.makeBox(.01,1,1,App.Vector(1.3,0,0))
assert all(overlap_volume(translated(male,App.Vector(22*i/12,0,0)),obstacle)==0 for i in range(13))
assert segment_clear(male,obstacle,App.Vector(22,0,0)) is False
assert segment_clear(male,Part.makeBox(1,1,1,App.Vector(-1,0,0)),App.Vector(3,0,0)) is True
assert segment_clear(male,Part.makeBox(1,1,1,App.Vector(.5,0,0)),App.Vector(3,0,0)) is False
print('PASS continuous sweeps: thin obstacle, separating contact, initial interference')
