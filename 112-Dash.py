from cmu_graphics import *
import math
import copy

'''
Feature list:
- Geometry Dash-like physics
    - Accurate jumping/falling mechanics
    - Accurate flying mechanics
    - Accurate collision mechanics
- Multiple levels
- Multiple different interactive menus
- Interactive UI
- Percentage tracker along with a level complete when the level is completed
- Sliding animations within the level
- Character customization
- Audio implementation

***For grading purposes***
    Cosmetic/UI portions can simply be accessed by clicking around on buttons.
Gameplay aspects can be tested in a dedicated 'Test Level' level, but there do
exist two other levels that have real gameplay. Noclip is not necessary, (the
test level should be able to beaten so long as you click like twice), but if
it is genuinely needed, commenting out lines 382-384 should do the trick.

**SIDE NOTE**
Sometimes, when I FIRST load the game and start playing a level, I get an MVC
violation error. I've already asked Marcus about this on Ed, and it seemed to run
fine for him, and he said that it wasn't an MVC violation. If this happens to you, 
just restart the game, and everything should work.
'''

class Button:
    def __init__(self, left, top, width, height, name, label=None, fill=None, border=None):
        self.left = left
        self.top = top
        self.width = width
        self.height = height
        self.label = label
        self.fill = fill
        self.border = border
        self.name = name

    def isInButton(self, x, y):
        return (self.left <= x <= self.left + self.width and
                self.top <= y <= self.top + self.height)
            
    def draw(self):
        drawRect(self.left, self.top, self.width, self.height, fill=self.fill,
                 border='black')
        if self.label != None:
            drawLabel(self.label, self.left + (self.width/2), 
                  self.top + (self.height/2))
                  
class Player:
    def __init__(self, top, gamemode, cube, ship, app): # player y should be the top
        self.gamemode = gamemode
        self.icon = cube
        self.ship = ship
        self.accel = 0.0015 * app.height
        self.velocity = 0
        self.terminalVelocity = (0.02) * app.height
        self.isFalling = False
        self.isFlying = False
        
        # cube hitbox
        if self.gamemode == 'cube' or self.gamemode == 'ship':
            cubeSize = app.blockSize
            self.hitboxL = app.width/2 - cubeSize/2
            self.hitboxT = top
            self.hitboxR = self.hitboxL + cubeSize
            self.hitboxB = self.hitboxT + cubeSize
        else: # this is temporary--if i add more game modes then this will be updated
            self.hitboxL = self.hitboxT = self.hitboxR = self.hitboxB = None
        
    def isOnGround(self, app):
        return True if self.hitboxB >= app.height else False
    
    def isOnBlock(self, app): # this also updates the player's hitbox as well
        for block in app.currentLevel.objects:
            if isinstance(block, Block):
                if self.hitboxL <= block.hitboxR and self.hitboxR >= block.hitboxL:
                    if self.hitboxB == block.hitboxT and self.isFalling == False: # if the bottom of the cube is on the top of the block and cube is stationary
                        self.hitboxB = block.hitboxT
                        self.hitboxT = self.hitboxB - app.blockSize
                        return True
                    elif (self.hitboxB >= block.hitboxT and self.hitboxT <= block.hitboxT
                          and self.isFalling == True):
                        self.hitboxB = block.hitboxT
                        self.hitboxT = self.hitboxB - app.blockSize
                        return True
        return False
        
    def drawCube(self, app):
        drawImage(self.icon, self.hitboxL, self.hitboxT, width=app.blockSize, height=app.blockSize)
    
    def drawShip(self, app):
        drawImage(self.icon, self.hitboxL + app.blockSize/4, self.hitboxT,
                  width=(1/2) * app.blockSize, height=(2/3) * app.blockSize)
        drawImage(self.ship, self.hitboxL, self.hitboxT, width=app.blockSize, height=app.blockSize)
        
    
    def fall(self, app):
        self.velocity += self.accel
        if abs(self.velocity) >= abs(self.terminalVelocity):
            self.velocity = self.terminalVelocity
        self.hitboxT += self.velocity
        self.hitboxB += self.velocity
        if self.isOnGround(app):
            self.velocity = 0
            self.hitboxT = app.height - app.blockSize
            self.hitboxB = app.height
            self.isFalling = False
        elif self.isOnBlock(app):
            self.velocity = 0
            self.isFalling = False
        if self.hitboxT <= 0:
            self.velocity = 0
            self.hitboxT = 0
            self.hitboxB = app.blockSize
    
    def fly(self, app):
        self.isFalling = False
        self.velocity -= self.accel # assuming acceleration doesn't get altered
        if abs(self.velocity) >= abs(self.terminalVelocity):
            self.velocity = -1 * self.terminalVelocity
        self.hitboxT += self.velocity
        self.hitboxB += self.velocity
        
        # checks to see if character is out of bounds
        if self.hitboxT <= 0:
            self.hitboxT = 0
            self.hitboxB = app.blockSize
            self.velocity = 0
        if self.hitboxB >= app.height:
            self.hitboxT = app.height - app.blockSize
            self.hitboxB = app.height
            self.velocity = 0
    
    def isColliding(self, thing):
        if isinstance(thing, Block):
            if self.isInsideBlock(thing): return True
        if isinstance(thing, Spike):
            if self.hitSpike(thing): return True
        return False
    
    def isInsideBlock(self, block):
        if (self.hitboxR >= block.hitboxL and block.hitboxR >= self.hitboxL
            and self.hitboxB > block.hitboxT and self.hitboxT < block.hitboxB):
            return True
    
    def hitSpike(self, spike):
        return (self.hitboxR >= spike.hitboxL and spike.hitboxR >= self.hitboxL
                and self.hitboxB >= spike.hitboxT and self.hitboxT <= spike.hitboxB)
    
    def hittingPortal(self, portal, app):
        if (self.hitboxR >= portal.hitboxL and portal.hitboxR >= self.hitboxL
            and self.hitboxB >= portal.hitboxT and self.hitboxT <= portal.hitboxB):
            if isinstance(portal, ShipPortal):
                self.gamemode = 'ship'
                self.accel = 0.001 * app.height
            elif isinstance(portal, CubePortal):
                self.gamemode = 'cube'
                self.accel = 0.0015 * app.height
                self.isFlying = False
                self.isFalling = True
            
        
class Spike:
    #spikes are equilateral triangles
    '''
    quick explanation on geometry dash spike hitboxes:
    they're very funny-shaped, and they're actually just a small rectangle that's
    placed near the top of triangle itself. google a geometry dash spike picture
    if you're curious, but through numerical methods, i determined that the
    top of that hitbox starts roughly 1/5 down the spike, and through asking AI,
    i found that the width is just the side length multiplied by 1 minus the
    where the desired position is on the spike
    '''
    def __init__(self, x, y, size, app, flip=False): # y value is the tip of the triangle for the spike, x is the left most point
        # flipping it turns the spike upside down
        self.size = size
        self.flipped = flip
        self.x = x + app.blockSize / 2
        self.y = y
            
        #hitbox
        height = (2/5) * self.size
        width = self.size * (1/5)
        self.hitboxL = self.x - width/2
        self.hitboxR = self.hitboxL + width
        if not self.flipped:
            self.hitboxT = self.y + (1/5) * self.size
            self.hitboxB = self.hitboxT + height
        else:
            self.hitboxT = self.y - (3/5) * self.size
            self.hitboxB = self.hitboxT - (1/5) * self.size
        
    def draw(self):
        if not self.flipped:
            points = [self.x, self.y,
                      self.x + self.size/2, self.y + self.size,
                      self.x - self.size/2, self.y + self.size]
            drawPolygon(*points, fill='black', border='white')
        else:
            points = [self.x, self.y,
                      self.x + self.size/2, self.y - self.size,
                      self.x - self.size/2, self.y - self.size]
            drawPolygon(*points, fill='black', border='white')
    
    def drawHitbox(self):
        height = (2/5) * self.size
        width = self.size * (1/5)
        drawRect(self.hitboxL, self.hitboxT, width, height, fill=None, border='red')
        
class Block:
    def __init__(self, left, top, size, app):
        self.size = size
        
        #hitbox
        self.hitboxL = left
        self.hitboxT = top
        self.hitboxR = self.hitboxL + self.size
        self.hitboxB = self.hitboxT + self.size

    def draw(self):
        drawRect(self.hitboxL, self.hitboxT, self.size, self.size, border='white', fill='black')
    
    def drawHitbox(self): #test functions
        drawRect(self.hitboxL, self.hitboxT, self.size, self.size, border='red', fill = None)

class Portal:
    def __init__(self, left, top, app):
        self.width = app.blockSize
        self.height = 3 * app.blockSize
        self.hitboxL = left
        self.hitboxR = self.hitboxL + self.width
        self.hitboxT = top
        self.hitboxB = self.hitboxT + self.height

    
class ShipPortal(Portal):
    def __init__(self, left, top, app):
        super().__init__(left, top, app)
        
    def draw(self): # temporarily, we're just going to draw a pink square
        drawRect(self.hitboxL, self.hitboxT, self.width, self.height, fill='purple', border='black')

class CubePortal(Portal):
    def __init__(self, left, top, app):
        super().__init__(left, top, app)
        
    def draw(self):
        drawRect(self.hitboxL, self.hitboxT, self.width, self.height, fill='lightGreen', border='black')
        
    
class Level:
    def __init__(self, objects, songUrl, app, name, menuScreenUrl):
        self.objects = objects
        self.gameSpeed = gameSpeed = 0.005 * app.width
        self.originalState = {'objects': copy.deepcopy(objects), 'gameSpeed': gameSpeed}
        self.song = Sound(songUrl)
        self.name = name
        self.percentage = 0
        self.bestPercentage = 0
        self.isCompleted = False
        self.paused = False
        self.menuScreenUrl = menuScreenUrl
        
    
    def resetLevel(self, app):
        self.objects = copy.deepcopy(self.originalState['objects'])
        self.gameSpeed = self.originalState['gameSpeed']
        self.song.play(restart=True)
        app.player.gamemode = 'cube'
        app.player.hitboxT = app.height - app.blockSize
        app.player.hitboxB = app.height
        app.player.accel = 0.0015 * app.height
        app.player.isFlying = False
        self.isCompleted = False
        self.paused = False
    
    def updatePercentage(self):
        originalObjects = self.originalState['objects']

        levelLength = originalObjects[-1].hitboxR
        currentPosition = self.objects[-1].hitboxR
        
        self.percentage = int((1 - (currentPosition / levelLength)) * 100)
        if self.percentage > self.bestPercentage:
            self.bestPercentage = self.percentage
        
        
    
    # for debugging purposes
    def __repr__(self):
        return self.name
    

def onAppStart(app):
    app.blockSize = .03 * app.width
    
    # loading icons/ships
    app.cubeIcons = loadCubeIcons() # dictionary
    app.shipIcons = loadShipIcons() # dictionary
    app.cubeNames = []
    for name in app.cubeIcons:
        app.cubeNames.append(name)
    app.shipNames = []
    for name in app.shipIcons:
        app.shipNames.append(name)
    
    # loading buttons
    app.startMenuButtons = loadMenuButtons(app)
    app.levelCompleteButtons = loadFinishButtons(app)
    app.levelSwitchButtons = loadLevelSwitchButtons(app)
    app.customizationButtons = loadCustomizationButtons(app)
    app.cubeIconButtons, app.shipIconButtons = loadIconButtons(app)
    
    # loading audio
    app.songs = loadGameSongs()
    app.startMenuSong = Sound(app.songs['Menu Theme'])
    app.crashSound = Sound(app.songs['Crash'])
    
    # play the menu song
    app.startMenuSong.play(restart=True, loop=True)
    
    # initializing player
    app.player = Player(app.height - app.blockSize, 'cube', app.cubeIcons['kosbieCube'],
                        app.shipIcons['defaultShip'], app)
    
    # Initializing levels
    app.oneTwelveMadness = Level(load112MadnessObjects(app), app.songs['Stereo Madness'],
                                 app, '112 Madness',
                                 'https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/blue-background.png')
    app.testLevel = Level(loadTestLevelObjects(app), app.songs['Diddy Blud'], app, 'Test Level',
                          'https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/red-background.png')
    app.deviousChallenge = Level(loadChallengeObjects(app), app.songs['67'], app,
                                 'Devious Challenge',
                                 'https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/green-background.png')
    app.currentLevel = None # this will be change this to none in the future when you have a menu screen
    app.levels = [app.oneTwelveMadness, app.deviousChallenge, app.testLevel]
    
    # initializing customization app menus
    app.cubeScreen = True
    app.shipScreen = False
    
    # Random other things
    app.background = 'lightBlue'
    app.stepsPerSecond = 60


#################
# IN GAME LOGIC #
#################
def game_onScreenActivate(app):
    app.startMenuSong.pause()
    app.currentLevel.resetLevel(app)

def game_redrawAll(app):
    if app.currentLevel.isCompleted:
        # This image was taken from the internet, and altered with AI tools
        completeScreen = "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/level-complete-screen.png"
        drawImage(completeScreen, app.width/4, app.height/5, width=app.width/2,
                  height=(3/5) * app.height, opacity=100)
        
    else:
        for item in app.currentLevel.objects:
            item.draw()
        if app.player.gamemode == 'cube':
            app.player.drawCube(app)
        elif app.player.gamemode == 'ship':
            app.player.drawShip(app)
    
    # drawing the percentage
    percent = app.currentLevel.percentage
    drawLabel(f'{percent}%', app.width/2, app.height / 20,
              size=25, fill='white', font='orbitron')
    

def game_onStep(app):
    if not app.currentLevel.paused:
        # playing the level/moving the objects across the screen
        # this loop also covers any possible collisions with other potential objects
        for item in app.currentLevel.objects:
            item.hitboxL -= app.currentLevel.gameSpeed
            item.hitboxR -= app.currentLevel.gameSpeed
            if isinstance(item, Spike):
                item.x -= app.currentLevel.gameSpeed
                
            # Commenting out the following lines of code turns on noclip
            if app.player.isColliding(item):
                app.crashSound.play()
                app.currentLevel.resetLevel(app)
            
            app.player.hittingPortal(item, app)
        
        # constantly update the level percentage
        app.currentLevel.updatePercentage()
        
        # if the level percentage gets to 100, then the level is completed.
        if app.currentLevel.percentage == 100: 
            app.currentLevel.isCompleted = True
            app.currentLevel.paused = True
        
        if (not (app.player.isOnGround(app) or app.player.isOnBlock(app) or app.player.isFlying == True)
            and (app.player.gamemode == 'cube' or app.player.gamemode == 'ship')):
            app.player.isFalling = True
        
        
        # this should always be happening (if the cube is falling, then it's falling)
        if app.player.isFalling:
            app.player.fall(app)
        
        # if the ship is flying, then it's flying
        if app.player.isFlying:
            app.player.fly(app)

def game_onKeyHold(app, keys):
    if not app.currentLevel.paused:
        if 'space' in keys or 'up' in keys or '\\' in keys:
            if (app.player.gamemode == 'cube' and 
                (app.player.isOnGround(app) or app.player.isOnBlock(app))
                and app.player.isFalling == False):
                app.player.isFalling = True
                app.player.velocity = -1 * (0.02) * app.height
            elif app.player.gamemode == 'ship':
                app.player.isFlying = True
            

def game_onKeyRelease(app, key):
    if app.player.gamemode == 'ship':
        app.player.isFlying = False
        app.player.isFalling = True
        

def game_onKeyPress(app, key):
    if key == 'escape':
        setActiveScreen('levels')
        app.currentLevel.song.pause()
        app.startMenuSong.play(loop=True, restart=True)


def game_onMousePress(app, mx, my):
    if app.currentLevel.isCompleted:
        for button in app.levelCompleteButtons:
            if button.isInButton(mx, my):
                app.currentLevel.song.pause()
                if button.name == 'menu':
                    app.startMenuSong.play(loop=True, restart=True)
                    setActiveScreen('levels')
                elif button.name == 'restart':
                    app.currentLevel.resetLevel(app)

########################
# INITIAL START SCREEN #
########################
def start_redrawAll(app):
    # THIS START SCREEN WAS AI GENERATED.
    startScreenUrl = "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/112-Dash-Title-Screen.png"
    drawImage(startScreenUrl, 0, 0, width=app.width, height=app.height)

def start_onMousePress(app, mouseX, mouseY):
    for button in app.startMenuButtons:
        if button.isInButton(mouseX, mouseY):
            if button.name == 'Play':
                setActiveScreen('levels')
                app.currentLevel = app.oneTwelveMadness
            elif button.name == 'Help':
                setActiveScreen('help')
            elif button.name == 'Icons':
                setActiveScreen('customization')


def start_onKeyPress(app, key):
    if key == 'space':
        setActiveScreen('levels')


###########################
# LEVEL SELECTION SCREENS #
###########################
def levels_onScreenActivate(app):
    if app.currentLevel == None:
        app.currentLevel = app.oneTwelveMadness

def levels_redrawAll(app):
    # The level images are AI-modified except for the back arrow in the top left
    # and also except for the percentage and level-title texts.
    drawImage(app.currentLevel.menuScreenUrl, 0, 0, width=app.width, height=app.height)
    drawPolygon((35/1280) * app.width, (60/720) * app.height,
                (85/1280) * app.width, (100/720) * app.height, 
                (85/1280) * app.width, (20/720) * app.height,
                fill='lightGreen', border='black')
    drawLabel(f'{app.currentLevel.bestPercentage}%', app.width/2,
              (530/720) * app.height, size=50, font='orbitron', fill='white')
    drawLabel(app.currentLevel.name, app.width/2, app.height/3,
              size=30, fill='white', font='orbitron')
    

def levels_onMousePress(app, mouseX, mouseY):
    i = app.levels.index(app.currentLevel)
    for button in app.levelSwitchButtons:
        if button.isInButton(mouseX, mouseY):
            if button.name == 'playLevel':
                setActiveScreen('game')
            elif button.name == 'backToMenu':
                setActiveScreen('start')
            elif button.name == 'scrollRight' and i < len(app.levels) - 1:
                i += 1
                app.currentLevel = app.levels[i]
            elif button.name == 'scrollLeft' and i > 0:
                i -= 1
                app.currentLevel = app.levels[i]

def levels_onKeyPress(app, key):
    i = app.levels.index(app.currentLevel)
    if key == 'escape':
        setActiveScreen('start')
    elif key == 'space':
        setActiveScreen('game')
    elif key == 'right' and i < len(app.levels) - 1:
        i += 1
        app.currentLevel = app.levels[i]
    elif key == 'left' and i > 0:
        i -= 1
        app.currentLevel = app.levels[i]
        
###############
# HELP SCREEN #
###############
def help_redrawAll(app):
    helpScreenUrl = 'https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/help-screen.png'
    drawImage(helpScreenUrl, 0, 0, width=app.width, height=app.height)
    drawPolygon((35/1280) * app.width, (60/720) * app.height,
                (85/1280) * app.width, (100/720) * app.height, 
                (85/1280) * app.width, (20/720) * app.height,
                fill='lightGreen', border='black')

def help_onMousePress(app, mouseX, mouseY):
    backButton = app.levelSwitchButtons[0]
    if backButton.isInButton(mouseX, mouseY):
        setActiveScreen('start')

def help_onKeyPress(app, key):
    if key == 'escape':
        setActiveScreen('start')
        
######################
# CUSTOMIZATION MENU #
######################
def customization_onScreenActivate(app):
    app.cubeScreen = True
    app.shipScreen = False

def customization_redrawAll(app):
    # I got all of these numbers from just analyzing the picture. They should
    # still be able to scale though
    iconWidth = (25/960) * app.width
    iconHeight = (25/540) * app.height
    iconSpacing = (7/960) * app.width
    left = (169/960) * app.width
    top = (308/540) * app.height
    
    previewLeft = app.width/2 - (37.5/960) * app.width
    previewTop = (110/540) * app.height
    previewWidth = (75/960) * app.width
    previewHeight = (75/540) * app.height
    
    # drawing the actual background screen
    customizationUrl = 'https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/customization-screen.png'
    drawImage(customizationUrl, 0, 0, width=app.width, height=app.height)
    
    if app.cubeScreen:
        for i in range(len(app.cubeNames)):
            name = app.cubeNames[i]
            cubeUrl = app.cubeIcons[name]
            
            # drawing the icons
            drawImage(cubeUrl, left + i * (iconSpacing + iconWidth), top,
                      width=iconWidth, height=iconHeight)
            
            # drawing the preview
            drawImage(app.player.icon, previewLeft, previewTop,
                      width=previewWidth, height=previewHeight)
            
    elif app.shipScreen:
        for i in range(len(app.shipNames)):
            name = app.shipNames[i]
            shipUrl = app.shipIcons[name]
            
            # drawing the ships
            drawImage(shipUrl, left + i * (iconSpacing + iconWidth), top,
                      width=iconWidth, height=iconHeight)
            
            # drawing the preview
            drawImage(app.player.icon, previewLeft + previewWidth/4, previewTop,
                      width=(1/2) * previewWidth, height=(2/3) * previewHeight)
            drawImage(app.player.ship, previewLeft, previewTop,
                      width=previewWidth, height=previewHeight)

def customization_onMousePress(app, mouseX, mouseY):
    for menuButton in app.customizationButtons:
        if menuButton.isInButton(mouseX, mouseY):
            if menuButton.name == 'backToMenu':
                setActiveScreen('start')
            elif menuButton.name == 'cube':
                app.cubeScreen = True
                app.shipScreen = False
            elif menuButton.name == 'ship':
                app.cubeScreen = False
                app.shipScreen = True
    if app.cubeScreen:
        for button in app.cubeIconButtons:
            if button.isInButton(mouseX, mouseY):
                name = button.name
                iconUrl = app.cubeIcons[name]
                app.player.icon = iconUrl
    elif app.shipScreen:
        for button in app.shipIconButtons:
            if button.isInButton(mouseX, mouseY):
                name = button.name
                shipUrl = app.shipIcons[name]
                app.player.ship = shipUrl

def customization_onKeyPress(app, key):
    if key == 'escape':
        setActiveScreen('start')

#########################
# LOADING OTHER OBJECTS #
#########################
def loadGameSongs():
    return {
            'Stereo Madness': "https://drive.google.com/file/d/10ivqOQTKTFJ26KW2tK_sJSB4KrmGAFoJ/view?usp=sharing",
            'Diddy Blud': "https://drive.google.com/file/d/1jEIQPyNozsspC2aVx3EZIyv-3dxpJJh2/view?usp=share_link",
            '67': "https://drive.google.com/file/d/1mEIFNjGpivZVE_Z9bcOagvlF1_Re0Dua/view?usp=sharing",
            'Menu Theme': "https://drive.google.com/file/d/1w0k91CG09DyNl-ewhi_9g4bBCSnaSQZM/view?usp=share_link",
            "Crash": "https://drive.google.com/file/d/1CCL70AvBi8mpxjwmMPHvp-_zD1tQlkxk/view?usp=share_link"
           }

def loadCubeIcons():
    return {
            'kosbieCube': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/kosbie.png",
            'mikeCube': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/mike.png",
            'kosbieCat': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/kosbie-cat.png",
            'youngMike': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/young-mike.png",
            'blueCube': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/blue-cube.png",
            'redCube': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/red-cube.png"
           }
           
def loadShipIcons():
    return {
            'defaultShip': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/refs/heads/main/default-ship.png",
            'creatureShip': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/creature-ship.png",
            'seahorseShip': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/seahorse-ship.png",
            'sharkShip': "https://raw.githubusercontent.com/chenalex1/112-Dash-Assets/master/shark-ship.png"
           }

###################
# LOADING BUTTONS #
###################
def loadMenuButtons(app):
    return [
            Button(app.width/4 - (0.07) * app.width,
                   app.height/2 + app.height/25 - app.height/10,
                   (0.14) * app.width, app.height/5, 'Icons'),
            Button(app.width/2 - app.width/10, app.height/2 - app.height/5,
                   (1/5) * app.width, (2/5) * app.height, 'Play'),
            Button((3/4) * app.width - (0.07) * app.width,
                   app.height/2 + app.height/25 - app.height/10,
                   (0.14) * app.width, app.height/5, 'Help')
            ]

def loadFinishButtons(app):
    return [
            Button((450 / 1280) * app.width - ((100/1280) * app.width) / 2,
                   (520 / 720) * app.height - ((100/720) * app.height) / 2,
                   (100/1280) * app.width, (100/720) * app.height, 'restart'),
            Button((825/1280) * app.width - ((100/1280) * app.width) / 2,
                   (520 / 720) * app.height - ((100/720) * app.height) / 2,
                   (100/1280) * app.width, (100/720) * app.height, 'menu')
            ]

def loadLevelSwitchButtons(app):
    return [
            Button((35/1280) * app.width, (20/720) * app.height, 
                    (50/1280) * app.width, (80/720) * app.height,
                    'backToMenu'),
            Button((1205/1280) * app.width, (420/720) * app.height,
                    (50/1280) * app.width, (80/720) * app.height,
                    'scrollRight'),
            Button((292/1280) * app.width, (140/720) * app.height,
                   (680/1280) * app.width, (210/720) * app.height,
                   'playLevel'),
            Button((36/960) * app.width, (320/540) * app.height, 
                   (32/960) * app.width, (55/540) * app.height,
                   'scrollLeft')
            ]

def loadCustomizationButtons(app):
    return [
            Button((17/960) * app.width, (10/540) * app.height,
                   (49/960) * app.width, (60/540) * app.height,
                   'backToMenu'),
            Button((435/960) * app.width, (200/540) * app.height,
                   (45/960) * app.width, (45/540) * app.height,
                   'cube'),
            Button((487/960) * app.width, (200/540) * app.height,
                   (45/960) * app.width, (45/540) * app.height,
                   'ship')
           ]

def loadIconButtons(app):
    iconWidth = (25/960) * app.width
    iconHeight = (25/540) * app.height
    iconSpacing = (7/960) * app.width
    left = (169/960) * app.width
    top = (308/540) * app.height
    
    cubeList = []
    shipList = []
    
    for i in range(len(app.cubeNames)):
        name = app.cubeNames[i]
        button = Button(left + i * (iconSpacing + iconWidth), top,
                        iconWidth, iconHeight, name)
        cubeList.append(button)
    
    for i in range(len(app.shipNames)):
        name = app.shipNames[i]
        button = Button(left + i * (iconSpacing + iconWidth), top,
                        iconWidth, iconHeight, name)
        shipList.append(button)
    
    return cubeList, shipList



##########
# LEVELS #
##########
def loadTestLevelObjects(app):
    block = app.blockSize
    top = app.height - block
    return  [
                Block(app.width, top, block, app),
                Spike(app.width + 10 * block, top, block, app),
                ShipPortal(app.width + 20 * block, app.height - 3 * block, app),
                Block(app.width + 30 * block, 8 * block, block, app),
                Spike(app.width + 30 * block, 10 * block, block, app, flip=True),
                CubePortal(app.width + 50 * block, app.height - 3 * block, app),
                
                # hidden object to end the level
                Spike(app.width + 50 * block, app.height, block, app)
            ]

def loadChallengeObjects(app):
    block = app.blockSize
    top = app.height - block
    return [
                Spike(app.width, top, block, app),
                Spike(app.width + 1 * block, top, block, app),
                Spike(app.width + 2 * block, top, block, app),
                Spike(app.width + 7 * block, top, block, app),
                Spike(app.width + 8 * block, top, block, app),
                Spike(app.width + 9 * block, top, block, app),
                Spike(app.width + 18 * block, top, block, app),
                Block(app.width + 19 * block, top - 2.8 * block, block, app),
                Spike(app.width + 19 * block, top - 0.8 * block, block, app, flip=True),
                Spike(app.width + 21 * block, top, block, app),
                Spike(app.width + 22 * block, top, block, app),
                Spike(app.width + 23 * block, top, block, app),
                Spike(app.width + 30 * block, top, block, app),
                Spike(app.width + 30.95 * block, top, block, app),
                Spike(app.width + 31.9 * block, top, block, app),
                Spike(app.width + 32.8 * block, top, block, app),
                Block(app.width + 33.6 * block, top, block, app),
                Spike(app.width + 35 * block, top, block, app),
                Spike(app.width + 36 * block, top, block, app),
                Spike(app.width + 37 * block, top, block, app),
                Spike(app.width + 38 * block, top, block, app),
                Block(app.width + 39 * block, top, block, app),
                Block(app.width + 39 * block, top - block, block, app),
                Spike(app.width + 39.4 * block, top - 2 * block, block, app),
                Spike(app.width + 40 * block, top, block, app),
                Spike(app.width + 41 * block, top, block, app),
                Block(app.width + 42 * block, top - 3 * block, block, app),
                Block(app.width + 42 * block, top - 2 * block, block, app),
                Block(app.width + 42 * block, top - block, block, app),
                Block(app.width + 42 * block, top, block, app),
                Spike(app.width + 42.4 * block, top - 4 * block, block, app),
                Spike(app.width + 43 * block, top, block, app),
                Spike(app.width + 44 * block, top, block, app),
                ShipPortal(app.width + 48 * block, top - 2 * block, app),
                Block(app.width + 60 * block, top, block, app),
                Block(app.width + 60 * block, top - block, block, app),
                Block(app.width + 60 * block, top - 2 * block, block, app),
                Block(app.width + 60 * block, top - 3 * block, block, app),
                Block(app.width + 60 * block, top - 4 * block, block, app),
                Block(app.width + 60 * block, top - 5 * block, block, app),
                Block(app.width + 60 * block, top - 6 * block, block, app),
                Block(app.width + 60 * block, top - 7 * block, block, app),
                Block(app.width + 60 * block, top - 8 * block, block, app),
                Block(app.width + 60 * block, top - 9 * block, block, app),
                Spike(app.width + 60 * block, top - 10 * block, block, app),
                Block(app.width + 60 * block, 0, block, app),
                Block(app.width + 60 * block, block, block, app),
                Block(app.width + 60 * block, 2 * block, block, app),
                Block(app.width + 60 * block, 3 * block, block, app),
                Block(app.width + 60 * block, 4 * block, block, app),
                Block(app.width + 60 * block, 5 * block, block, app),
                Spike(app.width + 60 * block, 7 * block, block, app, flip=True),
                Block(app.width + 70 * block, top, block, app),
                Block(app.width + 70 * block, top - block, block, app),
                Block(app.width + 70 * block, top - 2 * block, block, app),
                Spike(app.width + 70 * block, top - 3 * block, block, app),
                Block(app.width + 70 * block, 0, block, app),
                Block(app.width + 70 * block, block, block, app),
                Block(app.width + 70 * block, 2 * block, block, app),
                Block(app.width + 70 * block, 3 * block, block, app),
                Block(app.width + 70 * block, 4 * block, block, app),
                Block(app.width + 70 * block, 5 * block, block, app),
                Block(app.width + 70 * block, 6 * block, block, app),
                Block(app.width + 70 * block, 7 * block, block, app),
                Block(app.width + 70 * block, 8 * block, block, app),
                Block(app.width + 70 * block, 9 * block, block, app),
                Block(app.width + 70 * block, 10 * block, block, app),
                Block(app.width + 70 * block, 11 * block, block, app),
                Spike(app.width + 70 * block, 13 * block, block, app, flip=True),
                Block(app.width + 71 * block, 11 * block, block, app),
                Spike(app.width + 71 * block, 13 * block, block, app, flip=True),
                Block(app.width + 71 * block, top - 2 * block, block, app),
                Spike(app.width + 71 * block, top - 3 * block, block, app),
                Block(app.width + 72 * block, 11 * block, block, app),
                Spike(app.width + 72 * block, 13 * block, block, app, flip=True),
                Block(app.width + 72 * block, top - 2 * block, block, app),
                Spike(app.width + 72 * block, top - 3 * block, block, app),
                Block(app.width + 73 * block, 11 * block, block, app),
                Spike(app.width + 73 * block, 13 * block, block, app, flip=True),
                Block(app.width + 73 * block, top - 2 * block, block, app),
                Spike(app.width + 73 * block, top - 3 * block, block, app),
                Block(app.width + 74 * block, 11 * block, block, app),
                Spike(app.width + 74 * block, 13 * block, block, app, flip=True),
                Block(app.width + 74 * block, top - 2 * block, block, app),
                Spike(app.width + 74 * block, top - 3 * block, block, app),
                Block(app.width + 75 * block, 11 * block, block, app),
                Spike(app.width + 75 * block, 13 * block, block, app, flip=True),
                Block(app.width + 75 * block, top - 2 * block, block, app),
                Spike(app.width + 75 * block, top - 3 * block, block, app),
                Block(app.width + 76 * block, 11 * block, block, app),
                Spike(app.width + 76 * block, 13 * block, block, app, flip=True),
                Block(app.width + 76 * block, top - 2 * block, block, app),
                Spike(app.width + 76 * block, top - 3 * block, block, app),
                Block(app.width + 77 * block, 11 * block, block, app),
                Spike(app.width + 77 * block, 13 * block, block, app, flip=True),
                Block(app.width + 77 * block, top - 2 * block, block, app),
                Spike(app.width + 77 * block, top - 3 * block, block, app),
                Block(app.width + 78 * block, 11 * block, block, app),
                Spike(app.width + 78 * block, 13 * block, block, app, flip=True),
                Block(app.width + 78 * block, top - 2 * block, block, app),
                Spike(app.width + 78 * block, top - 3 * block, block, app),
                Block(app.width + 79 * block, 11 * block, block, app),
                Spike(app.width + 79 * block, 13 * block, block, app, flip=True),
                Block(app.width + 79 * block, top - 2 * block, block, app),
                Spike(app.width + 79 * block, top - 3 * block, block, app),
                Block(app.width + 80 * block, 11 * block, block, app),
                Spike(app.width + 80 * block, 13 * block, block, app, flip=True),
                Block(app.width + 80 * block, top - 2 * block, block, app),
                Spike(app.width + 80 * block, top - 3 * block, block, app),
                Block(app.width + 81 * block, 12 * block, block, app),
                Spike(app.width + 81 * block, 14 * block, block, app, flip=True),
                Block(app.width + 81 * block, top - 2 * block, block, app),
                Spike(app.width + 81 * block, top - 3 * block, block, app),
                Block(app.width + 82 * block, 12 * block, block, app),
                Spike(app.width + 82 * block, 14 * block, block, app, flip=True),
                Block(app.width + 82 * block, top - 2 * block, block, app),
                Spike(app.width + 82 * block, top - 3 * block, block, app),
                Block(app.width + 83 * block, 12 * block, block, app),
                Spike(app.width + 83 * block, 14 * block, block, app, flip=True),
                Block(app.width + 83 * block, top - 2 * block, block, app),
                Spike(app.width + 83 * block, top - 3 * block, block, app),
                Block(app.width + 84 * block, 12 * block, block, app),
                Spike(app.width + 84 * block, 14 * block, block, app, flip=True),
                Block(app.width + 84 * block, top - 2 * block, block, app),
                Spike(app.width + 84 * block, top - 3 * block, block, app),
                
                # hidden object to finish the level
                Block(app.width + 84 * block, app.height, block, app)
           ]

def load112MadnessObjects(app):
    block = app.blockSize
    top = app.height - block
    return [
            # First cube
            Spike(app.width, top, block, app),
            Spike(app.width + 10 * block, top, block, app),
            Spike(app.width + 11 * block, top, block, app),
            Block(app.width + 18 * block, top, block, app),
            Spike(app.width + 19 * block, top, block, app),
            Spike(app.width + 20 * block, top, block, app),
            Spike(app.width + 21 * block, top, block, app),
            Block(app.width + 22 * block, top, block, app),
            Block(app.width + 22 * block, top - block, block, app),
            Spike(app.width + 23 * block, top, block, app),
            Spike(app.width + 24 * block, top, block, app),
            Spike(app.width + 25 * block, top, block, app),
            Block(app.width + 26 * block, top, block, app),
            Block(app.width + 26 * block, top - block, block, app),
            Block(app.width + 26 * block, top - 2 * block, block, app),
            Spike(app.width + 40 * block, top, block, app),
            Spike(app.width + 41 * block, top, block, app),
            Block(app.width + 50 * block, top, block, app),
            Block(app.width + 51 * block, top, block, app),
            Block(app.width + 52 * block, top, block, app),
            Block(app.width + 53 * block, top, block, app),
            Spike(app.width + 54 * block, top, block, app),
            Spike(app.width + 55 * block, top, block, app),
            Spike(app.width + 56 * block, top, block, app),
            Spike(app.width + 57 * block, top, block, app),
            Block(app.width + 58 * block, top, block, app),
            Block(app.width + 59 * block, top, block, app),
            Block(app.width + 60 * block, top, block, app),
            Block(app.width + 61 * block, top, block, app),
            Block(app.width + 62 * block, top, block, app),
            Block(app.width + 63 * block, top, block, app),
            Spike(app.width + 63 * block, top - block, block, app),
            Block(app.width + 64 * block, top, block, app),
            Block(app.width + 65 * block, top, block, app),
            Block(app.width + 66 * block, top, block, app),
            Block(app.width + 67 * block, top, block, app),
            Block(app.width + 68 * block, top, block, app),
            Spike(app.width + 69 * block, top, block, app),
            Spike(app.width + 70 * block, top, block, app),
            Spike(app.width + 71 * block, top, block, app),
            Block(app.width + 72 * block, top, block, app),
            Block(app.width + 72 * block, top - block, block, app),
            Block(app.width + 73 * block, top - block, block, app),
            Block(app.width + 74 * block, top - block, block, app),
            Block(app.width + 75 * block, top - block, block, app),
            Spike(app.width + 75 * block, top - 2 * block, block, app),
            Spike(app.width + 76 * block, top - 2 * block, block, app),
            Block(app.width + 76 * block, top - block, block, app),
            Block(app.width + 77 * block, top - block, block, app),
            Block(app.width + 78 * block, top - block, block, app),
            Block(app.width + 79 * block, top - block, block, app),
            Block(app.width + 80 * block, top - block, block, app),
            Block(app.width + 81 * block, top - block, block, app),
            Block(app.width + 82 * block, top - block, block, app),
            Block(app.width + 82 * block, top, block, app),
            Spike(app.width + 83 * block, top, block, app),
            Spike(app.width + 84 * block, top, block, app),
            Spike(app.width + 85 * block, top, block, app),
            Spike(app.width + 92 * block, top, block, app),
            Spike(app.width + 93 * block, top, block, app),
            Block(app.width + 94 * block, top, block, app),
            Spike(app.width + 95 * block, top, block, app),
            Spike(app.width + 96 * block, top, block, app),
            Spike(app.width + 97 * block, top, block, app),
            Spike(app.width + 98 * block, top, block, app),
            Block(app.width + 98 * block, top - block, block, app),
            Block(app.width + 102 * block, top - 2 * block, block, app),
            Spike(app.width + 99 * block, top, block, app),
            Spike(app.width + 100 * block, top, block, app),
            Spike(app.width + 101 * block, top, block, app),
            Spike(app.width + 102 * block, top, block, app),
            Block(app.width + 106 * block, top - 3.1 * block, block, app),
            Spike(app.width + 106 * block, top - 4 * block, block, app),
            Spike(app.width + 103 * block, top, block, app),
            Spike(app.width + 104 * block, top, block, app),
            Spike(app.width + 105 * block, top, block, app),
            Block(app.width + 105 * block, top - block, block, app),
            Spike(app.width + 106 * block, top, block, app),
            Block(app.width + 115 * block, top, block, app),
            Spike(app.width + 116 * block, top, block, app),
            Spike(app.width + 117 * block, top, block, app),
            Spike(app.width + 118 * block, top, block, app),
            Block(app.width + 119 * block, top, block, app),
            Block(app.width + 119 * block, top - block, block, app),
            Spike(app.width + 120 * block, top, block, app),
            Spike(app.width + 121 * block, top, block, app),
            Spike(app.width + 122 * block, top, block, app),
            Block(app.width + 123 * block, top, block, app),
            Block(app.width + 123 * block, top - block, block, app),
            Block(app.width + 123 * block, top - 2 * block, block, app),
            Block(app.width + 124 * block, top - 2 * block, block, app),
            Block(app.width + 125 * block, top - 2 * block, block, app),
            Block(app.width + 126 * block, top - 2 * block, block, app),
            Spike(app.width + 126 * block, top - 3 * block, block, app),
            Block(app.width + 127 * block, top - 2 * block, block, app),
            Spike(app.width + 127 * block, top - 3 * block, block, app),
            Block(app.width + 128 * block, top - 2 * block, block, app),
            Spike(app.width + 128 * block, top - 3 * block, block, app),
            Block(app.width + 129 * block, top - 2 * block, block, app),
            Block(app.width + 130 * block, top - 2 * block, block, app),
            Block(app.width + 131 * block, top - 2 * block, block, app),
            Block(app.width + 132 * block, top - 2 * block, block, app),
            Block(app.width + 133 * block, top - 2 * block, block, app),
            Block(app.width + 134 * block, top - 2 * block, block, app),
            Block(app.width + 135 * block, top - 2 * block, block, app),
            Block(app.width + 135 * block, top - block, block, app),
            Block(app.width + 135 * block, top, block, app),
            Spike(app.width + 136 * block, top, block, app),
            Spike(app.width + 137 * block, top, block, app),
            Block(app.width + 138 * block, top - block, block, app),
            Block(app.width + 138 * block, top, block, app),
            Spike(app.width + 139 * block, top, block, app),
            Spike(app.width + 140 * block, top, block, app),
            Block(app.width + 141 * block, top, block, app),
            Spike(app.width + 142 * block, top, block, app),
            Spike(app.width + 143 * block, top, block, app),
            Spike(app.width + 144 * block, top, block, app),
            Spike(app.width + 145 * block, top, block, app),
            Spike(app.width + 151 * block, top, block, app),
            Spike(app.width + 152 * block, top, block, app),
            Block(app.width + 157 * block, top - 2 * block, block, app),
            Spike(app.width + 157 * block, top, block, app, flip=True),
            Spike(app.width + 158.75 * block, top, block, app),
            Spike(app.width + 159.75 * block, top, block, app),
            Block(app.width + 170 * block, top, block, app),
            Spike(app.width + 171 * block, top, block, app),
            Spike(app.width + 172 * block, top, block, app),
            Spike(app.width + 173 * block, top, block, app),
            Spike(app.width + 174 * block, top, block, app),
            Block(app.width + 174 * block, top - block, block, app),
            Spike(app.width + 175 * block, top, block, app),
            Spike(app.width + 176 * block, top, block, app),
            Spike(app.width + 177 * block, top, block, app),
            Spike(app.width + 178 * block, top, block, app),
            Block(app.width + 178 * block, top - 2 * block, block, app),
            Spike(app.width + 179 * block, top, block, app),
            Spike(app.width + 180 * block, top, block, app),
            Spike(app.width + 181 * block, top, block, app),
            Block(app.width + 182 * block, top - 3 * block, block, app),
            Spike(app.width + 182 * block, top, block, app),
            Spike(app.width + 183 * block, top, block, app),
            Spike(app.width + 184 * block, top, block, app),
            Spike(app.width + 185 * block, top, block, app),
            Block(app.width + 186 * block, top - 4 * block, block, app),
            Spike(app.width + 186 * block, top, block, app),
            Spike(app.width + 187 * block, top, block, app),
            Spike(app.width + 188 * block, top, block, app),
            Spike(app.width + 189 * block, top, block, app),
            Block(app.width + 190 * block, top, block, app),
            Block(app.width + 190 * block, top - block, block, app),
            Block(app.width + 190 * block, top - 2 * block, block, app),
            Block(app.width + 190 * block, top - 3 * block, block, app),
            Block(app.width + 190 * block, top - 4 * block, block, app),
            Block(app.width + 190 * block, top - 5 * block, block, app),
            Block(app.width + 190 * block, 0, block, app),
            Block(app.width + 190 * block, block, block, app),
            Block(app.width + 190 * block, 2 * block, block, app),
            Block(app.width + 190 * block, 3 * block, block, app),
            Block(app.width + 190 * block, 4 * block, block, app),
            Block(app.width + 190 * block, 5 * block, block, app),
            Block(app.width + 190 * block, 6 * block, block, app),
            Block(app.width + 190 * block, 7 * block, block, app),
            Block(app.width + 190 * block, 8 * block, block, app),
            Block(app.width + 191 * block, top - 5 * block, block, app),
            Block(app.width + 191 * block, 8 * block, block, app),
            Block(app.width + 192 * block, top - 5 * block, block, app),
            Block(app.width + 192 * block, 8 * block, block, app),
            Block(app.width + 193 * block, top - 5 * block, block, app),
            Block(app.width + 193 * block, 8 * block, block, app),
            Block(app.width + 194 * block, top - 5 * block, block, app),
            Block(app.width + 194 * block, 8 * block, block, app),
            Block(app.width + 195 * block, top - 5 * block, block, app),
            Block(app.width + 195 * block, 8 * block, block, app),
            Block(app.width + 196 * block, top - 5 * block, block, app),
            Block(app.width + 196 * block, 8 * block, block, app),
            Block(app.width + 197 * block, top - 5 * block, block, app),
            Block(app.width + 197 * block, 8 * block, block, app),
            Block(app.width + 198 * block, top - 5 * block, block, app),
            Block(app.width + 198 * block, 8 * block, block, app),
            Block(app.width + 199 * block, top - 5 * block, block, app),
            Block(app.width + 199 * block, 8 * block, block, app),
            Block(app.width + 200 * block, top - 5 * block, block, app),
            Block(app.width + 200 * block, 8 * block, block, app),
            Block(app.width + 201 * block, top - 5 * block, block, app),
            Block(app.width + 201 * block, 8 * block, block, app),
            Block(app.width + 202 * block, top - 5 * block, block, app),
            Block(app.width + 202 * block, 8 * block, block, app),
            Block(app.width + 203 * block, top - 5 * block, block, app),
            Block(app.width + 203 * block, 8 * block, block, app),
            Block(app.width + 204 * block, top - 5 * block, block, app),
            Block(app.width + 204 * block, 8 * block, block, app),
            Block(app.width + 205 * block, top - 5 * block, block, app),
            Block(app.width + 205 * block, 8 * block, block, app),
            Block(app.width + 206 * block, top - 5 * block, block, app),
            Block(app.width + 206 * block, 8 * block, block, app),
            Block(app.width + 207 * block, top - 5 * block, block, app),
            Block(app.width + 207 * block, 8 * block, block, app),
            Block(app.width + 208 * block, top - 5 * block, block, app),
            Block(app.width + 208 * block, 8 * block, block, app),
            Block(app.width + 209 * block, top - 5 * block, block, app),
            Block(app.width + 209 * block, 8 * block, block, app),
            Block(app.width + 210 * block, top - 5 * block, block, app),
            Block(app.width + 210 * block, 8 * block, block, app),
            Block(app.width + 211 * block, top - 5 * block, block, app),
            Block(app.width + 211 * block, 8 * block, block, app),
            Block(app.width + 212 * block, top - 5 * block, block, app),
            Block(app.width + 212 * block, 8 * block, block, app),
            Block(app.width + 213 * block, top - 5 * block, block, app),
            Block(app.width + 213 * block, 8 * block, block, app),
            Block(app.width + 213 * block, top - 4 * block, block, app),
            Block(app.width + 213 * block, top - 3 * block, block, app),
            Block(app.width + 213 * block, top - 2 * block, block, app),
            Block(app.width + 213 * block, top - block, block, app),
            Block(app.width + 213 * block, top, block, app),
            Block(app.width + 213 * block, 0, block, app),
            Block(app.width + 213 * block, block, block, app),
            Block(app.width + 213 * block, 2 * block, block, app),
            Block(app.width + 213 * block, 3 * block, block, app),
            Block(app.width + 213 * block, 4 * block, block, app),
            Block(app.width + 213 * block, 5 * block, block, app),
            Block(app.width + 213 * block, 6 * block, block, app),
            Block(app.width + 213 * block, 7 * block, block, app),
            Block(app.width + 213 * block, 8 * block, block, app),
            
            # Ship section
            ShipPortal(app.width + 213 * block, top - 8 * block, app),
            Block(app.width + 250 * block, top, block, app),
            Block(app.width + 250 * block, top - block, block, app),
            Block(app.width + 250 * block, top - 2 * block, block, app),
            Block(app.width + 250 * block, top - 3 * block, block, app),
            Block(app.width + 250 * block, top - 4 * block, block, app),
            Block(app.width + 250 * block, top - 5 * block, block, app),
            Block(app.width + 250 * block, top - 6 * block, block, app),
            Block(app.width + 250 * block, top - 7 * block, block, app),
            Block(app.width + 250 * block, top - 8 * block, block, app),
            Block(app.width + 250 * block, top - 9 * block, block, app),
            Spike(app.width + 250 * block, top - 10 * block, block, app),
            Block(app.width + 270 * block, 0, block, app),
            Block(app.width + 270 * block, block, block, app),
            Block(app.width + 270 * block, 2 * block, block, app),
            Block(app.width + 270 * block, 3 * block, block, app),
            Block(app.width + 270 * block, 4 * block, block, app),
            Block(app.width + 270 * block, 5 * block, block, app),
            Block(app.width + 270 * block, 6 * block, block, app),
            Block(app.width + 270 * block, 7 * block, block, app),
            Block(app.width + 270 * block, 8 * block, block, app),
            Block(app.width + 270 * block, 9 * block, block, app),
            Spike(app.width + 270 * block, 11 * block, block, app, flip=True),
            Block(app.width + 280 * block, top, block, app),
            Spike(app.width + 281 * block, top, block, app),
            Spike(app.width + 282 * block, top, block, app),
            Spike(app.width + 283 * block, top, block, app),
            Spike(app.width + 284 * block, top, block, app),
            Spike(app.width + 285 * block, top, block, app),
            Spike(app.width + 286 * block, top, block, app),
            Spike(app.width + 287 * block, top, block, app),
            Spike(app.width + 288 * block, top, block, app),
            Spike(app.width + 289 * block, top, block, app),
            Spike(app.width + 290 * block, top, block, app),
            Spike(app.width + 291 * block, top, block, app),
            Spike(app.width + 292 * block, top, block, app),
            Spike(app.width + 293 * block, top, block, app),
            Spike(app.width + 294 * block, top, block, app),
            Spike(app.width + 295 * block, top, block, app),
            Spike(app.width + 296 * block, top, block, app),
            Block(app.width + 297 * block, top, block, app),
            Block(app.width + 280 * block, 0, block, app),
            Spike(app.width + 281 * block, block, block, app, flip=True),
            Spike(app.width + 282 * block, block, block, app, flip=True),
            Spike(app.width + 283 * block, block, block, app, flip=True),
            Spike(app.width + 284 * block, block, block, app, flip=True),
            Spike(app.width + 285 * block, block, block, app, flip=True),
            Spike(app.width + 286 * block, block, block, app, flip=True),
            Spike(app.width + 287 * block, block, block, app, flip=True),
            Spike(app.width + 288 * block, block, block, app, flip=True),
            Spike(app.width + 289 * block, block, block, app, flip=True),
            Spike(app.width + 290 * block, block, block, app, flip=True),
            Spike(app.width + 291 * block, block, block, app, flip=True),
            Spike(app.width + 292 * block, block, block, app, flip=True),
            Spike(app.width + 293 * block, block, block, app, flip=True),
            Spike(app.width + 294 * block, block, block, app, flip=True),
            Spike(app.width + 295 * block, block, block, app, flip=True),
            Spike(app.width + 296 * block, block, block, app, flip=True),
            Block(app.width + 297 * block, 0, block, app),
            Block(app.width + 310 * block, top, block, app),
            Block(app.width + 310 * block, top - block, block, app),
            Block(app.width + 310 * block, top - 2 * block, block, app),
            Block(app.width + 310 * block, top - 3 * block, block, app),
            Block(app.width + 310 * block, top - 4 * block, block, app),
            Block(app.width + 310 * block, top - 5 * block, block, app),
            Spike(app.width + 310 * block, top - 6 * block, block, app),
            Block(app.width + 310 * block, 0, block, app),
            Block(app.width + 310 * block, block, block, app),
            Block(app.width + 310 * block, 2 * block, block, app),
            Block(app.width + 310 * block, 3 * block, block, app),
            Block(app.width + 310 * block, 4 * block, block, app),
            Block(app.width + 310 * block, 5 * block, block, app),
            Block(app.width + 310 * block, 6 * block, block, app),
            Block(app.width + 310 * block, 7 * block, block, app),
            Spike(app.width + 310 * block, 9 * block, block, app, flip=True),
            Block(app.width + 311 * block, top - 5 * block, block, app),
            Spike(app.width + 311 * block, top - 6 * block, block, app),
            Block(app.width + 311 * block, 7 * block, block, app),
            Spike(app.width + 311 * block, 9 * block, block, app, flip=True),
            Block(app.width + 312 * block, top - 5 * block, block, app),
            Spike(app.width + 312 * block, top - 6 * block, block, app),
            Block(app.width + 312 * block, 7 * block, block, app),
            Spike(app.width + 312 * block, 9 * block, block, app, flip=True),
            Block(app.width + 313 * block, top - 5 * block, block, app),
            Spike(app.width + 313 * block, top - 6 * block, block, app),
            Block(app.width + 313 * block, 7 * block, block, app),
            Spike(app.width + 313 * block, 9 * block, block, app, flip=True),
            Block(app.width + 314 * block, top - 5 * block, block, app),
            Spike(app.width + 314 * block, top - 6 * block, block, app),
            Block(app.width + 314 * block, 7 * block, block, app),
            Spike(app.width + 314 * block, 9 * block, block, app, flip=True),
            Block(app.width + 315 * block, top - 5 * block, block, app),
            Spike(app.width + 315 * block, top - 6 * block, block, app),
            Block(app.width + 315 * block, 7 * block, block, app),
            Spike(app.width + 315 * block, 9 * block, block, app, flip=True),
            Block(app.width + 316 * block, top - 5 * block, block, app),
            Spike(app.width + 316 * block, top - 6 * block, block, app),
            Block(app.width + 316 * block, 7 * block, block, app),
            Spike(app.width + 316 * block, 9 * block, block, app, flip=True),
            Block(app.width + 317 * block, top - 5 * block, block, app),
            Spike(app.width + 317 * block, top - 6 * block, block, app),
            Block(app.width + 317 * block, 7 * block, block, app),
            Spike(app.width + 317 * block, 9 * block, block, app, flip=True),
            Block(app.width + 318 * block, 7 * block, block, app),
            Spike(app.width + 318 * block, 9 * block, block, app, flip=True),
            Block(app.width + 319 * block, 7 * block, block, app),
            Spike(app.width + 319 * block, 9 * block, block, app, flip=True),
            Block(app.width + 320 * block, 7 * block, block, app),
            Spike(app.width + 320 * block, 9 * block, block, app, flip=True),
            Block(app.width + 321 * block, 7 * block, block, app),
            Spike(app.width + 321 * block, 9 * block, block, app, flip=True),
            Block(app.width + 322 * block, 7 * block, block, app),
            Spike(app.width + 322 * block, 9 * block, block, app, flip=True),
            Block(app.width + 323 * block, 7 * block, block, app),
            Spike(app.width + 323 * block, 9 * block, block, app, flip=True),
            Block(app.width + 324 * block, 7 * block, block, app),
            Spike(app.width + 324 * block, 9 * block, block, app, flip=True),
            Block(app.width + 325 * block, 7 * block, block, app),
            Spike(app.width + 325 * block, 9 * block, block, app, flip=True),
            Block(app.width + 318 * block, top - 5 * block, block, app),
            Block(app.width + 319 * block, top - 5 * block, block, app),
            Block(app.width + 320 * block, top - 5 * block, block, app),
            Block(app.width + 321 * block, top - 5 * block, block, app),
            Block(app.width + 322 * block, top - 5 * block, block, app),
            Block(app.width + 323 * block, top - 5 * block, block, app),
            Block(app.width + 324 * block, top - 5 * block, block, app),
            Block(app.width + 325 * block, top - 5 * block, block, app),
            Block(app.width + 325 * block, top, block, app),
            Block(app.width + 325 * block, top - block, block, app),
            Block(app.width + 325 * block, top - 2 * block, block, app),
            Block(app.width + 325 * block, top - 3 * block, block, app),
            Block(app.width + 325 * block, top - 4 * block, block, app),
            Block(app.width + 325 * block, 0, block, app),
            Block(app.width + 325 * block, block, block, app),
            Block(app.width + 325 * block, 2 * block, block, app),
            Block(app.width + 325 * block, 3 * block, block, app),
            Block(app.width + 325 * block, 4 * block, block, app),
            Block(app.width + 325 * block, 5 * block, block, app),
            Block(app.width + 325 * block, 6 * block, block, app),
            CubePortal(app.width + 325 * block, top - 8.5 * block, app),
            
            # 2nd Cube
            Block(app.width + 340 * block, top, block, app),
            Spike(app.width + 341 * block, top, block, app),
            Spike(app.width + 342 * block, top, block, app),
            Spike(app.width + 343 * block, top, block, app),
            Spike(app.width + 344 * block, top, block, app),
            Block(app.width + 344 * block, top - block, block, app),
            Spike(app.width + 345 * block, top, block, app),
            Spike(app.width + 346 * block, top, block, app),
            Spike(app.width + 347 * block, top, block, app),
            Block(app.width + 348 * block, top - 2 * block, block, app),
            Spike(app.width + 348 * block, top, block, app),
            Spike(app.width + 349 * block, top, block, app),
            Spike(app.width + 350 * block, top, block, app),
            Spike(app.width + 351 * block, top, block, app),
            Block(app.width + 352 * block, top - 3 * block, block, app),
            Spike(app.width + 352 * block, top, block, app),
            Spike(app.width + 353 * block, top, block, app),
            Spike(app.width + 354 * block, top, block, app),
            Spike(app.width + 355 * block, top, block, app),
            Block(app.width + 355 * block, top - 2 * block, block, app),
            Spike(app.width + 356 * block, top, block, app),
            Spike(app.width + 357 * block, top, block, app),
            Spike(app.width + 358 * block, top, block, app),
            Block(app.width + 359 * block, top - 3 * block, block, app),
            Spike(app.width + 359 * block, top, block, app),
            Spike(app.width + 360 * block, top, block, app),
            Spike(app.width + 361 * block, top, block, app),
            Spike(app.width + 362 * block, top, block, app),
            Spike(app.width + 363 * block, top, block, app),
            Block(app.width + 363 * block, top - 4 * block, block, app),
            Spike(app.width + 364 * block, top, block, app),
            Spike(app.width + 365 * block, top, block, app),
            Spike(app.width + 366 * block, top, block, app),
            Spike(app.width + 367 * block, top, block, app),
            Spike(app.width + 368 * block, top, block, app),
            Spike(app.width + 369 * block, top, block, app),
            Block(app.width + 369 * block, top - 2 * block, block, app),
            Spike(app.width + 370 * block, top, block, app),
            Spike(app.width + 371 * block, top, block, app),
            Spike(app.width + 372 * block, top, block, app),
            Spike(app.width + 373 * block, top, block, app),
            Spike(app.width + 374 * block, top, block, app),
            Block(app.width + 374 * block, top - block, block, app),
            Spike(app.width + 375 * block, top, block, app),
            Spike(app.width + 376 * block, top, block, app),
            Spike(app.width + 385 * block, top, block, app),
            Spike(app.width + 386 * block, top, block, app),
            Spike(app.width + 391 * block, top, block, app),
            Spike(app.width + 392 * block, top, block, app),
            Block(app.width + 405 * block, top, block, app),
            Spike(app.width + 406 * block, top, block, app),
            Spike(app.width + 407 * block, top, block, app),
            Spike(app.width + 408 * block, top, block, app),
            Block(app.width + 409 * block, top, block, app),
            Block(app.width + 409 * block, top - block, block, app),
            Spike(app.width + 410 * block, top, block, app),
            Spike(app.width + 411 * block, top, block, app),
            Block(app.width + 418 * block, top, block, app),
            Block(app.width + 418 * block, top - block, block, app),
            Block(app.width + 418 * block, top - 4 * block, block, app),
            Spike(app.width + 418 * block, top - 2 * block, block, app, flip=True),
            Block(app.width + 425 * block, top, block, app),
            Block(app.width + 425 * block, top - block, block, app),
            Block(app.width + 425 * block, top - 4 * block, block, app),
            Spike(app.width + 425 * block, top - 2 * block, block, app, flip=True),
            Spike(app.width + 432 * block, top, block, app),
            Spike(app.width + 433 * block, top, block, app),
            Spike(app.width + 434 * block, top, block, app),
            
            # hidden finishing object
            Block(app.width + 434 * block, app.height + app.blockSize + 10,
                  block, app)
           ]

def main():
    runAppWithScreens(initialScreen='start', width=960, height=540)

main()