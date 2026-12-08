"""
Step 5: find the approach angle beta that gives an apoapsis altitude of H = 9,000 km
after the first atmospheric pass, using the secant method.

Reuses state_deriv_spacecraft and solve_ivp from Titan_Spacecraft_Plot.py.
"""
import numpy as np

from Titan_Spacecraft_Plot import (G, M, R, altitude_data,
                                   state_deriv_spacecraft, solve_ivp)

# Mission parameters
X0 = 12000e3            # initial x position, m
Y0 = 2000e3             # initial y position, m
U0 = 6500.0             # initial speed, m/s
H_TARGET = 9000e3       # target apoapsis altitude, m
ATMOSPHERE_TOP = altitude_data[-1]   # highest altitude in the density data, m

# Simulation settings
DT = 1.0                # time step, s
T_MAX = 50000.0         # safety limit on simulation time, s


def initial_state(beta_deg):
    """
    Build the initial state vector for a given approach angle.

    Parameters
    ----------
    beta_deg : float
        Approach angle above the horizontal, in degrees.

    Returns
    -------
    z0 : numpy.ndarray
        Column vector [x, y, u, v] in m and m/s.
    """
    beta = np.radians(beta_deg)
    u0 = -U0 * np.cos(beta)     # moving towards Titan (negative x)
    v0 = U0 * np.sin(beta)
    return np.array([[X0], [Y0], [u0], [v0]])


def first_pass_stop(t, z):
    """
    Stop condition for the first atmospheric pass.

    Returns True when the spacecraft has hit the surface, or when it is above
    the atmosphere and moving away from Titan (i.e. it has finished its pass).

    Parameters
    ----------
    t : float
        Time, s (unused, but required by solve_ivp).
    z : numpy.ndarray
        State vector [x, y, u, v].
    """
    x, y, u, v = z
    altitude = np.sqrt(x**2 + y**2) - R
    moving_away = x * u + y * v > 0      # radial velocity is positive
    return altitude < 0 or (altitude > ATMOSPHERE_TOP and moving_away)


def orbital_elements(z):
    """
    Compute the orbital elements of the spacecraft from a single state,
    assuming only gravity acts from this point on.

    Parameters
    ----------
    z : numpy.ndarray
        State vector [x, y, u, v] in m and m/s.

    Returns
    -------
    energy : float
        Specific orbital energy, J/kg.
    a : float
        Semi-major axis, m.
    e : float
        Eccentricity.
    """
    x, y, u, v = z
    r = np.sqrt(x**2 + y**2)
    speed = np.sqrt(u**2 + v**2)
    GM = G * M

    energy = speed**2 / 2 - GM / r            # specific energy
    h = x * v - y * u                         # specific angular momentum
    a = -GM / (2 * energy)                    # semi-major axis
    e = np.sqrt(1 + 2 * energy * h**2 / GM**2)  # eccentricity
    return energy, a, e


def first_pass_outcome(beta_deg):
    """
    Simulate the first atmospheric pass for a given beta and classify the result.

    Parameters
    ----------
    beta_deg : float
        Approach angle, degrees.

    Returns
    -------
    outcome : str
        "captured", "crashed" (hit the surface on the first pass),
        "escaped" (not slowed enough to be captured) or
        "unfinished" (pass not complete by T_MAX).
    f : float or None
        Apoapsis altitude minus target altitude, m. Only set if captured.
    """
    t, z = solve_ivp(state_deriv_spacecraft, 0.0, T_MAX, DT,
                     initial_state(beta_deg), stop_condition=first_pass_stop)
    z_exit = z[:, -1]
    x, y = z_exit[0], z_exit[1]
    altitude = np.sqrt(x**2 + y**2) - R

    if altitude < 0:
        return "crashed", None
    if not first_pass_stop(t[-1], z_exit):
        return "unfinished", None

    energy, a, e = orbital_elements(z_exit)
    if energy >= 0:
        return "escaped", None

    r_apo = a * (1 + e)
    h_apo = r_apo - R
    return "captured", h_apo - H_TARGET


def apoapsis_error(beta_deg):
    """
    f(beta) = apoapsis altitude - target altitude, for use in the secant method.

    Parameters
    ----------
    beta_deg : float
        Approach angle, degrees.

    Returns
    -------
    f : float
        Apoapsis altitude minus target altitude, m.

    Raises
    ------
    ValueError
        If the spacecraft is not captured (crashes, escapes or is unfinished),
        because f(beta) has no value there.
    """
    outcome, f = first_pass_outcome(beta_deg)
    if outcome != "captured":
        raise ValueError(f"beta = {beta_deg:.5f} deg: {outcome}, so f(beta) is undefined")
    return f


def evaluate_angles(betas):
    """
    Run the first pass for each angle and report what happens.

    Parameters
    ----------
    betas : list of float
        Approach angles to try, degrees.

    Returns
    -------
    results : list of (beta, outcome, f) tuples
        See first_pass_outcome for the meaning of outcome and f.
    """
    results = []
    for beta in betas:
        outcome, f = first_pass_outcome(beta)
        results.append((beta, outcome, f))
    return results


def choose_starting_pair(results):
    """
    Pick the two best starting guesses for the secant method.

    Only captured angles can be used. The best pair has f values of opposite
    sign (one apoapsis too low, one too high), because the secant line then
    crosses zero between them. If no such pair exists, the two captured angles
    closest to the target are used instead.

    Parameters
    ----------
    results : list of (beta, outcome, f) tuples
        Output of evaluate_angles.

    Returns
    -------
    beta0, beta1 : float
        Starting guesses, degrees.

    Raises
    ------
    ValueError
        If fewer than two angles give a captured orbit. The message suggests
        which way to move the angles.
    """
    captured = [(b, f) for b, outcome, f in results if outcome == "captured"]

    if len(captured) < 2:
        crashed = [b for b, outcome, _ in results if outcome == "crashed"]
        escaped = [b for b, outcome, _ in results if outcome == "escaped"]
        hint = ""
        if crashed and escaped:
            hint = (f" The capture range lies between {max(crashed):.4f} and "
                    f"{min(escaped):.4f} deg: try angles in that gap.")
        elif crashed:
            hint = " All crashed: try larger (shallower) angles."
        elif escaped:
            hint = " All escaped: try smaller (steeper) angles."
        raise ValueError(f"Need at least two captured angles, got {len(captured)}." + hint)

    # Pairs with opposite-sign f, closest together in beta first
    opposite = [(abs(b1 - b0), b0, b1)
                for i, (b0, f0) in enumerate(captured)
                for b1, f1 in captured[i + 1:]
                if f0 * f1 < 0]
    if opposite:
        _, beta0, beta1 = min(opposite)
        return beta0, beta1

    # Otherwise the two closest to the target
    captured.sort(key=lambda pair: abs(pair[1]))
    return captured[0][0], captured[1][0]


def secant(f, x0, x1, tol, max_iter=20):
    """
    Find a root of f(x) = 0 using the secant method.

    Parameters
    ----------
    f : function
        Function of one variable.
    x0, x1 : float
        Two starting guesses.
    tol : float
        Stop when |f(x)| < tol.
    max_iter : int, optional
        Maximum number of iterations.

    Returns
    -------
    x : float
        Estimated root.
    history : list of (x, f(x)) tuples
        Every point evaluated, for reporting.
    """
    f0 = f(x0)
    f1 = f(x1)
    history = [(x0, f0), (x1, f1)]

    for _ in range(max_iter):
        if abs(f1) < tol:
            return x1, history
        if f1 == f0:
            raise ZeroDivisionError("Secant line is flat: f(x0) == f(x1)")

        # Where the straight line through the last two points crosses zero
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        f2 = f(x2)
        history.append((x2, f2))

        # Shift along: the last two points become the new pair
        x0, f0 = x1, f1
        x1, f1 = x2, f2

    raise RuntimeError(f"Secant method did not converge in {max_iter} iterations")


def find_beta(beta0, beta1, tol=1e3):
    """
    Find the approach angle that gives the target apoapsis altitude.

    Parameters
    ----------
    beta0, beta1 : float
        Starting guesses, degrees. Both must give a captured orbit.
    tol : float, optional
        Allowed apoapsis error, m (default 1 km).

    Returns
    -------
    beta : float
        Required approach angle, degrees.
    history : list of (beta, f) tuples
    """
    return secant(apoapsis_error, beta0, beta1, tol)


if __name__ == "__main__":
    # Approach angles to try, in degrees. Edit this list before running.
    # Angles that crash or escape are skipped; at least two must be captured.
    betas = [4.85, 4.87, 4.89, 4.91]

    # 1. Check every angle in the list
    print(f"{'beta (deg)':>10} | {'outcome':>10} | {'f (km)':>10}")
    results = evaluate_angles(betas)
    for b, outcome, f in results:
        f_text = f"{f / 1e3:+10.1f}" if f is not None else f"{'-':>10}"
        print(f"{b:10.5f} | {outcome:>10} | {f_text}")

    try:
        # 2. Pick the best two as starting guesses
        beta0, beta1 = choose_starting_pair(results)
        print(f"\nStarting secant method from {beta0:.5f} and {beta1:.5f} deg\n")

        # 3. Secant method
        beta, history = find_beta(beta0, beta1)

    except (ValueError, ZeroDivisionError, RuntimeError) as error:
        # Bad inputs or a secant step outside the capture range: explain, don't crash
        print(f"\nCould not find beta: {error}")

    else:
        print(f"{'Iteration':>9} | {'beta (deg)':>10} | {'f (km)':>10}")
        for n, (b, f) in enumerate(history):
            print(f"{n:>9} | {b:10.5f} | {f / 1e3:+10.1f}")
        print(f"\nRequired approach angle: beta = {beta:.5f} deg")
