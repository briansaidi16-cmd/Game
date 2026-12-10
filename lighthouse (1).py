"""CPT 127 Final - The Lighthouse (text adventure).

You wake up inside an abandoned lighthouse. Find your way to the top and
light the great lamp so the ghost can finally rest.

Every room has timed events that happen in REAL TIME while you are in it
(a background thread watches the clock):
  * Flashing Chamber - the light blinks on/off; when it is off it is pitch black,
                       and the door moves to a new wall every 15 seconds.
  * Cellar           - 6 coloured boxes (3 x 2) shuffle every 5 seconds; one hides the key.
  * Storeroom        - 3 safes, each locked with a dot puzzle that changes every time.
  * Stairwell        - the stairs shake; only one way really goes up.
  * Gallery          - the paintings change; a rope is hidden behind one of them.
  * Lamp Room        - the lamp is on a high ledge: throw the rope, climb up, light it.

Run it with:  python3 lighthouse.py
"""
import random
import threading
import time

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
SHIFT_EVERY = 15        # room 1: the door moves to a new wall every 15 seconds
LIGHT_CYCLE = 2         # room 1: the light is on for 1 second, then off for 1 second
SHUFFLE_EVERY = 5       # room 2: the boxes shuffle every 5 seconds
DIRECTIONS = ["north", "east", "south", "west"]
BOX_COLORS = ["red", "blue", "green", "yellow", "purple", "white"]
LAMP_PARTS = ["oil", "wood"]          # go into the lamp first, then the lighter lights it
START_ROOM = "Flashing Chamber"

# ----------------------------------------------------------------------------
# Game state
# ----------------------------------------------------------------------------
state = {"room": START_ROOM, "entered": time.time()}
lock = threading.Lock()               # the event thread and the player share the state
inventory = []                        # the backpack
cellar = {"order": BOX_COLORS[:], "key_box": random.choice(BOX_COLORS), "found": False}
random.shuffle(cellar["order"])
opened_safes = set()
puzzle_memory = {"last_type": None, "last_shape": None}   # so a puzzle never repeats twice in a row
lamp = {"parts": set(), "rope_up": False, "on_ledge": False}
door_open = {"Keeper's Quarters": False}
progress = {"rope_found": False}


# ----------------------------------------------------------------------------
# Little animations and sounds (the terminal bell "\a" is our sound effect)
# ----------------------------------------------------------------------------
def into_backpack(item):
    """Animate an item flying into the backpack, then add it."""
    inventory.append(item)
    label = f"({item})"
    gap = 14
    for step in range(gap + 1):
        print("\r   " + " " * step + label + " " * (gap - step) + "  -->  [BACKPACK]", end="", flush=True)
        time.sleep(0.03)
    print("\r   " + " " * (gap + len(label)) + "       [BACKPACK + " + item + "]  *plop*\a")


def slow_lines(lines, delay=0.35):
    for line in lines:
        print(line, flush=True)
        time.sleep(delay)


# ----------------------------------------------------------------------------
# Room 1: the Flashing Chamber
# ----------------------------------------------------------------------------
def chamber_exit():
    """Which wall the door is on right now."""
    step = int((time.time() - state["entered"]) // SHIFT_EVERY)
    return DIRECTIONS[step % len(DIRECTIONS)]


def chamber_dark():
    """True during the half of each light cycle when the light is off."""
    return (time.time() - state["entered"]) % LIGHT_CYCLE >= LIGHT_CYCLE / 2


# ----------------------------------------------------------------------------
# Room 2: the Cellar's six shuffling boxes
# ----------------------------------------------------------------------------
def box_grid():
    """The boxes laid out 3 across and 2 down."""
    cells = [f"[{c:^8}]" for c in cellar["order"]]
    return "    " + " ".join(cells[:3]) + "\n    " + " ".join(cells[3:])


def shuffle_boxes():
    """Timed event: shuffle the boxes and move the key to a random box."""
    if cellar["found"]:
        return None
    random.shuffle(cellar["order"])
    cellar["key_box"] = random.choice(BOX_COLORS)
    return "*** The boxes slide around the floor and shuffle! ***\n" + box_grid()


def open_box(color):
    if color not in BOX_COLORS:
        print("Which box? Try: open red box.  The boxes are:\n" + box_grid())
        return
    print(f"You lift the lid of the {color} box...")
    time.sleep(0.4)
    with lock:
        if cellar["found"]:
            print("Empty. You already have the key.")
            return
        found = color == cellar["key_box"]
        if found:
            cellar["found"] = True
    if found:
        print("...and find a heavy brass key!")
        into_backpack("key")
    else:
        print("Empty! (The key moves every time the boxes shuffle.)")


# ----------------------------------------------------------------------------
# Room 3: the Storeroom's safes and their dot puzzles
# ----------------------------------------------------------------------------
SAFES = {"1": ("lighter", "a brass lighter"), "2": ("oil", "a can of lamp oil"), "3": ("wood", "a bundle of dry wood")}
PUZZLES = ["trace", "numbers", "memory", "lights", "copy"]
SHAPES = {"a Z": [1, 2, 3, 5, 7, 8, 9], "an L": [1, 4, 7, 8, 9], "a U": [1, 4, 7, 8, 9, 6, 3], "a C": [3, 2, 1, 4, 7, 8, 9],
          "an N": [7, 4, 1, 5, 9, 6, 3], "an S": [3, 2, 1, 4, 5, 6, 9, 8, 7], "a square": [1, 2, 3, 6, 9, 8, 7, 4], "a 7": [1, 2, 3, 5, 7]}
KEYPAD = "      1   2   3\n      4   5   6\n      7   8   9"


def pick_new(options, last):
    """Pick a random option that is different from the last one."""
    return random.choice([o for o in options if o != last])


def draw_path(seq):
    """Draw a path through the 3x3 dots with ASCII lines."""
    grid = [[" "] * 9 for _ in range(5)]
    for d in range(1, 10):
        r, c = divmod(d - 1, 3)
        grid[r * 2][c * 4] = "o"
    for a, b in zip(seq, seq[1:]):
        r1, c1 = divmod(a - 1, 3)
        r2, c2 = divmod(b - 1, 3)
        if r1 == r2:                                   # across
            for col in range(min(c1, c2) * 4 + 1, max(c1, c2) * 4):
                grid[r1 * 2][col] = "-"
        elif c1 == c2:                                 # up / down
            grid[r1 + r2][c1 * 4] = "|"
        else:                                          # diagonal
            grid[r1 + r2][c1 * 2 + c2 * 2] = "\\" if (r2 - r1) * (c2 - c1) > 0 else "/"
    return "\n".join("      " + "".join(row) for row in grid)


def lamp_grid(on):
    """Show 9 lamps (O = on, . = off) next to their numbers."""
    rows = []
    for r in range(3):
        rows.append("      " + "   ".join(("O" if on[r * 3 + c] else ".") for c in range(3))
                    + "        " + "   ".join(str(r * 3 + c + 1) for c in range(3)))
    return "\n".join(rows)


def flip(on, i):
    """Tapping a lamp flips it and the lamps above, below, left and right."""
    r, c = divmod(i, 3)
    for dr, dc in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
        y, x = r + dr, c + dc
        if 0 <= y < 3 and 0 <= x < 3:
            on[y * 3 + x] = not on[y * 3 + x]


def digits(text):
    return [int(ch) for ch in text if ch.isdigit()]


def puzzle_trace():
    name = pick_new(list(SHAPES), puzzle_memory["last_shape"])
    puzzle_memory["last_shape"] = name
    seq = SHAPES[name]
    print(f"TRACE THE SHAPE: someone scratched {name} on the door:")
    print(draw_path(seq))
    print("  The dots are numbered like a phone keypad:\n" + KEYPAD)
    answer = digits(input("  Type the dots in order (like: 1 4 7): "))
    return answer == seq or answer == seq[::-1]


def puzzle_numbers():
    count = random.randint(6, 8)
    cells = random.sample(range(16), count)            # where each number sits in a 4x4 grid
    letters = "ABCDEFGHIJKLMNOP"
    print(f"JOIN THE NUMBERS: join the dots from 1 to {count}.")
    board = ["."] * 16
    for number, cell in enumerate(cells, start=1):
        board[cell] = str(number)
    for r in range(4):
        print("      " + "  ".join(board[r * 4:r * 4 + 4]) + "        " + "  ".join(letters[r * 4:r * 4 + 4]))
    print("  Each spot has a letter (on the right). Type the letters in number order.")
    answer = [ch for ch in input("  Your letters (like: C A ...): ").upper() if ch in letters]
    return answer == [letters[c] for c in cells]


def puzzle_flashes():
    seq = []
    while len(seq) < 5:
        d = random.randint(1, 9)
        if not seq or d != seq[-1]:
            seq.append(d)
    print("REMEMBER THE FLASHES: watch which dots light up.\n" + KEYPAD)
    time.sleep(1)
    for d in seq:
        print(f"\r      Flash!  [ {d} ]\a", end="", flush=True)
        time.sleep(0.9)
        print("\r      Flash!  [   ] ", end="", flush=True)
        time.sleep(0.3)
    print("\r" + " " * 30)
    answer = digits(input("  Type the dots in the same order: "))
    return answer == seq


def puzzle_lights():
    on = [True] * 9
    for i in random.sample(range(9), random.randint(2, 3)):
        flip(on, i)
    print("LIGHT EVERY LAMP: turn all 9 lamps on (O = on).")
    print("  Tapping a lamp also flips the lamps above, below, left and right of it.")
    while not all(on):
        print(lamp_grid(on))
        choice = input("  Tap which lamp (1-9), or q to walk away: ").strip().lower()
        if choice == "q":
            return None
        if choice.isdigit() and 1 <= int(choice) <= 9:
            flip(on, int(choice) - 1)
    print(lamp_grid(on))
    return True


def puzzle_copy():
    target = set(random.sample(range(1, 10), random.randint(4, 5)))
    print("COPY THE PATTERN: light the dots to match the pattern painted on the door.")
    print(lamp_grid([d in target for d in range(1, 10)]))
    answer = set(digits(input("  Which dots do you light? (like: 1 5 9): ")))
    return answer == target


PUZZLE_GAMES = {"trace": puzzle_trace, "numbers": puzzle_numbers, "memory": puzzle_flashes,
                "lights": puzzle_lights, "copy": puzzle_copy}


def open_safe(arg):
    n = arg.replace("safe", "").strip()
    if n not in SAFES:
        print("Which safe? Try: open safe 1, open safe 2 or open safe 3.")
        return
    if n in opened_safes:
        print(f"Safe {n} is already open and empty.")
        return
    kind = pick_new(PUZZLES, puzzle_memory["last_type"])     # a different kind of puzzle every time
    puzzle_memory["last_type"] = kind
    print(f"\n--- Safe {n} ---")
    solved = PUZZLE_GAMES[kind]()
    item, found = SAFES[n]
    if solved:
        opened_safes.add(n)
        print(f"Click! Safe {n} swings open. Inside is {found}!")
        into_backpack(item)
    elif solved is None:
        print("You step away from the safe.")
    else:
        print(f"Wrong! Safe {n} stays locked, and its puzzle changes. Try: open safe {n}")


# ----------------------------------------------------------------------------
# Rooms 6 and 7: the Gallery's rope and the Lamp Room's high ledge
# ----------------------------------------------------------------------------
def throw_rope():
    inventory.remove("rope")
    lamp["rope_up"] = True
    slow_lines(["You swing the rope up towards the ledge...", "   ~~~~~~~~~~~~ o", "...it loops over the old beam and holds!"])


def climb():
    if state["room"] != "Lamp Room":
        print("There is nothing to climb here.")
    elif not lamp["rope_up"]:
        print("The ledge is too high to reach. You need a rope over the beam first.")
    elif not lamp["on_ledge"]:
        slow_lines(["You grab the rope and climb, hand over hand...", "      |", "      |  o", "      | /|\\", "      |  ^"], 0.3)
        lamp["on_ledge"] = True
        print("You pull yourself up onto the ledge beside the great lamp.")
    else:
        lamp["on_ledge"] = False
        print("You slide back down the rope to the floor.")


def win():
    slow_lines(["", "You flick the lighter and touch the flame to the wood...",
                "       \\  |  /", "     --  (*)  --", "       /  |  \\",
                "The great lamp blazes to life! Its beam sweeps across the dark sea.",
                "The ghost smiles at you and slowly fades away.",
                "THE LIGHTHOUSE SHINES AGAIN. YOU WIN!"], 0.4)


# ----------------------------------------------------------------------------
# The rooms
# ----------------------------------------------------------------------------
# events: list of (interval_seconds, [messages cycled through each time])
#   or (interval_seconds, function) - the function runs and returns the message to print
rooms = {
    "Flashing Chamber": {
        "description": ("A round stone room. A strange light blinks on and off high on the wall. "
                        "When it is off, the room is pitch black. The walls groan as if alive."),
        "items": {},
        "scenery": {"light": "The light is on for one second, then off for one second.",
                    "door": "A heavy wooden door. It keeps moving to a different wall!"},
        "events": [(LIGHT_CYCLE, ["  * Flash! The light blinks back on for a moment... *"]),
                   (SHIFT_EVERY, ["*** The walls grind! The door has moved to another wall! ***"])],
    },
    "Cellar": {
        "description": ("The cellar is dark and cold. Six coloured boxes sit on the floor in two rows. "
                        "One of them holds a key, but they keep moving..."),
        "exits": {"north": "Storeroom", "south": "Flashing Chamber"},
        "items": {},
        "scenery": {"boxes": "Six boxes. Try: open red box."},
        "events": [(8, ["  * You hear footsteps above you... *"]), (SHUFFLE_EVERY, shuffle_boxes)],
    },
    "Storeroom": {
        "description": ("Crates fill the room. Three iron safes stand against the wall, numbered 1, 2 "
                        "and 3. Each one is locked with a dot puzzle."),
        "exits": {"south": "Cellar", "east": "Keeper's Quarters"},
        "items": {},
        "scenery": {"safes": "Three iron safes. Try: open safe 1, open safe 2, open safe 3."},
        "events": [(10, ["  * Strange shadows slide across the walls... *"])],
    },
    "Keeper's Quarters": {
        "description": ("A tiny bedroom with an old desk. A logbook lies open on it. "
                        "An iron door to the north leads up the lighthouse."),
        "exits": {"west": "Storeroom", "north": "Stairwell"},
        "items": {},
        "scenery": {"logbook": ("The last entry reads: 'I hid my climbing rope behind a painting in the "
                                "gallery. The great lamp sits on a high ledge in the lamp room: climb up "
                                "with the rope, fill the lamp with oil and wood, and light it with the "
                                "lighter, or the light will never burn again.'"),
                    "desk": "An old desk covered in dust. The logbook sits on top.",
                    "door": "A heavy iron door. It needs a key.",
                    "bed": "A narrow bed. Nobody has slept here for years."},
        "events": [],
    },
    "Stairwell": {
        "description": "A spiral stair climbs into the dark. Stairs seem to lead in every direction. Which way is up?",
        "exits": {"south": "Keeper's Quarters", "north": "Gallery"},
        "items": {},
        "scenery": {"stairs": "Only one way truly goes up: straight ahead."},
        "events": [(5, ["  * The stairwell shakes! Whispers echo: '...straight ahead... always straight...' *"])],
    },
    "Gallery": {
        "description": "A long gallery lined with old paintings. One of them hangs crooked.",
        "exits": {"south": "Stairwell", "north": "Lamp Room"},
        "items": {},
        "scenery": {"painting": "A crooked painting. Nothing else behind it now."},
        "events": [(10, ["  * The paintings change: a ship in a storm... *",
                         "  * The paintings change: a pale woman at a window... *",
                         "  * The paintings change: a lighthouse burning bright... *"])],
    },
    "Lamp Room": {
        "description": ("The top of the lighthouse. The great lamp stands cold and dark on a high stone "
                        "ledge, far above your head. An old wooden beam sticks out from the ledge. "
                        "A ghost hovers near the floor."),
        "exits": {"south": "Gallery"},
        "items": {},
        "scenery": {"ghost": "The ghost points up at the lamp. It wants the light lit again.",
                    "lamp": "The great lamp needs oil and wood, and then a flame.",
                    "ledge": "Too high to reach by jumping. A rope over the beam would help.",
                    "beam": "An old wooden beam. Strong enough to hold a rope."},
        "events": [(12, ["  * The ghost drifts beside the ledge and moans... *"])],
    },
}


def room_exits(room_name):
    if room_name == START_ROOM:
        return {chamber_exit(): "Cellar"}
    if room_name == "Lamp Room" and lamp["on_ledge"]:
        return {}                      # climb down first
    return rooms[room_name]["exits"]


# ----------------------------------------------------------------------------
# The background thread: fires each room's timed events in real time
# ----------------------------------------------------------------------------
def event_watcher():
    seen_entry = None                  # (room, time you entered) of the visit we are counting for
    counts = []
    while True:
        time.sleep(0.25)
        with lock:
            room = state["room"]
            events = rooms[room]["events"]
            entry = (room, state["entered"])
            if entry != seen_entry:
                # New visit (also re-entering the same room): restart the counters.
                seen_entry, counts = entry, [0] * len(events)
            elapsed = time.time() - state["entered"]
            for i, (interval, messages) in enumerate(events):
                n = int(elapsed // interval)
                if n > counts[i]:
                    counts[i] = n
                    message = messages() if callable(messages) else messages[(n - 1) % len(messages)]
                    if message:
                        print("\n" + message + "\n> ", end="", flush=True)


# ----------------------------------------------------------------------------
# Player commands
# ----------------------------------------------------------------------------
def show_room(room_name):
    room = rooms[room_name]
    print(f"\n== {room_name} ==")
    if room_name == START_ROOM and chamber_dark():
        print("It's pitch black! You can't see a thing... wait for the light, then type 'look'.")
        return
    print(room["description"])
    if room_name == START_ROOM:
        print(f"While the light is on, you spot a wooden door on the {chamber_exit()} wall.")
    if room_name == "Cellar" and not cellar["found"]:
        print(box_grid())
    if room_name == "Storeroom":
        print("Safes: " + ", ".join(f"{n} ({'open' if n in opened_safes else 'locked'})" for n in SAFES))
    if room_name == "Lamp Room":
        if lamp["on_ledge"]:
            print("You are up on the ledge, right next to the great lamp.")
        elif lamp["rope_up"]:
            print("Your rope hangs from the beam, ready to climb.")
    exits = room_exits(room_name)
    print("Exits:", ", ".join(exits) if exits else "(climb down the rope first)")


def enter(room_name):
    with lock:
        state["room"] = room_name
        state["entered"] = time.time()
    show_room(room_name)


def go(direction):
    current = state["room"]
    exits = room_exits(current)
    if current == "Stairwell" and direction not in exits:
        print("You climb the wrong way and tumble back down to the bottom of the stairs!")
        enter("Stairwell")
        return
    if current == "Lamp Room" and lamp["on_ledge"]:
        print("You're up on the ledge. Type 'climb' to climb back down first.")
        return
    if direction not in exits:
        print("You can't go that way.")
        return
    if current == "Keeper's Quarters" and direction == "north" and not door_open[current]:
        if "key" not in inventory:
            print("The iron door is locked. You need a key.")
            return
        door_open[current] = True
        print("The key turns with a clunk. The iron door swings open!")
    enter(exits[direction])


def look(item):
    room_name = state["room"]
    room = rooms[room_name]
    if not item:
        show_room(room_name)
    elif room_name == "Gallery" and item in ("painting", "crooked painting") and not progress["rope_found"]:
        progress["rope_found"] = True
        print("You lift the crooked painting aside and find a long coil of climbing rope!")
        into_backpack("rope")
    elif room_name == "Cellar" and item.endswith("box"):
        open_box(item.replace("box", "").strip())
    elif item in room["scenery"]:
        print(room["scenery"][item])
    elif item in inventory:
        print(f"The {item} is in your backpack.")
    else:
        print(f"You don't see a {item} here.")


def use(item):
    """Returns True if the player has won."""
    room_name = state["room"]
    if item not in inventory:
        print(f"You don't have a {item} in your backpack.")
    elif item == "key" and room_name == "Keeper's Quarters":
        door_open[room_name] = True
        print("The key turns with a clunk. The iron door swings open!")
    elif item == "rope" and room_name == "Lamp Room":
        throw_rope()
    elif room_name == "Lamp Room" and item in LAMP_PARTS + ["lighter"]:
        if not lamp["on_ledge"]:
            print("The lamp is up on the high ledge. You'll have to climb up first.")
        elif item in LAMP_PARTS:
            inventory.remove(item)
            lamp["parts"].add(item)
            print("You pour the oil into the lamp." if item == "oil" else "You stack the wood inside the lamp.")
            missing = [p for p in LAMP_PARTS if p not in lamp["parts"]]
            print("The lamp still needs: " + ", ".join(missing) + "." if missing
                  else "The lamp is ready. Now it just needs a flame...")
        else:
            missing = [p for p in LAMP_PARTS if p not in lamp["parts"]]
            if missing:
                print("You flick the lighter, but the lamp isn't ready. It still needs: " + ", ".join(missing) + ".")
            else:
                return True
    else:
        print(f"You use the {item}, but nothing happens.")
    return False


def open_thing(arg):
    room_name = state["room"]
    if room_name == "Cellar" and arg.endswith("box"):
        open_box(arg.replace("box", "").strip())
    elif room_name == "Storeroom" and arg.startswith("safe"):
        open_safe(arg)
    else:
        print("There's nothing like that to open here.")


def show_backpack():
    print("Backpack:", ", ".join(inventory) if inventory else "(empty)")


def hint():
    """What to do next - the same steps as the goal box in the web version."""
    if not cellar["found"]:
        if state["room"] == START_ROOM:
            print("Step 1 of 6: Get out through the wooden door. It moves every 15 seconds, and the room "
                  "goes black when the light is off. Type 'look' while the light is on, then 'go <direction>'.")
        else:
            print("Step 2 of 6: Find the key in the Cellar. Type 'open red box' (or any colour). "
                  "The boxes shuffle every 5 seconds!")
    elif len(opened_safes) < 3:
        print(f"Step 3 of 6: Go north to the Storeroom and solve the 3 safes ({len(opened_safes)} of 3 open). "
              "Type 'open safe 1'.")
    elif not door_open["Keeper's Quarters"]:
        print("Step 4 of 6: Go east to the Keeper's Quarters and go north through the iron door. "
              "Your key opens it. 'look logbook' for a clue.")
    elif not progress["rope_found"]:
        print("Step 5 of 6: In the Stairwell only north goes up. In the Gallery, 'look painting'.")
    else:
        print("Step 6 of 6: In the Lamp Room: 'use rope', 'climb', 'use oil', 'use wood', then 'use lighter'.")


HELP = ("Commands: go <direction>, look [thing], open <colour> box, open safe <n>, use <item>, climb,\n"
        "          backpack (or i), hint, help, quit")


def play():
    threading.Thread(target=event_watcher, daemon=True).start()
    print("THE LIGHTHOUSE")
    print("You wake up in a round stone room. Light the great lamp at the top of the lighthouse!")
    print(HELP)
    enter(START_ROOM)

    while True:
        try:
            command = input("> ").strip().lower()
        except EOFError:
            print("\nThanks for playing!")
            break
        if not command:
            continue
        parts = command.split(maxsplit=1)
        verb = parts[0]
        arg = parts[1] if len(parts) > 1 else ""

        won = False
        if verb == "quit":
            print("Thanks for playing!")
            break
        elif verb in ("inventory", "i", "backpack", "bag"):
            show_backpack()
        elif verb == "go" and arg:
            go(arg)
        elif verb in DIRECTIONS:
            go(verb)
        elif verb == "look":
            look(arg)
        elif verb == "open" and arg:
            open_thing(arg)
        elif verb == "use" and arg:
            won = use(arg)
        elif verb == "climb":
            climb()
        elif verb == "take":
            print("Items go straight into your backpack when you find them. Type 'backpack' to see them.")
        elif verb == "hint":
            hint()
        elif verb == "help":
            print(HELP)
        else:
            print("I don't understand that. Type 'help' for commands or 'hint' if you're stuck.")

        if won:
            win()
            break


if __name__ == "__main__":
    play()
