# PROJECT: FIH — Fish, Index, Hunt

Implementation amendments approved after this original brief: fishing uses an
interactive Q/W/E/R shake sequence, shortened by higher lure speed. Bosses are
hooked through fishing with preferred bait; every reel has a centered one-second Ready
pause; rarer fish fill progress more slowly and move more actively, with resilience
calming that movement. Boss line breaks return to fishing for a fresh bite, and
completed regional indices offer Proceed / Stay here after saving the unlock.
These replace the original direct-challenge and three-attempt Game Over/retry
requirements below. See `REMAINING_PHASES_VALIDATION.md` for execution evidence.

Act as a senior Python and Pygame game developer. Help me develop a complete 2D fishing adventure RPG for my college final project.

## 1. Existing Project Assets

The project folder already contains a complete asset library, JSON databases, reusable Python modules, documentation, and preview scripts.

Before implementing anything:

- Inspect the entire project directory.
- Read all README files, particularly `README_MASTER.md`, `README_UI_V4.md`, `README_VERTICAL_REELING.md`, and `README_ENVIRONMENT_V3.md`.
- Understand the existing asset manifests, JSON databases, animation frames, map layouts, and helper modules.
- Reuse existing assets and functional code whenever possible.
- Identify broken references, inconsistencies, outdated mechanics, and missing dependencies.
- Do not unnecessarily regenerate, rename, delete, or replace existing assets.
- Treat the latest V4 specifications as authoritative when older documentation conflicts with them.

## 2. Technical Requirements

- Use Python and Pygame only, together with Python standard library modules.
- Do not introduce additional game engines or third-party frameworks.
- Use object-oriented programming and modular architecture.
- Use delta time for movement and animations.
- Maintain a consistent 60 FPS target.
- Use a 480 × 270 internal resolution with nearest-neighbor scaling.
- Support a 1440 × 810 default window resolution.
- Load assets using reliable relative paths.
- Cache images, sounds, and animations instead of loading them every frame.
- Use JSON for persistent player progress.
- Keep the code understandable for a college student defending the project.

## 3. Game Identity

**Title:** FIH — Fish, Index, Hunt

**Genre:** 2D fishing adventure RPG

**Art direction:**
- Terraria-inspired side-view perspective.
- Simple, chunky pixel art.
- Warm cinnamon coastal UI palette.
- Distinct regional environments.
- Use the existing V4 artwork.
- Do not redesign the game into a different art style.

The game combines fishing, equipment progression, fish collection, and legendary fish encounters.

## 4. Main Gameplay Loop

1. Enter a fishing region.
2. Walk to a fishing location.
3. Cast the equipped fishing rod.
4. Wait for a fish to bite.
5. Successfully reel in the fish.
6. Register the fish in the index.
7. Sell fish to earn gold.
8. Purchase stronger fishing rods and optional bait.
9. Complete all regular fish entries.
10. Challenge and capture the regional legendary fish.
11. Complete the regional index.
12. Unlock the next region.

## 5. Regions and Level Progression

The game contains five progressive fishing regions and a separate final boss encounter.

| Level | Region | Boss |
|---|---|---|
| 1 | Balaring Harbor | Ancient Catfish |
| 2 | Banago Coast | Coral Guardian |
| 3 | Sipalay Shores | Moonlight Jellyfish |
| 4 | Patag Highlands | Thunder Eel |
| 5 | Mambulac Depths | Phantom Shark |
| Final Boss | The Abyss | Abyssal Serpent |

Each region contains five regular fish and one legendary fish.

The game contains 31 total fish species, including the final boss.

Only Balaring Harbor is initially unlocked.

The next region becomes accessible only when the previous region's index is fully completed.

Previously unlocked regions can be revisited without resetting player progress.

There are no playable boats. Transportation between regions is handled through the Sea Chart.

## 6. Player System

Implement two selectable characters: boy and girl.

Both characters use identical gameplay mechanics.

Features:

- Left and right movement.
- Idle and walking animations.
- Casting, waiting, reeling, successful catch, and failed catch animations.
- Horizontal camera following the player.
- Collision boundaries.
- NPC interactions.
- Separate fishing rod rendering.

Do not implement player health, stamina, hunger, energy, character death, mining, crafting, or unnecessary platforming mechanics.

## 7. Fishing System

Implement a Stardew Valley-inspired vertical fishing minigame.

Fishing sequence:

- Press F to cast.
- Wait for a fish to bite using a weighted RNG system.
- Display a rarity-colored exclamation mark above the character.
- Play the corresponding bite sound.
- Press Space to hook the fish.
- Open a compact vertical fishing interface beside the character.

The vertical minigame must contain:

- One vertical fishing lane.
- One independently moving fish icon.
- One movable green control bar.
- One slim vertical capture progress meter.
- One percentage indicator.

Holding Space raises the control bar. Releasing Space lowers it.

Capture progress increases when the fish is inside the control bar and decreases when it is outside.

At 100% progress, the fish is captured.

At 0% progress, the fish escapes.

Do not implement hit counters, three-hit mechanics, miss counters, horizontal timing bars, or duplicate capture meters.

The fishing interface must remain within the screen boundaries and should not cover the player.

Use the existing `vertical_reeling.py`, `vertical_ui.py`, and `fishing_rules.py` modules as the implementation foundation.

## 8. Fish RNG and Rarity

Use the existing fish database.

Fish selection must consider:

- Current region.
- Fishing location.
- Time of day.
- Equipped rod's maximum weight capacity.
- Rod luck.
- Equipped bait.
- Preferred bait bonuses.
- Fish rarity.
- Pity system.

Rarity colors:

- Common: White
- Uncommon: Green
- Rare: Blue
- Epic: Purple
- Legendary: Gold

Overweight fish must not be selected by the RNG system.

Generate individual fish weights within their supported weight range without exceeding the rod's maximum capacity.

Legendary bosses are unlocked through progression rather than normal random fishing.

## 9. Fishing Rods

Use all 16 existing fishing rods and their JSON statistics.

Each rod has five stats:

- Lure Speed: Reduces waiting time before a bite.
- Luck: Increases higher-rarity fish selection weights.
- Max KG: Restricts the maximum catchable fish weight.
- Control: Increases the size of the green fishing control bar.
- Resilience: Reduces capture progress loss and boss line damage.

The starter Wooden Rod has a maximum capacity of 3 kg.

Players must purchase stronger rods to catch heavier fish and complete each region's index.

Do not change existing rod prices or statistics without first identifying a balancing problem.

## 10. Bait System

Use the existing eight bait types:

- Worm
- Bread
- Shrimp
- Insect
- Minnow
- Squid
- Glow Worm
- Mystic Bait

Baits influence fish selection probabilities.

Preferred bait increases the corresponding eligible fish's selection weight by three times.

Baits cannot bypass rod weight limits or fish location and time requirements.

Fishing without bait must remain possible.

Consume one equipped bait when a fish bites.

Manage bait purchases and equipment through a separate bait interface.

Do not display bait in the regular inventory or gameplay hotbar.

## 11. Inventory and Economy

Implement:

- Captured fish inventory.
- Owned fishing rods.
- Rod equipment selection.
- Fish-selling transactions.
- Rod purchases.
- Separate bait purchasing and equipment interface.
- Gold balance.
- Individual fish weights and selling values.

The gameplay HUD should have seven inventory slots at the bottom.

The hotbar should contain rods and captured fish, not bait.

Press I to open the full inventory.

Do not display the FIH logo or title in the bottom gameplay interface.

Selling fish must not remove their permanent index discoveries.

## 12. Fish Index

Each region has its own fish index containing six species.

Display:

- Discovered fish sprites.
- Undiscovered fish silhouettes.
- Rarity.
- Weight range.
- Preferred bait.
- Required rod capacity.
- Fishing location.
- Time-of-day requirement.
- Number of successful catches.
- Regional completion progress.

Provide useful hints for undiscovered fish so players can intentionally complete their collections rather than rely entirely on luck.

## 13. Boss Encounters

Each legendary fish must have a distinct battle mechanic.

- Ancient Catfish: Dodge falling water droplets.
- Coral Guardian: Move to safe grid tiles before coral spikes emerge.
- Moonlight Jellyfish: Avoid expanding energy rings.
- Thunder Eel: Stop moving during blue attacks and keep moving during orange attacks.
- Phantom Shark: Escape telegraphed charge lanes.
- Abyssal Serpent: Combine previous mechanics across two distinct phases.

Use the existing boss assets and `boss_rules.py`.

Boss encounters alternate between unique attack sequences and vertical reeling stages.

Display fish resistance and fishing line durability.

Successful reeling reduces fish resistance.

When fish resistance reaches zero, the legendary fish is captured.

When line durability reaches zero, the fish escapes.

There is no character death.

Use three fishing attempts to represent the professor's required lives system. When all attempts are exhausted, display Game Over and allow the player to retry without losing permanent progress.

The final boss must have a visible resistance bar and transition into its second phase at 50% resistance.

Defeating the final boss displays the Victory screen and awards the Leviathan Rod.

## 14. User Interface Requirements

The UI must be clean, readable, consistent, and user-friendly.

Use the existing V4 UI assets.

Requirements:

- Prevent overlapping text.
- Prevent text from extending outside panels.
- Use consistent padding and spacing.
- Align text, icons, prices, quantities, and buttons.
- Wrap long descriptions.
- Support scrolling when content exceeds the available area.
- Clearly distinguish selected, disabled, and locked buttons.
- Render dynamic information using Pygame instead of using static screenshots as functional interfaces.
- Preserve the approved pixel-art visual style.
- Avoid unnecessary decorative elements.
- Do not display redundant information.

Normal gameplay HUD:

- Top left: Region name, level, and index progress.
- Top right: Day, time, and gold.
- Bottom center: Seven inventory slots.
- Below or beside hotbar: I — Open Inventory.
- Beside character: Compact vertical fishing interface, visible only during reeling.

Do not add health bars, energy bars, bait slots, hit counters, duplicate progress meters, or the FIH title to the normal HUD.

Required screens:

- Main Menu
- Character Selection
- Sea Chart / Level Select
- Inventory
- Fish Index
- Rod Shop
- Bait Shop
- Fish Merchant
- NPC Dialogue
- Pause Menu
- Fish Escaped
- Game Over
- Region Complete
- Victory

## 15. Keyboard Controls

- A / D or Left / Right: Move.
- F: Cast fishing rod.
- Space: Hook fish.
- Hold Space: Raise fishing control bar.
- Release Space: Lower fishing control bar.
- E: Interact with NPCs and shops.
- I: Open inventory.
- B: Open fish index.
- M: Open Sea Chart.
- 1–7: Select hotbar slot.
- Escape: Pause or close current interface.
- Arrow keys and Enter: Menu navigation and confirmation.
- WASD or Arrow keys: Move hook during boss encounters.

Prevent conflicting inputs by using proper game states.

## 16. Day and Night System

Implement a continuous day and night cycle using existing backgrounds.

Certain fish should only be available during specific times.

Use appropriate regional music and environmental ambience.

Provide an optional time-skip feature so players do not have to wait excessively for time-exclusive fish.

Do not introduce forced sleeping or stamina penalties.

## 17. Audio

Use the existing audio files and `audio_manager.py`.

Implement:

- Regional background music.
- Main menu music.
- Night music.
- Boss battle music.
- Final boss music.
- Victory music.
- Environmental ambience.
- Rarity-specific bite sounds.
- Fishing sound effects.
- Shop and menu sound effects.

Avoid restarting background music every frame.

## 18. Save System

Use JSON to save:

- Selected character.
- Current region.
- Player gold.
- Owned rods.
- Equipped rod.
- Owned bait quantities.
- Equipped bait.
- Captured fish inventory.
- Permanent fish discoveries.
- Completed regions.
- Unlocked regions.
- Captured bosses.
- Day and time.

Save after important transactions, successful captures, boss completion, and region transitions.

Handle missing or corrupted save files safely.

## 19. Development Architecture

Inspect the existing files before deciding the final structure.

Organize the implementation into reusable systems for:

- Game state management.
- Asset management.
- Player movement and animation.
- Camera and world rendering.
- Fishing and RNG.
- Inventory.
- Equipment and bait.
- Shops.
- Fish index.
- Boss battles.
- Region progression.
- UI components.
- Audio.
- Save management.

Avoid placing the entire game inside one extremely large `main.py` file.

Use a single main game entry point.

## 20. Development Method

Do not attempt to implement every feature simultaneously.

First, inspect and audit the existing project files. Produce a development plan identifying which modules can be reused, which need modifications, and which must be created.

Then implement the game in incremental, testable milestones.

The first major milestone is a completely playable Balaring Harbor, including:

1. Main menu.
2. Character selection.
3. Player movement.
4. Environment rendering and camera.
5. NPC interactions.
6. Vertical fishing minigame.
7. Fish inventory.
8. Fish selling.
9. Rod and bait purchases.
10. Fish index.
11. Ancient Catfish boss encounter.
12. Balaring Harbor completion and Banago Coast unlocking.
13. Save and load functionality.

Only after Balaring Harbor works correctly should the remaining regions be integrated.

At every development milestone:

- Run the available automated tests.
- Test the actual Pygame application when possible.
- Check for broken assets and paths.
- Inspect UI screens for overlapping or clipped text.
- Fix errors before introducing additional features.
- Explain the files created or modified.
- Do not claim that something is tested if it has not actually been executed.

## INITIAL TASK

Start by inspecting the complete project folder.

Identify reusable assets, existing implementations, outdated preview code, missing modules, potential bugs, and inconsistencies.

Create a concise implementation roadmap.

Then begin Phase 1 by establishing the application architecture, asset manager, configuration, game states, and main menu.

Do not stop after providing recommendations. Implement the required files and test what you implement.

Preserve all finalized game design decisions and use the existing V4 asset library throughout development.
