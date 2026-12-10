# The Lighthouse

**CPT 127 Final Project: a real-time text adventure in Python**

**Created by:** BRIAN SAIDI RAYMOND LJUTVO

You wake up inside an abandoned lighthouse at night. To escape, you have to climb all the way to the top and relight the great lamp so the ghost haunting it can finally rest.

What makes this adventure different: **every room has events that happen in real time** while you are in it. Doors move, boxes shuffle, stairs shake and paintings change, even while you are still typing.

---

## How to run it

You need **Python 3.8 or newer**. No extra libraries are needed; it only uses `random`, `threading` and `time` from the standard library.

```bash
python3 lighthouse.py
```

On Windows, use `python lighthouse.py` (or `py lighthouse.py`).

Run it in a real terminal (Terminal, Command Prompt, PowerShell or the VS Code terminal) so the animations display properly.

---

## How to play

Type a command and press **Enter**.

| Command | What it does |
|---|---|
| `go north` / `north` | Walk through an exit (north, east, south, west) |
| `look` | Describe the room you are in |
| `look <thing>` | Look closely at something, e.g. `look logbook`, `look painting` |
| `open <colour> box` | Lift the lid of a box in the Cellar, e.g. `open red box` |
| `open safe <n>` | Try the puzzle on a safe in the Storeroom, e.g. `open safe 1` |
| `use <item>` | Use something from your backpack, e.g. `use rope` |
| `climb` | Climb up (or back down) the rope in the Lamp Room |
| `backpack` / `i` | See what is in your backpack |
| `hint` | Tells you what to do next (Step 1 to 6) |
| `help` | Shows the command list |
| `quit` | Leave the game |

Items you find go **straight into your backpack**, with a small animation and a "plop" (the terminal bell).

---

## The rooms

| # | Room | What happens in real time | Your task |
|---|---|---|---|
| 1 | **Flashing Chamber** | The light is on for 1 second, then off for 1 second, and it's pitch black when it's off. The wooden door moves to a different wall every **15 seconds**. | `look` while the light is on to spot the door, then walk through it. |
| 2 | **Cellar** | Six coloured boxes sit in a **3 × 2** grid. Every **5 seconds** they shuffle and the key moves to a random box. | `open` boxes until you find the brass key. |
| 3 | **Storeroom** | Strange shadows slide across the walls. | Solve the puzzles on **3 safes** to get a **lighter**, **oil** and **wood**. |
| 4 | **Keeper's Quarters** | Quiet... | Read the logbook for a clue, then unlock the iron door with your key. |
| 5 | **Stairwell** | The stairs shake and voices whisper. | Only one way really goes up. Take the wrong stairs and you tumble back down! |
| 6 | **Gallery** | The paintings change every 10 seconds. | Find the **rope** hidden behind the crooked painting. |
| 7 | **Lamp Room** | The ghost drifts and moans. | The lamp is on a **high ledge**. Throw the rope over the beam, climb up, put in the oil and wood, and light it. |

### The safe puzzles

Each time you open a safe you get a **random dot puzzle**, and you never get the same kind twice in a row. A wrong answer keeps the safe locked and changes its puzzle.

1. **Trace the shape:** a shape (Z, L, U, C, N, S, square or 7) is scratched on the door. Type the dots that draw it, using the keypad numbers 1–9.
2. **Join the numbers:** numbers are scattered on a grid. Type the letter of each spot in number order.
3. **Remember the flashes:** five dots flash one after another. Type them back in the same order.
4. **Light every lamp:** tapping a lamp flips it and the lamps above, below, left and right of it. Turn all 9 on.
5. **Copy the pattern:** type the dots that match the pattern painted on the door.

---

## How the code works

- **`rooms` dictionary:** each room has a description, exits, scenery to look at, and a list of **timed events**. An event is `(seconds, messages)` or `(seconds, function)`; when it is a function, it runs and returns the message, as with the Cellar's box shuffle.
- **Background thread (`event_watcher`):** a daemon thread checks the clock 4 times a second and prints each room's events when they are due. A `threading.Lock` stops the thread and the player from changing the game state at the same time.
- **Time-based rooms:** `chamber_exit()` and `chamber_dark()` work out the door's wall and the light from how long you have been in the room, so they need no extra thread.
- **Puzzles:** each puzzle is its own function (`puzzle_trace`, `puzzle_numbers`, `puzzle_flashes`, `puzzle_lights`, `puzzle_copy`). `pick_new()` chooses a random one that is different from the last.
- **Game loop (`play`):** reads a command, splits it into a verb and an argument, and calls the matching function until you win or quit.

---

## Walkthrough (spoilers!)

1. `look` until the light is on and you can see which wall the door is on, then `go <that direction>`.
2. In the Cellar: `open red box`, `open blue box` ... until you find the key (it moves every 5 seconds).
3. `go north` to the Storeroom: `open safe 1`, `open safe 2`, `open safe 3` and solve each puzzle.
4. `go east`, `look logbook`, then `go north` through the iron door (your key unlocks it).
5. In the Stairwell: `go north` (any other way and you tumble back down).
6. In the Gallery: `look painting` to find the rope, then `go north`.
7. In the Lamp Room: `use rope`, `climb`, `use oil`, `use wood`, `use lighter`. **You win!**

---

## Files

| File | What it is |
|---|---|
| `lighthouse.py` | The game |
| `README.md` | This file |
