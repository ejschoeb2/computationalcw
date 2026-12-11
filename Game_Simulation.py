import pygame
import sys
import sqlite3
import hashlib
import numpy as np
data = np.loadtxt("titan_height_density.txt",skiprows=1)

#initialise system and variables
pygame.init()
altitude_data = data[:, 0]
density_data = data[:, 1]
global username
username = ""
m = 2000                # spacecraft mass, kg
A = 14                  # spacecraft cross-sectional area, m^2
Cd = 1.2                # drag coefficient

# Start time , end time , and time step in seconds
t0 = 0.0
tmax = 30000
dt = 1.0   

# Initial position
x0 = 12000e3       # m
y0 = 2000e3        # m
# Initial speed
U0 = 6500.0        # m/s

#create window
screen_width = 800
screen_height = 500
screen = pygame.display.set_mode((screen_width, screen_height))

#define background images
menu_bg = pygame.image.load("Comp_images/menu_bg.jpg")
menu_bg = pygame.transform.scale(menu_bg, (800, 500))
blue_bg = pygame.image.load("Comp_images/scoreboard_bg.jpg")
blue_bg = pygame.transform.scale(blue_bg, (800, 500))
scoreboard_bg = pygame.image.load("Comp_images/scoreboard_bg.jpg")
scoreboard_bg = pygame.transform.scale(scoreboard_bg, (800, 500))

#define images for spacecraft, planet and explosion
spacecraft = pygame.image.load("Comp_images/spacecraft.png").convert_alpha()
spacecraft = pygame.transform.scale(spacecraft, (40, 40))
titan = pygame.image.load("Comp_images/titan.png").convert_alpha()
titan = pygame.transform.scale(titan, (100, 100))
explosion = pygame.image.load("Comp_images/explosion.png").convert_alpha()
explosion = pygame.transform.scale(explosion, (50, 50))

#For displaying text onscreen
def draw_text(text, textcol, x, y, size):
    font = pygame.font.Font("freesansbold.ttf", size)
    txt = font.render(text, True, textcol)
    screen.blit(txt, (x,y))

#Button class
class Button():
    def __init__(self, x, y, image, scale):
        width = image.get_width()
        height = image.get_height()
        self.image = pygame.transform.scale(image, (int(width * scale), int(height * scale)))
        self.rect = self.image.get_rect()
        self.rect.topleft = (x,y)
        self.clicked = False

    def draw(self):
        action = False
        # get mouse position
        pos = pygame.mouse.get_pos()
        # check mouse over and clicked conditions
        if self.rect.collidepoint(pos): # is mouse position colliding with the rectangle of the button?
            if pygame.mouse.get_pressed()[0] == 1 and self.clicked == False:
                self.clicked = True
                action = True
        if pygame.mouse.get_pressed()[0] == 0:
                    self.clicked = False
        #draw button on screen
        screen.blit(self.image, (self.rect.x, self.rect.y))
        return action
    

button_img = pygame.image.load("Comp_images/button.png").convert_alpha() #load button image
#define button instances for menu
button1 = Button(100, 200, button_img, 0.25)
button2 = Button(300, 200, button_img, 0.25)
button3 = Button(500, 200, button_img, 0.25)
backtomenu = Button(10, 10, button_img, 0.15)

#function for user input of text
def entertext(input):
    base_font = pygame.font.Font(None, 32)
    user_text = '' 
    color = pygame.Color((90, 90, 90))
    input_rect = pygame.Rect(200, 200, 140, 32) 
    
    while True: 
        if backtomenu.draw():
            menu()
        for event in pygame.event.get(): 
            if event.type == pygame.QUIT: 
                pygame.quit() 
                sys.exit() 
            # check if a key is pressed on the keyboard
            if event.type == pygame.KEYDOWN:   
                if event.key == pygame.K_BACKSPACE: 
                    user_text = user_text[:-1]
                elif event.key == pygame.K_RETURN:
                    return user_text
                else: 
                    user_text += event.unicode
 
        # update the render of the text
        screen.blit(scoreboard_bg, (0,0))
        pygame.draw.rect(screen, color, input_rect)   
        text_surface = base_font.render(user_text, True, (255, 255, 255)) 
        #display updated text onto screen 
        screen.blit(text_surface, (input_rect.x+5, input_rect.y+5)) 
        input_rect.w = max(100, text_surface.get_width()+10) 
        draw_text(input,(250,250,250),100,150,40 )
        pygame.display.flip()

#create or connect to SQLite database for user profiles
def sql_connection():
    conn = sqlite3.connect('Compcw.db')
    cursor = conn.cursor()

    # Create Players table
    create_table = """
    CREATE TABLE IF NOT EXISTS Players (
        playerID INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL);"""
    cursor.execute(create_table)
    conn.commit() #execute command

    # Create PlayerScores table
    create_table = """
    CREATE TABLE IF NOT EXISTS PlayerScores (
        scoreID INTEGER PRIMARY KEY AUTOINCREMENT,
        playerID INTEGER NOT NULL,
        score INTEGER NOT NULL,
        FOREIGN KEY (playerID) REFERENCES Players(playerID));"""
    cursor.execute(create_table)
    conn.commit() #execute command
    conn.close()

# function to register a new user
def register():
    pygame.display.set_caption("Register")
    username = entertext("register username") #userinput for username
    screen.blit(scoreboard_bg, (0,0))

    #checks if username already exists
    conn = sqlite3.connect('Compcw.db')
    sql_connection()
    cursor = conn.cursor()
    exists = cursor.execute("""SELECT DISTINCT * FROM Players WHERE username = (?);""",
                            (username,)).fetchall() 
    while exists != []:
       draw_text("Username already exists", (250, 250, 250), 200, 200, 20)
       username = entertext("register username") 
       exists = cursor.execute("""SELECT DISTINCT * FROM Players WHERE username = (?);""",
                               (username,)).fetchall() 

    valid = False
    while valid != True:
        draw_text("Password must contain at least one uppercase letter, one lowercase letter, one digit, and be at least 4 characters long.", (250, 250, 250), 200, 200, 20)
        password = entertext("register password")
        screen.blit(scoreboard_bg, (0,0))
        #validation for password
        if (any(x.isupper() for x in password) and any(x.islower() for x in password) 
        and any(x.isdigit() for x in password) and len(password) >= 4):
            valid = True

    #hashing the password- Initializing the sha256() method and storing password as an 8 byte stream
    password = password.encode(encoding="utf-8")
    sha256 = hashlib.sha256()
    # Passing the byte stream as an argument
    sha256.update(password) 
    password_hash = sha256.hexdigest()

    #inserts new username and hashed password, incrementing the playerID
    cursor.execute("""INSERT INTO Players(playerID,username,password) VALUES (NULL,?,?)""",
                       (username,password_hash))
    # Get the playerID of the newly created player
    playerID = cursor.execute("""SELECT playerID FROM Players WHERE username = ?""", (username,)).fetchone()[0]
    cursor.execute(""" INSERT INTO PlayerScores(playerID, score)VALUES (?, ?) """, (playerID, 0))

    draw_text("Account created successfully!", (250, 250, 250), 200, 200, 20) 
    conn.commit()
    conn.close()

# function to log in an existing user
def login():
    global username
    pygame.display.set_caption("Login")
    conn = sqlite3.connect('Compcw.db')
    sql_connection()
    cursor = conn.cursor()
    screen.blit(scoreboard_bg, (0,0))

    #userinput for login username
    username_check = entertext("login username")
    #checks if the username exists
    rows = cursor.execute("""SELECT password FROM Players WHERE username = (?);""",
                          (username_check,)).fetchall() 
    conn.commit()
    conn.close()

    if rows == []: # if username does not exist in database
        screen.blit(scoreboard_bg, (0,0))
        draw_text("username or password is wrong",(250, 250, 250), 200,200,20)
        pygame.display.flip()
        pygame.event.pump()
        pygame.time.delay(2 * 1000)
        return "N/A"
    else:
        password = entertext("login password")
        screen.blit(scoreboard_bg, (0,0))
    
        checkpass = password.encode(encoding="utf-8") #check if password matches stored hash
        sha256 = hashlib.sha256()
        sha256.update(checkpass) 
        checkpass = sha256.hexdigest()
        if rows[0][0] == checkpass: # if password matches stored hash, login successful
            screen.blit(scoreboard_bg, (0,0))
            draw_text("Login successful!",(250, 250, 250), 200,200,20)
            username = username_check
            pygame.display.flip()
            pygame.event.pump()
            pygame.time.delay(2 * 1000)
            return username
        else: # if password does not match stored hash, login unsuccessful
            screen.blit(scoreboard_bg, (0,0))
            draw_text("username or password is wrong",(250, 250, 250), 200,200,20)
            pygame.display.flip()
            pygame.event.pump()
            pygame.time.delay(2 * 1000)
            return "N/A"

# function to update the score of a player in the database
def update_score(score):
    if username != "":
        conn = sqlite3.connect('Compcw.db')
        cursor = conn.cursor()

        #get previous highest score of player
        cursor.execute("""SELECT PlayerID FROM Players WHERE username = ?""", (username,))
        player_id = cursor.fetchone()[0]
        cursor.execute("SELECT score FROM PlayerScores WHERE PlayerID = ?",(player_id,))
        result = cursor.fetchone()

        if result is None:
            cursor.execute(
                "INSERT INTO PlayerScores(playerID, score) VALUES (?, ?)",
                (player_id, score))
        else:
            current_score = result[0]
            if score > current_score:
                cursor.execute(
                    "UPDATE PlayerScores SET score = ? WHERE PlayerID = ?",
                    (score, player_id))

            # update score if higher than current one
            if score > current_score:
                cursor.execute("""UPDATE PlayerScores SET score = ? WHERE PlayerID = ?""", (score, player_id))
            conn.commit()
            conn.close()

# function to display the scoreboard
def display_scoreboard():
    screen.blit(scoreboard_bg, (0, 0))
    conn = sqlite3.connect('Compcw.db')
    run = True
    cursor = conn.cursor()
    draw_text("Scoreboard",(250, 250, 250), 200,40,40)

    rows = cursor.execute("""
        SELECT Players.username, PlayerScores.score 
        FROM Players INNER JOIN PlayerScores ON Players.playerID = PlayerScores.playerID
        ORDER BY PlayerScores.score DESC
        LIMIT 5 """).fetchall()
    conn.commit()
    conn.close()

    while run:
        screen.blit(scoreboard_bg, (0, 0))
        draw_text("TOP 5 SCORES", (255,255,255),250, 40, 40)
        draw_text("Rank",(255,255,255),120, 120, 25)
        draw_text("Username",(255,255,255),250, 120, 25)
        draw_text("Score",(255,255,255),500, 120, 25)
        y = 170

        for rank, row in enumerate(rows, start=1):
            username = row[0]
            score = row[1]

            draw_text(str(rank),(255,255,255),120, y, 25)
            draw_text(username,(255,255,255),250, y, 25)
            draw_text(str(score),(255,255,255),500, y, 25)
            y += 50

        if backtomenu.draw():
            menu()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        pygame.display.update()

# function to display the main menu
def menu():
    run = True
    sql_connection()
    while run:
        screen.blit(menu_bg, (0,0))
        # display menu text
        draw_text("Menu", (250, 250, 250), 275, 50, 100)
        draw_text("Register", (250, 250, 250), 100, 350, 30)
        draw_text("Login", (250, 250, 250), 300, 350, 30)
        draw_text("Game", (250, 250, 250), 500, 350, 30)
        pygame.display.set_caption("Menu")
        menu_mouse_pos = pygame.mouse.get_pos()

        # checking if any button is clicked
        if button1.draw():
            register()
        if button2.draw():
            global username
            username = login()
        if button3.draw():
            simulation()
       
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                pygame.quit()
                sys.exit()
        pygame.display.update()

    
#code for visual simulation of the trajectory of spacecraft
def simulation():
    pygame.display.set_caption("Game Mode")
    sql_connection()

    # user input for simulation parameters
    beta_deg = float(entertext("Enter beta value")) # Approach angle
    beta = np.radians(beta_deg)
    planet = entertext("Enter planet name")

    # Initial state 
    u0 = -U0 * np.cos(beta)
    v0 = U0 * np.sin(beta)
    z0 = np.array([[x0], [y0], [u0], [v0]])

    # initialize variables for simulation
    collide = False
    run = True
    x,y,i = 0,0,0
    G = 6.6743e-11          # gravitational constant, m^3 kg^-1 s^-2

    match planet.lower():
        case "mercury":
            M = 3.3011e23           # Mercury mass, kg
            R = 2439.7e3            # Mercury mean radius, m

        case "venus":
            M = 4.8675e24           # Venus mass, kg
            R = 6051.8e3            # Venus mean radius, m

        case "earth":
            M = 5.9722e24           # Earth mass, kg
            R = 6371.0e3            # Earth mean radius, m

        case "mars":
            M = 6.4171e23           # Mars mass, kg
            R = 3389.5e3            # Mars mean radius, m

        case "jupiter":
            M = 1.8982e27           # Jupiter mass, kg
            R = 69911e3             # Jupiter mean radius, m

        case "saturn":
            M = 5.6834e26           # Saturn mass, kg
            R = 58232e3             # Saturn mean radius, m

        case "uranus":
            M = 8.6810e25           # Uranus mass, kg
            R = 25362e3             # Uranus mean radius, m

        case "neptune":
            M = 1.02413e26          # Neptune mass, kg
            R = 24622e3             # Neptune mean radius, m

        case "titan":
            M = 1.3452e23           # Titan mass, kg
            R = 2574e3              # Titan mean radius, m

        case "moon":
            M = 7.342e22            # Moon mass, kg
            R = 1737.4e3            # Moon mean radius, m

    [t, z] = solve_ivp(state_deriv_spacecraft, t0, tmax, dt, z0, G,M,R) # Run the solver
    x = z[0, :]
    y = z[1, :]



    # Centre of screen (Titan location)
    cx = screen_width // 2
    cy = screen_height // 2

    # Determine maximum distance from Titan
    max_r = np.max(np.sqrt(x**2 + y**2))
    # Add small margin
    max_r *= 1.1

    # Same scale in x and y (matches plt.axis("equal"))
    scale = min(screen_width/(2*max_r),screen_height/(2*max_r))

    trajectory_points = []
    for k in range(len(x)):
        screen_x = int(cx + x[k]*scale)
        # Invert y because pygame y-axis points downward
        screen_y = int(cy - y[k]*scale)
        trajectory_points.append((screen_x, screen_y))

    while run:
        screen.blit(blue_bg, (0,0))
        draw_text(f"Logged in as: {username}",(250,250,250), 500,10,20)

        # Check if the spacecraft has reached the end of the trajectory
        if i >= len(trajectory_points):
            length_trajectory = i
            player_score = score(x, y, z, G, M, R, length_trajectory)
            update_score(player_score)
            display_scoreboard()
        # Draw complete trajectory
        pygame.draw.lines(screen,(0,255,0),False,trajectory_points,2)

        # Display spacecraft and Titan images at current position
        spacecraft_pos = trajectory_points[i]
        titan_pos = (cx - titan.get_width()//2,cy - titan.get_height()//2)
        screen.blit(titan, titan_pos)
        screen.blit(spacecraft, (spacecraft_pos[0] - spacecraft.get_width()//2, spacecraft_pos[1] - spacecraft.get_height()//2))

        pygame.time.delay(1)  # Delay to control the speed of the animation

        # Check for collision with Titan
        spacecraft_rect = spacecraft.get_rect(topleft=spacecraft_pos)
        titan_rect = titan.get_rect(topleft=titan_pos)
        if spacecraft_rect.colliderect(titan_rect):
            collide = True
            length_trajectory = i
            screen.blit(explosion, spacecraft_pos)
            draw_text("Collision with Titan!", (255, 0, 0), 200, 200, 40)
            pygame.display.flip()
            pygame.time.delay(2000)  # Delay to show the explosion and message
            player_score = score(x, y, z, G, M, R, length_trajectory)
            update_score(player_score)
            display_scoreboard()
        
        #checking if any button is clicked
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                pygame.quit()
                sys.exit()
        i += 1
        pygame.display.update()

# function to calculate the score based on performance of the spacecraft trajectory
def score(x, y, z, G, M, R, length_trajectory):
    r_final = np.sqrt(x[-1]**2 + y[-1]**2)
    v_final = np.sqrt(
        z[2,-1]**2 +
        z[3,-1]**2)
    print(length_trajectory)

    if length_trajectory == 0:
        score = 0
        result = "Crashed immediately"
    elif length_trajectory < 1000:
        score = 50
        result = "Some Flight, but not enough"
    else:
        score = 100
        result = "Good Flight"
    return score

def atmospheric_profile(z):
    """ Atmospheric density profile of Titan, loaded once at import.    """
    z = np.asarray(z, dtype=float)
    rho = np.interp( z,
        altitude_data,
        density_data,
        left=density_data[0],  # Altitudes lower than lower bound, set density as lowest given density
        right=0.0)    # Altitudes greater than upper band = 0

    return np.asarray(rho)

def state_deriv_spacecraft (t, z , G , M , R ):
    """    Compute the derivative of the state vector for the Titan spacecraft trajectory."""
    # Extract the current state
    x = z[0]
    y = z[1]
    u = z[2]
    v = z[3]

    r = np.sqrt(x**2 + y**2) # Distance from planet's centre
    altitude = r - R # Altitude above planet's surface
    speed = np.sqrt(u**2 + v**2) # Spacecraft speed
    rho = atmospheric_profile(altitude).item() # Atmospheric density at the current altitude

    # Gravitational acceleration
    ax_gravity = -G * M * x / r**3
    ay_gravity = -G* M * y / r**3

    drag_factor = rho * Cd * A / (2 * m) # Aerodynamic-drag acceleration

    ax_drag = -drag_factor * speed * u
    ay_drag = -drag_factor * speed * v

    # Total acceleration
    ax = ax_gravity + ax_drag
    ay = ay_gravity + ay_drag

    # State derivative: [x velocity, y velocity, x acceleration, y acceleration]
    dz = np.array([u, v, ax, ay])
    return dz

def solve_ivp (state_deriv, t0 , tmax , dt ,z0,G,M,R ):
    """ Solve an initial value problem ( IVP ) for an ordinary differential equation ( ODE )    """
    # Set initial conditions
    t = np . array ([ t0 ])
    z = z0
    # Continue stepping until the end time is exceeded
    n =0
    while t[ n] <= tmax :
        znext = step_rk (state_deriv, t[n], dt, z[:,n], G, M, R) # Obtain next state vector using one step of Runge-Kutta method        
        t = np . append (t ,t [ -1]+ dt ) # Increment by one time step and append to the time axis
       
        # Append to the solution
        znext = znext [: , np . newaxis ]
        z = np . append (z , znext , axis =1)
        n = n +1
    return t , z

def step_rk (state_deriv, t, dt, z , G , M , R ):
    k1 = state_deriv(t, z, G, M, R)
    k2 = state_deriv(t + dt/2, z + dt * k1/2, G, M, R)
    k3 = state_deriv(t + dt/2, z + dt * k2/2, G, M, R)
    k4 = state_deriv(t + dt, z + dt * k3, G, M, R)
    znext = z + 1/6 * dt * (k1 + 2*k2 + 2*k3+ k4)
    return znext

# main program code
run = True
while run:
    #changes screen to menu
    menu()
    pygame.quit()
