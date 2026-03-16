# Sprite Design Requirements

## Cat Sprite Requirements
- Size: 24x24 pixels (1.2x the cell size of 20 pixels)
- Format: PNG with transparency
- Design:
  - Black cat with green eyes
  - Cute, cartoonish style
  - Clear silhouette against dark background
  - Facing right in default pose
  - Should be recognizable at small size

## Mouse Sprite Requirements
- Size: 20x20 pixels (matches cell size)
- Format: PNG with transparency
- Colors needed:
  - Red mouse (leader)
  - Pink mouse (ambusher)
  - Blue mouse (random)
  - Orange mouse (scatter)
- Design:
  - Simple mouse silhouette
  - Visible ears and tail
  - Each color variant should be distinguishable
  - Should face the direction of movement
  - Frightened state: Blue tint overlay

## File Structure
```
sprites/
  ├── cat.png
  ├── mouse_red.png
  ├── mouse_pink.png
  ├── mouse_blue.png
  └── mouse_orange.png
```

## Technical Requirements
1. All sprites must have transparent backgrounds
2. Sprites should be crisp and clear at their intended size
3. Sprites should be visible against both light and dark backgrounds
4. Power-up states should be clearly distinguishable
5. Animation frames should be smooth and consistent
