# Sphere geometry helpers: dome angles <-> unit vectors and the angle between two directions.
import numpy as np


# Dome angles (theta from the top, phi azimuth, both in degrees) to x, y, z on the unit sphere
def sph2cart(theta_deg, phi_deg):
    t, p = np.radians(theta_deg), np.radians(phi_deg)
    return np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)


# Dome angles to the two other ways of giving a direction: u, v (the x and y of the unit vector) and azimuth and
# elevation in degrees as MATLAB's uv2azel defines them, sin(el) = v, tan(az) = u / w; the top of the dome is az = el = 0
def uv_azel(theta_deg, phi_deg):
    u, v, w = sph2cart(theta_deg, phi_deg)
    return u, v, np.degrees(np.arctan2(u, w)), np.degrees(np.arcsin(np.clip(v, -1, 1)))


# Angle in degrees between two directions on the sphere
def angular_distance(theta1, phi1, theta2, phi2):
    x1, y1, z1 = sph2cart(theta1, phi1)
    x2, y2, z2 = sph2cart(theta2, phi2)
    dot = np.clip(x1 * x2 + y1 * y2 + z1 * z2, -1, 1)  # clip: rounding can push it just past 1
    return np.degrees(np.arccos(dot))


# x, y, z (any length) back to dome angles in degrees: theta from the top, phi azimuth in [0, 360)
def cart2sph(x, y, z):
    r = np.sqrt(x * x + y * y + z * z)
    theta = np.degrees(np.arccos(np.clip(z / r, -1, 1)))
    phi = np.degrees(np.arctan2(y, x)) % 360
    return theta, phi
