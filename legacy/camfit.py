"""Fit pinhole cameras to reference landmarks; the car's half-widths are shared unknowns."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

Y = lambda px: (522.5 - px) * 0.00415
Z = lambda py: (709 - py) * 0.00415
# landmark -> (x as (sign, unknown name), y, z)
P = {
    'hubF': ('T', Y(218), Z(627)), 'hubR': ('T', Y(798), Z(627)),
    'gndF': ('T', Y(218), 0.0), 'gndR': ('T', Y(798), 0.0),
    'head': ('H', Y(62), Z(490)), 'tail': ('L', Y(978), Z(510)),
}
OBS = {  # view -> [(landmark, side, u, v)]
    0: [('hubF', -1, 465, 665), ('hubR', -1, 868, 568), ('gndF', -1, 452, 768), ('gndR', -1, 862, 646),
        ('head', -1, 318, 535), ('head', 1, 75, 495), ('tail', -1, 965, 470)],
    2: [('hubR', 1, 478, 665), ('hubF', 1, 880, 578), ('gndR', 1, 468, 766), ('gndF', 1, 872, 656),
        ('tail', -1, 70, 535), ('tail', 1, 295, 588)],
}
UNK = ['T', 'H', 'L']
INIT = {0: (-0.78, 1, 0.30), 2: (0.80, -1, 0.36)}

def project(cam, pts):
    rv, pos, f = cam[:3], cam[3:6], cam[6]
    R = Rotation.from_rotvec(rv).as_matrix()          # world->camera
    c = (pts - pos) @ R.T                             # camera looks down -z, y up
    return np.stack([512 + f * c[:, 0] / -c[:, 2], 512 - f * c[:, 1] / -c[:, 2]], 1)

def unpack(p):
    w = dict(zip(UNK, p[:3])); cams = {v: p[3 + 7 * i:10 + 7 * i] for i, v in enumerate(OBS)}
    return w, cams

def resid(p):
    w, cams = unpack(p); out = []
    for v, obs in OBS.items():
        pts = np.array([(s * w[P[n][0]], P[n][1], P[n][2]) for n, s, _, _ in obs])
        out.append((project(cams[v], pts) - np.array([(u, vv) for *_, u, vv in obs])).ravel())
    return np.concatenate(out)

def look(d, dist=9.0, target=(0, 0, 0.72), f=2000):
    d = np.array(d, float); d /= np.linalg.norm(d); pos = np.array(target) + d * dist
    zc = d; xc = np.cross((0, 0, 1), zc); xc /= np.linalg.norm(xc); yc = np.cross(zc, xc)
    R = np.stack([xc, yc, zc])                        # rows: camera axes in world
    return np.concatenate([Rotation.from_matrix(R).as_rotvec(), pos, [f]])

p0 = np.concatenate([[0.7, 0.66, 0.8]] + [look(INIT[v]) for v in OBS])
r = least_squares(resid, p0)
w, cams = unpack(r.x)
print('rms px', np.sqrt(np.mean(r.fun ** 2)).round(2), 'max', np.abs(r.fun).max().round(1))
print({k: round(v, 3) for k, v in w.items()})
for v, c in cams.items():
    R = Rotation.from_rotvec(c[:3]).as_matrix(); fwd = -R[2]
    print('view', v, 'pos', c[3:6].round(2), 'dist', np.linalg.norm(c[3:6] - (0, 0, 0.72)).round(2),
          'fwd', fwd.round(3), 'f px', round(c[6]), 'lens35', round(c[6] / 1024 * 36, 1))
np.save(__file__.replace('camfit.py', 'cams.npy'), r.x)
