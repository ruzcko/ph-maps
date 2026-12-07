"""Walking distance along the street network from each city centre."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from shapely import box, transform

NO_WALK = {'motorway'}  # expressways: no pedestrians
NOT_DRAWN = {'footway', 'steps', 'path', 'cycleway', 'bridleway', 'track', 'pedestrian'}

def to_km(g, la, lo):
    """Lon/lat to km east/north of the centre."""
    k = np.cos(np.radians(la)) * 111.32
    return transform(g, lambda a: np.c_[(a[:, 0] - lo) * k, (a[:, 1] - la) * 110.57])

def reach(roads, la, lo, hw, hh, piece=0.03):
    """Split streets into ~30 m pieces. Returns (pieces, km from centre per piece, road class per piece)."""
    bx = box(-hw - 1, -hh - 1, hw + 1, hh + 1)
    lines = []
    for c, g in roads:
        if c in NOT_DRAWN or c in NO_WALK: continue
        g = to_km(g, la, lo)
        if g.intersects(bx): lines.append((c, np.asarray(g.coords)))
    snap = lambda p: (round(p[0] * 200), round(p[1] * 200))  # join ends within 5 m
    ids, E = {}, []
    for c, a in lines:
        A = ids.setdefault(snap(a[0]), len(ids)); B = ids.setdefault(snap(a[-1]), len(ids))
        E.append((A, B, np.hypot(*np.diff(a, axis=0).T).sum()))
    E = np.array(E); n = len(ids); i, j = E[:, 0].astype(int), E[:, 1].astype(int)
    G = coo_matrix((np.r_[E[:, 2], E[:, 2]] + 1e-6, (np.r_[i, j], np.r_[j, i])), shape=(n, n)).tocsr()
    # start at the node nearest the centre, within the largest connected network
    pts = np.array(list(ids)) / 200
    _, lab = connected_components(G, directed=False)
    dd = np.hypot(*pts.T); dd[lab != np.bincount(lab).argmax()] = np.inf
    d = dijkstra(G, indices=int(np.argmin(dd)), directed=False)
    P, D, CL = [], [], []
    for (c, a), (A, B, L) in zip(lines, E):
        dA, dB = d[int(A)], d[int(B)]
        if not (np.isfinite(dA) or np.isfinite(dB)): continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(a, axis=0).T))]
        m = max(1, int(L / piece)); t = np.linspace(0, L, m + 1)
        xy = np.c_[np.interp(t, s, a[:, 0]), np.interp(t, s, a[:, 1])]
        for k in range(m):
            mid = (t[k] + t[k + 1]) / 2
            P.append(xy[k:k + 2]); D.append(min(dA + mid, dB + L - mid)); CL.append(c)
    return P, np.array(D), CL
