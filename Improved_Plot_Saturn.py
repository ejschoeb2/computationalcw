import numpy as np
import matplotlib.pyplot as plt

data = np.loadtxt("titan_height_density.txt",skiprows=1)

altitude_data = data[:, 0]
density_data = data[:, 1]
 
# Physical constants 
G = 6.6743e-11          # gravitational constant, m^3 kg^-1 s^-2
M = 1.3452e23           # Titan mass, kg
M_Saturn = 5.683e26       # Saturn mass, kg
R = 2574e3              # Titan radius, m
J2 = 3.18e-5          # Approximate Titan J2 coefficient

# Titan orbit around Saturn
R_TS = 1.22e9         # Titan-Saturn distance (m)
T_titan = 15.95 * 24 * 3600     # Titan orbital period (s)
w_titan = 2*np.pi / T_titan  # Titan angular velocity (rad/s)

# Spacecraft properties
m = 2000                # spacecraft mass, kg
A = 14                  # spacecraft cross-sectional area, m^2
Cd = 1.2                # drag coefficient

def atmospheric_profile(z):
    """    Atmospheric density profile of Titan, loaded once at import.    """
    z = np.asarray(z, dtype=float)
    rho = np.interp(
        z,
        altitude_data,
        density_data,
        left=density_data[0],  # Altitudes lower than lower bound, set density as lowest given density
        right=0.0)    # Altitudes greater than upper band = 0
    return np.asarray(rho)

def state_deriv_spacecraft (t, z):
    """ Compute the derivative of the state vector for the Titan spacecraft trajectory.    """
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

def improved_state_deriv_spacecraft (t, z):
    """ Compute the derivative of the state vector for the Titan spacecraft trajectory.    """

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
    # Central Titan gravity
    ax_gravity = -G * M * x / r**3
    ay_gravity = -G * M * y / r**3

    # J2 correction
    factor = 3 * J2 * G* M * R**2 / (2 * r**5)

    ax_J2 = factor * x * (-1)
    ay_J2 = factor * y * (-1)

    # Titan location around Saturn
    theta_titan = w_titan * t
    xT = R_TS * np.cos(theta_titan)
    yT = R_TS * np.sin(theta_titan)

    # Spacecraft position relative Saturn
    x_SC = xT + x
    y_SC = yT + y

    r_SC = np.sqrt(x_SC**2 + y_SC**2)
    r_T = np.sqrt(xT**2 + yT**2)

    # Saturn pull on spacecraft
    ax_sat_sc = -G * M_Saturn * x_SC / r_SC**3
    ay_sat_sc = -G * M_Saturn * y_SC / r_SC**3

    # Saturn pull on Titan
    ax_sat_t = -G * M_Saturn * xT / r_T**3
    ay_sat_t = -G * M_Saturn * yT / r_T**3

    # Third-body perturbation
    ax_saturn = ax_sat_sc - ax_sat_t
    ay_saturn = ay_sat_sc - ay_sat_t

    # Aerodynamic-drag acceleration
    drag_factor = rho * Cd * A / (2 * m)
    ax_drag = -drag_factor * speed * u
    ay_drag = -drag_factor * speed * v

    # Total acceleration
    ax = ax_gravity + ax_J2 + ax_drag + ax_saturn
    ay = ay_gravity + ay_J2 + ay_drag + ay_saturn

    # State derivative: [x velocity, y velocity, x acceleration, y acceleration]
    dz = np.array([u, v, ax, ay])
    return dz

def solve_ivp (state_deriv, t0 , tmax , dt ,z0 ):
    """ Solve an initial value problem ( IVP ) for an ordinary differential equation ( ODE )    """
    # Set initial conditions
    t = np . array ([ t0 ])
    z = z0
    # Continue stepping until the end time is exceeded
    n =0
    while t[ n] <= tmax :

        # Obtain next state vector using one step of Runge-Kutta method
        znext = step_rk (state_deriv, t[n], dt, z[:,n])

        # Increment by one time step and append to the time axis
        t = np . append (t ,t [ -1]+ dt )
       
        # Append to the solution
        znext = znext [: , np . newaxis ]
        z = np . append (z , znext , axis =1)
        n = n +1
    return t , z

def step_rk (state_deriv, t, dt, z):
    k1 = state_deriv(t, z)
    k2 = state_deriv(t + dt/2, z + dt * k1/2)
    k3 = state_deriv(t + dt/2, z + dt * k2/2)
    k4 = state_deriv(t + dt, z + dt * k3)
    znext = z + 1/6 * dt * (k1 + 2*k2 + 2*k3+ k4)
    return znext

# Start time , end time , and time step in seconds
t0 = 0.0
tmax = 30000
dt = 1.0   
# Initial position
x0 = 12000e3       # m
y0 = 2000e3        # m
# Initial speed
U0 = 6500.0        # m/s
# Trial approach angle
beta_deg = 4.875
beta = np.radians(beta_deg)
u0 = -U0 * np.cos(beta)
v0 = U0 * np.sin(beta)
# Initial state as a column vector
z0 = np.array([[x0], [y0], [u0], [v0]])

# Run the solver
[t, z] = solve_ivp(state_deriv_spacecraft, t0, tmax, dt, z0,)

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

[t1, z1] = solve_ivp(state_deriv_spacecraft, t0, tmax, dt, z0,)
[t2, z2] = solve_ivp(improved_state_deriv_spacecraft, t0, tmax, dt, z0,)
plt.figure(figsize=(10,8))

plt.plot(
    z1[0,:]/1000,
    z1[1,:]/1000,
    label="Original model")

plt.plot(
    z2[0,:]/1000,
    z2[1,:]/1000,
    '--',
    label="Improved model")
theta = np.linspace(0,2*np.pi,500)

plt.plot(
    R*np.cos(theta)/1000,
    R*np.sin(theta)/1000,
    color='black',
    label='Titan')

plt.xlabel("x (km)")
plt.ylabel("y (km)")
plt.axis("equal")
plt.legend()
plt.grid()
plt.title("Trajectory Comparison")

plt.show()

alt1 = np.sqrt(z1[0,:]**2 + z1[1,:]**2) - R
alt2 = np.sqrt(z2[0,:]**2 + z2[1,:]**2) - R

plt.figure()

plt.plot(t1/3600,alt1/1000,
         label='Original')

plt.plot(t2/3600,alt2/1000,
         '--',
         label='Improved')

plt.xlabel('Time (hours)')
plt.ylabel('Altitude (km)')
plt.legend()
plt.grid()
plt.show()
