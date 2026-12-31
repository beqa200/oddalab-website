"""Opens the scene and renders the pictures it is given. Usage: shoot.py <scene.blend> <shots.json> <out dir> [key=value ...]
It takes over the sky, sun, lamps and render settings of ../src/cine.py and adds what this scene needs; pictures of the film (they say where they are: 's')
get their movement from act.py."""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'src')]
if not any(a.startswith('room=') for a in sys.argv): sys.argv.append('room=0')
import stage
def move(f):
    if 's' not in f: return
    import act
    if not act.ST: act.setup()
    act.apply(f)
stage.S['room'] = True; stage.apply = move
exec(compile(open(os.path.join(HERE, '..', 'src', 'cine.py')).read(), 'cine.py', 'exec'))
