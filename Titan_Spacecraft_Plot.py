import numpy as np
import matplotlib.pyplot as plt

data = np.loadtxt("titan_height_density.txt",skiprows=1)

altitude_data = data[:, 0]
density_data = data[:, 1]

 
#physical constants and spacecraft properties
G = 6.6743e-11          # gravitational constant, m^3 kg^-1 s^-2
M = 1.3452e23           # Titan mass, kg
R = 2574e3              # Titan radius, m

m = 2000                # spacecraft mass, kg
A = 14                  # spacecraft cross-sectional area, m^2
Cd = 1.2                # draf coefficient

def atmospheric_profile(z):
    """
    Atmospheric density profile of Titan, loaded once at import.
       
    Parameters
    ----------
    z : float or 1-D sequence of floats
        Altitude(s) in meters.

    Returns
    -------
    rho : ndarray
        Atmospheric density values in  kg/m^3 at corresponding altitudes.
    """

    z = np.asarray(z, dtype=float)
    rho = np.interp(
        z,
        altitude_data,
        density_data,
        left=density_data[0],  # Altitudes lower than lower bound, set density as lowest given density
        right=0.0    # Altitudes greater than upper band = 0
        )

    return np.asarray(rho)

def state_deriv_spacecraft (t, z):
    """
    Compute the derivative of the state vector for the Titan spacecraft trajectory.
    ----------
    t : float64 
    Time in seconds .
    z : numpy . ndarray
    State vector with [x, y, u, v], where:
        x, y are positions in m;
        u, v are velocities in m/s.
        
    returns
    -------
    dz : numpy . ndarray
    Derivative of the state vector .
    """

    # Extract the current state
    x = z[0]
    y = z[1]
    u = z[2]
    v = z[3]

    # Distance from Titan's centre
    r = np.sqrt(x**2 + y**2)

    # Altitude above Titan's surface
    altitude = r - R

    # Spacecraft speed
    speed = np.sqrt(u**2 + v**2)
    
    # Atmospheric density at the current altitude
    rho = atmospheric_profile(altitude).item()

    # Gravitational acceleration
    ax_gravity = -G * M * x / r**3
    ay_gravity = -G* M * y / r**3

    # Aerodynamic-drag acceleration
    drag_factor = rho * Cd * A / (2 * m)

    ax_drag = -drag_factor * speed * u
    ay_drag = -drag_factor * speed * v

    # Total acceleration
    ax = ax_gravity + ax_drag
    ay = ay_gravity + ay_drag

    # State derivative: [x velocity, y velocity, x acceleration, y acceleration]
    dz = np.array([u, v, ax, ay])

    return dz

def solve_ivp (state_deriv, t0 , tmax , dt ,z0, stop_condition=None):
    """
    Solve an initial value problem ( IVP ) for an ordinary differential equation ( ODE )
    Parameters
    ----------
    t0 : float64
    Start time .
    tmax : float64
    end time .
    dt : float64
    Time step .
    z0 : numpy . ndarray
    Initial state vector
    stop_condition : function, optional
    Called as stop_condition(t, z) after every step, where z is the newest
    state vector. If it returns True, the integration stops early.
    If None (default), the integration always runs to tmax.
    Returns
    -------
    t : numpy . ndarray
    Time axis .
    z : numpy . ndarray
    Solution as a matrix of state vectors .
    """
    # Set initial conditions. Results are collected in Python lists, which are
    # cheap to append to, and converted to arrays once at the end. (np.append
    # copies the whole array every step, which is very slow for long runs.)
    t_list = [t0]
    z_list = [np.asarray(z0, dtype=float).flatten()]

    # Continue stepping until the end time is exceeded
    while t_list[-1] <= tmax :

        # Obtain next state vector using one step of Runge-Kutta method
        znext = step_rk (state_deriv, t_list[-1], dt, z_list[-1])

        # Increment by one time step and append to the time axis and solution
        t_list.append(t_list[-1] + dt)
        z_list.append(znext)

        # Stop early if the caller's condition is met (e.g. atmosphere exit or impact)
        if stop_condition is not None and stop_condition(t_list[-1], znext):
            break

    # Time axis, and solution with one column per time step (same shape as before)
    t = np.array(t_list)
    z = np.array(z_list).T
    return t , z

def step_rk (state_deriv, t, dt, z):
    k1 = state_deriv(t, z)
    
    k2 = state_deriv(t + dt/2, z + dt * k1/2)
    
    k3 = state_deriv(t + dt/2, z + dt * k2/2)
    
    k4 = state_deriv(t + dt, z + dt * k3)
    
    znext = z + 1/6 * dt * (k1 + 2*k2 + 2*k3+ k4)
    
    return znext

# Demo: only runs when this file is run directly, not when another file imports it
if __name__ == "__main__":
    # Start time , end time , and time step in seconds
    t0 = 0.0
    tmax = 30000.0
    dt = 1.0
    # Initial position
    x0 = 12000e3       # m
    y0 = 2000e3        # m
    # Initial speed
    U0 = 6500.0        # m/s
    # Trial approach angle
    beta_deg = 2
    beta = np.radians(beta_deg)
    u0 = -U0 * np.cos(beta)
    v0 = U0 * np.sin(beta)
    # Initial state as a column vector
    z0 = np.array([[x0], [y0], [u0], [v0]])

    # Run the solver
    [t, z] = solve_ivp(state_deriv_spacecraft, t0, tmax, dt, z0,)

 # Start of Velocity Finding
    r = np.sqrt(z[0]**2 + z[1]**2)

    radial_velocity = (z[0]*z[2] + z[1]*z[3]) / r

    # Find apoapsis (radial velocity changes from positive to negative)
     indices = np.where(
    (radial_velocity[:-1] > 0) &
    (radial_velocity[1:] <= 0)
    )[0] 

if len(indices) == 0:
    print("Apoapsis not reached within simulation time.")
else:
    i = indices[0]

    # Linear interpolation to estimate exact apoapsis
    fraction = radial_velocity[i] / (
        radial_velocity[i] - radial_velocity[i+1]
    )

    # Interpolate velocity components
    u_apo = z[2, i] + fraction * (z[2, i+1] - z[2, i])
    v_apo = z[3, i] + fraction * (z[3, i+1] - z[3, i])

    # Calculate velocity magnitude
    velocity_apo = np.sqrt(u_apo**2 + v_apo**2)

    # Calculate apoapsis position and altitude
    x_apo = z[0, i] + fraction * (z[0, i+1] - z[0, i])
    y_apo = z[1, i] + fraction * (z[1, i+1] - z[1, i])

    r_apo = np.sqrt(x_apo**2 + y_apo**2)
    altitude_apo = r_apo - R
# End of velocity Finding

    # Plot result
    plt.figure()
    # Spacecraft trajectory
    plt.plot(z[0, :] / 1000, z[1, :] / 1000, label="Spacecraft trajectory")
    # Titan surface
    theta = np.linspace(0, 2*np.pi, 500)
    plt.plot(R * np.cos(theta) / 1000, R * np.sin(theta) / 1000, color="black", label="Titan")

    plt.xlabel("x, km")
    plt.ylabel("y, km")
    plt.axis("equal")
    plt.grid()
    plt.legend()
    plt.show()
