# Cat Pacman Game Requirements

## Game Overview
A Pacman-style game where a black cat with a red ribbon chases mice through a maze, collecting grains.

## Core Features

### Characters
1. Main Character (Cat)
   - Black cat with a red ribbon
   - Moves using arrow keys
   - Can eat grains and chase mice
   - Has 3 lives

2. Enemies (Mice)
   - 4 different colored mice (Red, Pink, Blue, Orange)
   - Each mouse has unique behavior pattern
   - Can eat the cat if not powered up

3. Collectibles
   - Regular grains (small dots)
   - Power grains (larger dots)
   - Power-up effect: Cat can eat mice temporarily

### Gameplay
1. Controls
   - Arrow keys for movement
   - No diagonal movement
   - Cat moves continuously in current direction

2. Maze
   - Classic Pacman-style maze layout
   - Walls that block movement
   - Special passages on sides for teleportation

3. Scoring
   - Regular grain: 10 points
   - Power grain: 50 points
   - Mouse eaten: 200 points

4. Game States
   - Start screen
   - Active gameplay
   - Game over screen
   - Win screen (when all grains collected)

### Visual Elements
1. Graphics
   - 2D pixel art style
   - Clear distinction between cat, mice, and grains
   - Animated cat movement (mouth opening/closing)
   - Animated mouse movement

2. UI Elements
   - Score display
   - Lives remaining
   - Current level
   - High score

### Technical Requirements
1. Performance
   - 60 FPS gameplay
   - Smooth movement
   - Responsive controls

2. Sound Effects
   - Cat movement sound
   - Grain collection sound
   - Mouse eating sound
   - Death sound
   - Power-up sound
   - Background music

3. Save System
   - High score persistence
   - Level progress tracking
