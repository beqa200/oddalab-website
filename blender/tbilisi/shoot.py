"""Opens the scene and renders the pictures it is given. Usage: shoot.py <scene.blend> <shots.json> <out dir> [key=value ...]
It takes over the sky, sun, lamps and render settings of ../src/cine.py and adds what this scene needs."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'src')]
if not any(a.startswith('room=') for a in sys.argv): sys.argv.append('room=0')
exec(compile(open(os.path.join(HERE, '..', 'src', 'cine.py')).read(), 'cine.py', 'exec'))
