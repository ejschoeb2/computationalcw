"""
Step 6: using the beta found in step 5, continue the trajectory with no
circularisation burn and find where (and if) the spacecraft hits Titan's surface.

Reuses solve_ivp and state_deriv_spacecraft (Titan_Spacecraft_Plot.py) and
find_beta / initial_state (find_beta.py).
"""
import numpy as np
import matplotlib.pyplot as plt

from Titan_Spacecraft_Plot import R, state_deriv_spacecraft, solve_ivp
from find_beta import find_beta, initial_state, ATMOSPHERE_TOP, DT

T_MAX_IMPACT = 2.0e6    # give up if no impact after this long, s (about 23 days)


def impact_stop(t, z):
    """
    Stop condition for impact: True once the spacecraft is below the surface.

    Parameters
    ----------
    t : float
        Time, s (unused, but required by solve_ivp).
    z : numpy.ndarray
        State vector [x, y, u, v].
    """
    x, y = z[0], z[1]
    return np.sqrt(x**2 + y**2) - R < 0


def simulate_to_impact(beta_deg, t_max=T_MAX_IMPACT, dt=DT):
    """
    Simulate the full trajectory for a given beta until impact or t_max.

    Parameters
    ----------
    beta_deg : float
        Approach angle, degrees.
    t_max : float, optional
        Maximum simulation time, s.
    dt : float, optional
        Time step, s.

    Returns
    -------
    t : numpy.ndarray
        Time axis, s.
    z : numpy.ndarray
        States [x, y, u, v], one column per time step.
    """
    return solve_ivp(state_deriv_spacecraft, 0.0, t_max, dt,
                     initial_state(beta_deg), stop_condition=impact_stop)


def find_impact(t, z):
    """
    Locate the surface impact point, if there is one.

    The last time step is just below the surface, so the exact crossing is
    found by linear interpolation between the last two steps.

    Parameters
    ----------
    t, z : numpy.ndarray
        Output of simulate_to_impact.

    Returns
    -------
    impact : dict or None
        Keys: "t" (s), "x", "y" (m), "angle" (deg, anticlockwise from the
        +x axis), "speed" (m/s). None if the spacecraft never hit the surface.
    """
    altitude = np.sqrt(z[0]**2 + z[1]**2) - R
    if altitude[-1] >= 0:
        return None

    # Fraction of the last step at which altitude reached exactly zero
    frac = altitude[-2] / (altitude[-2] - altitude[-1])
    z_hit = z[:, -2] + frac * (z[:, -1] - z[:, -2])
    t_hit = t[-2] + frac * (t[-1] - t[-2])

    x, y, u, v = z_hit
    return {"t": t_hit, "x": x, "y": y,
            "angle": np.degrees(np.arctan2(y, x)),
            "speed": np.sqrt(u**2 + v**2)}


def find_first_apoapsis(z):
    """
    Index of the first apoapsis: the first local maximum of distance from
    Titan's centre (the spacecraft starts by falling inwards).

    Parameters
    ----------
    z : numpy.ndarray
        States [x, y, u, v], one column per time step.

    Returns
    -------
    index : int or None
        Column index of the first apoapsis, or None if there is none.
    """
    r = np.sqrt(z[0]**2 + z[1]**2)
    peaks = np.where((r[1:-1] > r[:-2]) & (r[1:-1] >= r[2:]))[0] + 1
    return peaks[0] if len(peaks) else None


def count_atmosphere_passes(z):
    """
    Number of times the spacecraft enters the atmosphere.

    Parameters
    ----------
    z : numpy.ndarray
        States [x, y, u, v], one column per time step.
    """
    inside = np.sqrt(z[0]**2 + z[1]**2) - R < ATMOSPHERE_TOP
    return int(np.sum(inside[1:] & ~inside[:-1]))


def plot_trajectory(z, apo_index, impact, beta_deg, filename=None):
    """
    Plot the trajectory with Titan, the top of the atmosphere, the first
    apoapsis and the impact point marked.

    Parameters
    ----------
    z : numpy.ndarray
        States [x, y, u, v], one column per time step.
    apo_index : int or None
        Column index of the first apoapsis.
    impact : dict or None
        Output of find_impact.
    beta_deg : float
        Approach angle, degrees (for the title).
    filename : str, optional
        If given, the figure is also saved to this file.
    """
    theta = np.linspace(0, 2 * np.pi, 500)
    fig, ax = plt.subplots(figsize=(7, 7))

    ax.fill(R * np.cos(theta) / 1e3, R * np.sin(theta) / 1e3,
            color="tab:orange", alpha=0.4, label="Titan")
    top = R + ATMOSPHERE_TOP
    ax.plot(top * np.cos(theta) / 1e3, top * np.sin(theta) / 1e3,
            "k--", linewidth=0.8, label="Top of atmosphere (2,200 km)")
    ax.plot(z[0] / 1e3, z[1] / 1e3, linewidth=1, label="Spacecraft trajectory")

    if apo_index is not None:
        ax.plot(z[0, apo_index] / 1e3, z[1, apo_index] / 1e3, "s",
                color="tab:green", markersize=8, label="First apoapsis")
    if impact is not None:
        ax.plot(impact["x"] / 1e3, impact["y"] / 1e3, "X",
                color="tab:red", markersize=10, label="Surface impact")

    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    ax.set_title(f"Trajectory for β = {beta_deg:.5f}°")
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    if filename:
        fig.savefig(filename, dpi=300)
    return fig


if __name__ == "__main__":
    # Step 5: find beta (starting guesses either side of the target)
    beta, _ = find_beta(4.87, 4.89)
    print(f"Approach angle: beta = {beta:.5f} deg")

    # Step 6: continue the same trajectory until impact
    t, z = simulate_to_impact(beta)

    apo = find_first_apoapsis(z)
    if apo is not None:
        r_apo = np.sqrt(z[0, apo]**2 + z[1, apo]**2)
        print(f"First apoapsis: t = {t[apo]:.0f} s, altitude = {(r_apo - R) / 1e3:.1f} km, "
              f"(x, y) = ({z[0, apo] / 1e3:.1f}, {z[1, apo] / 1e3:.1f}) km")

    print(f"Atmospheric passes: {count_atmosphere_passes(z)}")

    impact = find_impact(t, z)
    if impact is None:
        print(f"No impact within {T_MAX_IMPACT:.0f} s")
    else:
        print(f"IMPACT at t = {impact['t']:.0f} s ({impact['t'] / 3600:.1f} h)")
        print(f"  Titan-centred coordinates: x = {impact['x'] / 1e3:.1f} km, "
              f"y = {impact['y'] / 1e3:.1f} km")
        print(f"  Angle from +x axis: {impact['angle']:.2f} deg, "
              f"impact speed: {impact['speed']:.1f} m/s")

    plot_trajectory(z, apo, impact, beta, filename="trajectory_impact.png")
    plt.show()
