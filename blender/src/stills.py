"""The single pictures of the page's second part: the floor selector, the kitchen, one room at sunset and at night, the complex at night.
parts.py asks for pictures(); film_pack.py stills <exr dir> <out dir> develops them."""
import flight, places
NIGHT = places.NIGHT
def pictures(spp=32):
    out = []
    def add(name, w, h, pos, look, fov, light='day', fstop=0, focus=10, **lk): out.append({**flight.LIGHT, **(NIGHT if light == 'night' else {}), **dict(name=name, pos=pos, look=look, fov=fov, fstop=fstop, focus=focus, state='full', w=w, h=h, spp=spp, look_=dict(dict(ev=.3, hz=1800, dust=0), **lk))})
    tower = ((23, -61, 15.5), (.4, -2, 21.6)); add('floors', 2000, 1300, *tower, 62); add('floors-m', 1000, 1250, *tower, 41)
    add('kitchen', 1800, 1200, (3.6, -5.9, 27.75), (1.2, .3, 27.2), 74, ev=.55, wb=(.90, 1, 1.2), sat=.94)
    room = ((6.9, -3.0, 27.76), (13.0, -6.8, 27.2), 71); add('sunset', 2400, 1230, *room, ev=.08, wb=(.90, 1, 1.2), sat=.94, con=1.2); add('night', 2400, 1230, *room, 'night', ev=.75)
    court = ((-6, -75, 2.7), (-3, -4, 19), 66); add('end', 2400, 1110, *court, 'night', ev=.75); add('end-m', 1000, 1100, (-6, -75, 2.7), (-1, -4, 19), 44, 'night', ev=.75)
    out[-1]['skygain'] = out[-2]['skygain'] = .09
    for f in out[:2] + out[-2:]: f['skyrot'] = -96      # outside, the red of the sky stands behind the towers
    return out
