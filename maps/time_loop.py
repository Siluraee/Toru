import time
import random
import asyncio
import logging
import discord

from main import (
    EscapeRoom,
    ActionView,
    private_reply,
    remove_view,
    format_time,
    player_mentions,
    divider,
    DARK_RED,
    RED
)

# ==========================================
# MAP CONFIGURATION
# ==========================================

MAP = {
    "id": "time_loop",
    "number": "002",
    "name": "Time Loop",
    "difficulty": "★★★★★",
    "description": (
        "Yesterday never ended. "
        "Tomorrow never comes."
    ),
    "duration": 1800,
    "replay": True
}

LOOP_DURATION = 300

SYMBOLS = ["Rose", "Moon", "Eye", "Cross"]

ANCHORS = [
    ("Voice", "phone_disconnected"),
    ("Witness", "mirror_covered"),
    ("Promise", "letter_burned"),
    ("Signal", "radio_tuned"),
    ("Time", "clock_aligned"),
    ("Current", "power_off"),
    ("Breath", "window_open")
]

# ==========================================
# TIME LOOP
# ==========================================

class TimeLoopRoom(EscapeRoom):

    async def setup(self):

        self.archive_code = str(
            random.randint(1000, 9999)
        )

        self.frequency = random.choice([
            "731", "426", "819", "352"
        ])

        self.station = random.choice([
            "North", "South", "East", "West"
        ])

        self.symbols = random.sample(SYMBOLS, 3)

        self.final_phrase = random.choice([
            "RELEASE",
            "FORGIVE",
            "REMEMBER",
            "GOODBYE"
        ])

        self.loop_id = 1
        self.loop_started = time.monotonic()

        self.once_events = set()

        self.reset_physical_state()

    def reset_physical_state(self):

        self.inventory.clear()

        self.flags = {
            "archive_open": False,
            "power_off": False,
            "record_reversed": False,
            "radio_tuned": False,
            "mirror_covered": False,
            "phone_disconnected": False,
            "first_call_answered": False,
            "second_call_ignored": False,
            "letter_burned": False,
            "window_open": False,
            "clock_unlocked": False,
            "clock_aligned": False,
            "symbols_aligned": False,
            "door_ready": False,
            "mirror_broken": False
        }

        self.event_history = set()

        self.schedule = [
            (random.randint(10, 20), "first_call"),
            (random.randint(48, 60), "visitor"),
            (random.randint(88, 101), "random_one"),
            (random.randint(137, 150), "second_call"),
            (random.randint(180, 196), "random_two"),
            (random.randint(230, 240), "final_event")
        ]

    # ======================================
    # TIME SYSTEM
    # ======================================

    def loop_elapsed(self):

        return max(
            0,
            time.monotonic() - self.loop_started
        )

    def fictional_time(self):

        elapsed = min(
            LOOP_DURATION,
            int(self.loop_elapsed())
        )

        total = (
            (23 * 60 + 55) * 60 + elapsed
        )

        hours = (total // 3600) % 24
        minutes = (total // 60) % 60
        seconds = total % 60

        period = "PM" if hours >= 12 else "AM"

        return (
            f"{hours % 12 or 12}:"
            f"{minutes:02d}:"
            f"{seconds:02d} {period}"
        )

    def timer_description(self):

        return (
            f"## `{format_time(self.remaining())}`\n\n"
            "**Difficulty:** ★★★★★\n"
            f"**Loop:** {self.loop_id:02d}\n"
            "**Date:** November 17, 1972\n"
            f"**Current time:** {self.fictional_time()}\n"
            f"**Until midnight:** "
            f"`{format_time(LOOP_DURATION - self.loop_elapsed())}`\n\n"
            "*The overall timer does not reset.*"
        )

    async def panel(
        self,
        title,
        description,
        options
    ):

        await self.send(
            title,
            description,
            self.button_view(options)
        )

    # ======================================
    # INTRODUCTION
    # ======================================

    async def introduction(self):

        if len(self.players) == 1:

            opening = (
                "You are trapped inside an unfamiliar "
                "apartment, alone."
            )

        else:

            opening = (
                "You are trapped inside an unfamiliar "
                f"apartment with {player_mentions(self.players)}."
            )

        await self.send(
            "002 — T I M E   L O O P",
            (
                "★★★★★\n\n"
                "*Some things are destined to happen.*\n\n"
                f"{divider()}\n\n"
                "**November 17, 1972.**\n"
                "**11:55 PM.**\n\n"
                f"{opening}\n\n"
                "You have **30 minutes to escape** "
                "before this night becomes your eternity.\n\n"
                "Rain strikes the windows. A record player "
                "softly plays a melody you could swear "
                "you've heard before.\n\n"
                "Two cups of coffee sit on the dining table. "
                "One is still warm.\n\n"
                "You don't remember making either of them.\n\n"
                "A telephone rests beside an unopened envelope. "
                "Across the room, a calendar hangs above "
                "a writing desk.\n\n"
                "The seventeenth of November has been circled "
                "so violently that the paper has torn.\n\n"
                "Your reflection in the hallway mirror "
                "looks exhausted.\n\n"
                "On your left wrist, someone has written "
                "a sentence in black ink.\n\n"
                "*Don't answer the second time.*\n\n"
                "Somewhere beyond the apartment, "
                "a woman begins to cry.\n\n"
                "You feel an overwhelming sense "
                "that you've already been here.\n\n"
                "**And that you have already failed.**\n\n"
                f"{divider()}\n\n"
                "*Every midnight, the apartment resets. "
                "Your memories will remain.*"
            )
        )

    # ======================================
    # MAIN NAVIGATION
    # ======================================

    async def main_menu(self):

        await self.panel(
            "T H E   A P A R T M E N T",
            (
                f"**Loop {self.loop_id:02d}**\n"
                f"*{self.fictional_time()}*\n\n"
                "The record continues to spin.\n"
                "The rain hasn't stopped.\n\n"
                "Where would you like to go?"
            ),
            [
                ("Living Room", self.living_room),
                ("Bedroom", self.bedroom),
                ("Kitchen", self.kitchen),
                ("Bathroom", self.bathroom),
                ("Hallway", self.hallway),
                ("Balcony", self.balcony),
                ("Inventory", self.show_inventory),
                ("Journal", self.show_journal),
                ("Request Hint", self.hint)
            ]
        )

    # ======================================
    # LOCATION 01 — LIVING ROOM
    # ======================================

    async def living_room(self):

        await self.panel(
            "T H E   L I V I N G   R O O M",
            (
                "A record player sits beside "
                "a black rotary telephone.\n\n"
                "A radio hums quietly beneath "
                "a grandfather clock.\n\n"
                "An unopened letter lies on the table.\n\n"
                "Everything feels strangely familiar."
            ),
            [
                ("Record Player", self.record_player),
                ("Telephone", self.telephone),
                ("Radio", self.radio),
                ("Grandfather Clock", self.clock),
                ("Letter", self.letter),
                ("Return", self.main_menu)
            ]
        )

    # RECORD PLAYER

    async def record_player(self):

        await self.panel(
            "T H E   R E C O R D",
            (
                "The same melody repeats endlessly.\n\n"
                "A woman's voice is barely audible "
                "beneath the music.\n\n"
                "Someone has scratched an arrow "
                "pointing backward into the record's label."
            ),
            [
                ("Play Backward", self.reverse_record),
                ("Stop Record", self.stop_record),
                ("Return", self.living_room)
            ]
        )

    async def reverse_record(self):

        self.flags["record_reversed"] = True

        await self.remember(
            "The Reversed Recording",
            (
                "A woman's voice whispers "
                "through the static:\n\n"
                f"*{self.symbols[0]}... "
                f"{self.symbols[1]}... "
                f"{self.symbols[2]}...*\n\n"
                "*The order matters.*"
            )
        )

    async def stop_record(self):

        await self.lose_time(
            15,
            "The silence consumes something."
        )

        if self.active:

            await self.send(
                "S I L E N C E",
                (
                    "The record stops.\n\n"
                    "For a moment, the apartment "
                    "feels completely empty.\n\n"
                    "Then the record begins spinning "
                    "again by itself."
                )
            )

    # TELEPHONE

    async def telephone(self):

        await self.panel(
            "T H E   T E L E P H O N E",
            (
                "A black rotary telephone rests "
                "beside a photograph.\n\n"
                "The cord disappears behind the furniture.\n\n"
                "You could swear someone is breathing "
                "on the other end."
            ),
            [
                ("Disconnect", self.disconnect_phone),
                ("Examine Cord", self.phone_cord),
                ("Return", self.living_room)
            ]
        )

    async def disconnect_phone(self):

        self.flags["phone_disconnected"] = True

        await self.send(
            "D I S C O N N E C T E D",
            (
                "You pull the telephone cord from the wall.\n\n"
                "Somewhere inside the apartment, "
                "a woman exhales."
            )
        )

    async def phone_cord(self):

        await self.remember(
            "Telephone Cord",
            (
                "The cord is warm despite carrying "
                "no visible electrical current.\n\n"
                "A handwritten label reads:\n\n"
                "*Connection must be severed before midnight.*"
            )
        )

    # RADIO

    async def radio(self):

        await self.code_button(
            "T H E   R A D I O",
            (
                "The radio has a three-digit tuning dial.\n\n"
                "A voice repeats beneath the static.\n\n"
                "You cannot understand what it is saying."
            ),
            "Radio",
            3
        )

    # LETTER

    async def letter(self):

        if self.flags["letter_burned"]:

            await self.send(
                "T H E   E M P T Y   T A B L E",
                "Only a faint trace of ash remains."
            )

            return

        await self.add_item(
            "Unopened Letter",
            (
                "Addressed to the woman who lived here.\n\n"
                "The wax seal bears the image of a rose."
            )
        )

        await self.panel(
            "T H E   L E T T E R",
            (
                "The handwriting is familiar.\n\n"
                "What will you do with it?"
            ),
            [
                ("Open Letter", self.open_letter),
                ("Keep Sealed", self.living_room)
            ]
        )

    async def open_letter(self):

        if "Unopened Letter" not in self.inventory:
            return

        await self.remember(
            "The Letter",
            (
                "*I tried to bring you back.*\n\n"
                "*I thought repeating the night "
                "would save you.*\n\n"
                "*But the apartment remembers everything.*\n\n"
                "*Destroy what binds us, "
                "not what reminds us.*"
            )
        )

    # GRANDFATHER CLOCK

    async def clock(self):

        await self.panel(
            "T H E   G R A N D F A T H E R   C L O C K",
            (
                "The clock has three rotating symbols "
                "and a concealed keyhole.\n\n"
                "Its pendulum moves backward.\n\n"
                "Something inside it is still alive."
            ),
            [
                ("Use Key", self.unlock_clock),
                ("Arrange Symbols", self.symbol_menu),
                ("Align Clock", self.align_clock),
                ("Return", self.living_room)
            ]
        )

    async def unlock_clock(self):

        if "Clock Key" not in self.inventory:

            await self.send(
                "L O C K E D",
                "A narrow key is required."
            )

            return

        self.flags["clock_unlocked"] = True

        await self.send(
            "C L O C K   U N L O C K E D",
            (
                "Behind the clock face, you discover "
                "a mechanism connected to the walls.\n\n"
                "Three empty symbols begin to glow."
            )
        )

    async def symbol_menu(self):

        if not self.flags["clock_unlocked"]:

            await self.send(
                "L O C K E D",
                "Unlock the mechanism first."
            )

            return

        await self.choose_symbol(())

    async def choose_symbol(self, selected):

        if len(selected) == 3:

            if list(selected) == self.symbols:

                self.flags["symbols_aligned"] = True

                await self.panel(
                    "S Y M B O L S   A L I G N E D",
                    "The mechanism clicks into place.",
                    [
                        ("Align Clock", self.align_clock),
                        ("Return", self.main_menu)
                    ]
                )

            else:

                await self.lose_time(
                    25,
                    "The clock rejects your arrangement."
                )

                if self.active:

                    await self.panel(
                        "I N C O R R E C T",
                        "The symbols rotate back into place.",
                        [
                            ("Try Again", self.symbol_menu),
                            ("Return", self.main_menu)
                        ]
                    )

            return

        options = []

        for symbol in SYMBOLS:

            async def select(chosen=symbol):

                await self.choose_symbol(
                    selected + (chosen,)
                )

            options.append((symbol, select))

        await self.panel(
            "T H E   S Y M B O L S",
            (
                f"**Position:** {len(selected) + 1}/3\n\n"
                f"**Selected:** "
                f"{' · '.join(selected) or 'None'}\n\n"
                "Choose the next symbol."
            ),
            options
        )

    async def align_clock(self):

        if not self.flags["symbols_aligned"]:

            await self.send(
                "M E C H A N I S M   L O C K E D",
                "The symbols must be aligned first."
            )

            return

        if not self.flags["radio_tuned"]:

            await self.send(
                "S T A T I C",
                "The mechanism is missing a signal."
            )

            return

        if self.loop_elapsed() < 210:

            await self.send(
                "T O O   E A R L Y",
                (
                    "The mechanism resists.\n\n"
                    "*The hands have not reached "
                    "the appointed hour.*"
                )
            )

            return

        if self.loop_elapsed() >= LOOP_DURATION:

            await self.reset_loop()
            return

        self.flags["clock_aligned"] = True

        await self.send(
            "T I M E   A L I G N E D",
            (
                "The mechanism begins to move.\n\n"
                "For the first time, "
                "the pendulum moves forward."
            )
        )

    # ======================================
    # LOCATION 02 — BEDROOM
    # ======================================

    async def bedroom(self):

        await self.panel(
            "T H E   B E D R O O M",
            (
                "An unmade bed stands beneath "
                "a faded wedding photograph.\n\n"
                "A locked archive box rests on a dresser.\n\n"
                "A diary lies beneath a torn calendar.\n\n"
                "The room smells faintly of perfume."
            ),
            [
                ("Diary", self.diary),
                ("Calendar", self.calendar),
                ("Archive Box", self.archive),
                ("Wardrobe", self.wardrobe),
                ("Return", self.main_menu)
            ]
        )

    async def diary(self):

        await self.remember(
            "Diary — November 16",
            (
                "*He said the machine could reverse "
                "a single moment.*\n\n"
                "*But the apartment is becoming unstable.*\n\n"
                "*At 11:58:30, the mechanism "
                "can finally be aligned.*\n\n"
                "*The radio must carry the correct signal.*"
            )
        )

    async def calendar(self):

        first = self.archive_code[:2]
        second = self.archive_code[2:]

        await self.remember(
            "Calendar Markings",
            (
                "Two numbers are hidden beneath "
                "the torn calendar page.\n\n"
                f"**{first} / {second}**\n\n"
                "*The archive remembers the date "
                "that never existed.*"
            )
        )

    async def archive(self):

        if self.flags["archive_open"]:

            await self.send(
                "T H E   A R C H I V E",
                "The archive box is already open."
            )

            return

        await self.code_button(
            "T H E   A R C H I V E",
            "A four-digit lock protects the box.",
            "Archive",
            4
        )

    async def wardrobe(self):

        await self.add_item(
            "Black Cloth",
            "A heavy piece of dark fabric."
        )

        await self.remember(
            "Wardrobe Inscription",
            (
                "An inscription is carved into the wood.\n\n"
                "*Do not let the reflection witness "
                "the final moment.*"
            )
        )

    # ======================================
    # LOCATION 03 — KITCHEN
    # ======================================

    async def kitchen(self):

        await self.panel(
            "T H E   K I T C H E N",
            (
                "Two cups of coffee sit on the table.\n\n"
                "One is still warm.\n\n"
                "A stove stands beside an old fuse panel.\n\n"
                "A drawer has been left slightly open."
            ),
            [
                ("Coffee Cups", self.coffee),
                ("Fuse Panel", self.fuse_panel),
                ("Stove", self.stove),
                ("Drawer", self.kitchen_drawer),
                ("Return", self.main_menu)
            ]
        )

    async def coffee(self):

        await self.remember(
            "The Coffee Cup",
            (
                "One cup is untouched.\n\n"
                "The other has a faint lipstick stain.\n\n"
                "Beneath it, someone has written:\n\n"
                f"*{self.station}.*"
            )
        )

    async def fuse_panel(self):

        await self.panel(
            "T H E   F U S E   P A N E L",
            (
                "The apartment's electrical wiring "
                "is connected to an unfamiliar machine.\n\n"
                "A handwritten warning reads:\n\n"
                "*The machine has its own power supply.*"
            ),
            [
                ("Cut Power", self.cut_power),
                ("Restore Power", self.restore_power),
                ("Return", self.kitchen)
            ]
        )

    async def cut_power(self):

        self.flags["power_off"] = True

        await self.send(
            "P O W E R   S E V E R E D",
            (
                "The apartment falls into darkness.\n\n"
                "The grandfather clock continues ticking."
            )
        )

    async def restore_power(self):

        self.flags["power_off"] = False
        self.flags["door_ready"] = False

        await self.send(
            "P O W E R   R E S T O R E D",
            "The lights flicker back to life."
        )

    async def kitchen_drawer(self):

        await self.add_item(
            "Matchbox",
            "A small box containing several matches."
        )

    async def stove(self):

        await self.panel(
            "T H E   S T O V E",
            (
                "The stove is cold.\n\n"
                "A flame could destroy something "
                "that the apartment refuses to forget."
            ),
            [
                ("Burn Letter", self.burn_letter),
                ("Return", self.kitchen)
            ]
        )

    async def burn_letter(self):

        if "Unopened Letter" not in self.inventory:

            await self.send(
                "M I S S I N G   I T E M",
                "You have no letter to burn."
            )

            return

        if "Matchbox" not in self.inventory:

            await self.send(
                "N O   F L A M E",
                "You need something to light the stove."
            )

            return

        self.inventory.pop("Unopened Letter", None)

        self.flags["letter_burned"] = True

        await self.send(
            "T H E   L E T T E R   B U R N S",
            (
                "The wax seal melts.\n\n"
                "The paper curls into itself.\n\n"
                "For a moment, the apartment "
                "sounds like it is breathing."
            )
        )

    # ======================================
    # LOCATION 04 — BATHROOM
    # ======================================

    async def bathroom(self):

        await self.panel(
            "T H E   B A T H R O O M",
            (
                "The mirror is covered in condensation.\n\n"
                "The faucet drips despite being closed.\n\n"
                "A medicine cabinet hangs above the sink.\n\n"
                "You hesitate before looking at yourself."
            ),
            [
                ("Examine Mirror", self.mirror),
                ("Cover Mirror", self.cover_mirror),
                ("Medicine Cabinet", self.cabinet),
                ("Return", self.main_menu)
            ]
        )

    async def mirror(self):

        if self.flags["mirror_covered"]:

            await self.send(
                "C O V E R E D",
                "The black cloth conceals the reflection."
            )

            return

        if self.flags["mirror_broken"]:

            await self.send(
                "S H A T T E R E D",
                (
                    "The inscription has been destroyed.\n\n"
                    "Perhaps it will return at midnight."
                )
            )

            return

        await self.remember(
            "Mirror Inscription",
            (
                "Written beneath the condensation:\n\n"
                "*The voice must be severed.*\n\n"
                "*The witness must be blinded.*\n\n"
                "*The promise must be burned.*"
            )
        )

    async def cover_mirror(self):

        if "Black Cloth" not in self.inventory:

            await self.send(
                "M I S S I N G   I T E M",
                "You need something to cover the mirror."
            )

            return

        self.flags["mirror_covered"] = True

        await self.send(
            "T H E   W I T N E S S   I S   B L I N D",
            (
                "You cover the mirror.\n\n"
                "Something taps against the glass "
                "from the other side."
            )
        )

    async def cabinet(self):

        await self.remember(
            "Prescription Label",
            (
                "A faded label reads:\n\n"
                "*Repeated exposure causes memory retention "
                "despite temporal restoration.*\n\n"
                "The patient is instructed to remember "
                "what the environment forgets."
            )
        )

    # ======================================
    # LOCATION 05 — BALCONY
    # ======================================

    async def balcony(self):

        await self.panel(
            "T H E   B A L C O N Y",
            (
                "Rain pours over the railing.\n\n"
                "Four buildings stand in the distance.\n\n"
                "Each bears a different directional marking.\n\n"
                "Only one appears to contain any light."
            ),
            [
                ("North Building", self.north),
                ("South Building", self.south),
                ("East Building", self.east),
                ("West Building", self.west),
                ("Open Window", self.open_window),
                ("Return", self.main_menu)
            ]
        )

    async def inspect_building(self, direction):

        if direction == self.station:

            await self.remember(
                "The Broadcast Frequency",
                (
                    f"The {direction} building "
                    "flashes three numbers through the rain.\n\n"
                    f"**{self.frequency}**"
                )
            )

        else:

            await self.send(
                "T H E   D I S T A N C E",
                "The building is completely dark."
            )

    async def north(self):
        await self.inspect_building("North")

    async def south(self):
        await self.inspect_building("South")

    async def east(self):
        await self.inspect_building("East")

    async def west(self):
        await self.inspect_building("West")

    async def open_window(self):

        self.flags["window_open"] = True

        await self.send(
            "T H E   W I N D O W   O P E N S",
            (
                "Cold air floods the apartment.\n\n"
                "For the first time, the rain "
                "sounds as though it is moving naturally."
            )
        )

    # ======================================
    # LOCATION 06 — HALLWAY
    # ======================================

    async def hallway(self):

        await self.panel(
            "T H E   H A L L W A Y",
            (
                "The apartment door stands at the end "
                "of a narrow corridor.\n\n"
                "A strange control panel is embedded "
                "in the wall.\n\n"
                "The ceiling light flickers."
            ),
            [
                ("Apartment Door", self.apartment_door),
                ("Control Panel", self.control_panel),
                ("Return", self.main_menu)
            ]
        )

    async def apartment_door(self):

        await self.panel(
            "T H E   A P A R T M E N T   D O O R",
            (
                "The door appears unlocked.\n\n"
                "Beyond it, you can hear the rain.\n\n"
                "Something about this feels too easy."
            ),
            [
                ("Open Door", self.false_exit),
                ("Return", self.hallway)
            ]
        )

    def release_conditions(self):

        return all(
            self.flags[key]
            for name, key in ANCHORS
        )

    async def false_exit(self):

        if self.loop_elapsed() >= LOOP_DURATION:

            await self.reset_loop()
            return

        if (
            self.flags["door_ready"]
            and self.release_conditions()
        ):

            await self.finish(True)
            return

        await self.lose_time(
            45,
            "You attempted to leave before breaking the loop."
        )

        if self.active:

            await self.send(
                "N O T   Y E T",
                (
                    "You open the door.\n\n"
                    "Beyond it, you see the hallway "
                    "of another apartment.\n\n"
                    "You step forward.\n\n"
                    "Two cups of coffee sit on the table.\n\n"
                    "You are back where you started."
                )
            )

    # CONTROL PANEL

    async def control_panel(self):

        await self.panel(
            "T H E   C O N T R O L   P A N E L",
            (
                "Seven small indicators surround "
                "a final input terminal.\n\n"
                "A sentence is engraved beneath them.\n\n"
                "*The machine cannot release what "
                "the apartment still remembers.*"
            ),
            [
                ("Inspect Indicators", self.indicators),
                ("Activate Release", self.activate_release),
                ("Return", self.hallway)
            ]
        )

    async def indicators(self):

        description = "\n".join(
            f"**{name}:** "
            f"{'●' if self.flags[key] else '○'}"
            for name, key in ANCHORS
        )

        await self.panel(
            "T H E   S E V E N   I N D I C A T O R S",
            (
                f"{description}\n\n"
                "*Seven things bind the apartment "
                "to this moment.*"
            ),
            [
                ("Activate Release", self.activate_release),
                ("Return", self.main_menu)
            ]
        )

    async def activate_release(self):

        if not self.release_conditions():

            await self.lose_time(
                20,
                "The machine rejects an incomplete sequence."
            )

            if self.active:

                await self.send(
                    "R E L E A S E   D E N I E D",
                    (
                        "The indicators flicker violently.\n\n"
                        "Not all conditions have been satisfied."
                    )
                )

            return

        await self.code_button(
            "T H E   F I N A L   W O R D",
            (
                "The machine awaits one final word.\n\n"
                "*Tell her what she needs to hear.*"
            ),
            "Release",
            len(self.final_phrase)
        )

    # ======================================
    # PUZZLE VALIDATION
    # ======================================

    async def check_code(self, target, code):

        if self.loop_elapsed() >= LOOP_DURATION:

            await self.reset_loop()
            return

        # ARCHIVE BOX

        if target == "Archive":

            if self.flags["archive_open"]:
                return

            if code != self.archive_code:

                await self.lose_time(
                    15,
                    "The archive rejects your combination."
                )

                return

            self.flags["archive_open"] = True

            await self.add_item(
                "Clock Key",
                "A narrow key belonging to the clock."
            )

            await self.remember(
                "Research Document",
                (
                    "**PROJECT: TEMPORAL RESTORATION**\n\n"
                    "The apartment is anchored by seven "
                    "physical conditions.\n\n"
                    "The final release word is hidden "
                    "inside the emergency broadcast.\n\n"
                    "The clock must be aligned after 11:58:30.\n\n"
                    "No physical object survives restoration."
                )
            )

        # RADIO FREQUENCY

        elif target == "Radio":

            if code != self.frequency:

                await self.lose_time(
                    20,
                    "The wrong frequency distorts time."
                )

                return

            self.flags["radio_tuned"] = True

            await self.remember(
                "Emergency Broadcast",
                (
                    "A woman's voice emerges from the radio.\n\n"
                    "*If you are hearing this, "
                    "you have already failed before.*\n\n"
                    "*Please. Let me go.*\n\n"
                    "The broadcast repeats one final word:\n\n"
                    f"**{self.final_phrase}**"
                )
            )

            await self.send(
                "S I G N A L   E S T A B L I S H E D",
                "The radio continues transmitting."
            )

        # FINAL RELEASE WORD

        elif target == "Release":

            if not self.release_conditions():

                await self.send(
                    "R E L E A S E   D E N I E D",
                    "The seven conditions are no longer satisfied."
                )

                return

            if code.upper() != self.final_phrase:

                await self.lose_time(
                    30,
                    "The apartment refuses your answer."
                )

                return

            self.flags["door_ready"] = True

            await self.panel(
                "T H E   L O O P   I S   B R O K E N",
                (
                    "The clock stops moving backward.\n\n"
                    "The woman outside falls silent.\n\n"
                    "For the first time, the apartment "
                    "feels empty.\n\n"
                    "*Leave before midnight.*"
                ),
                [
                    ("Leave Apartment", self.false_exit)
                ]
            )

    # ======================================
    # AUTOMATIC INTERRUPTION SYSTEM
    # ======================================

    async def start_events(self):

        self.event_task = asyncio.create_task(
            self.event_loop()
        )

    async def event_loop(self):

        try:

            while self.active:

                async with self.action_lock:

                    if not self.active:
                        return

                    if self.remaining() <= 0:

                        await self.finish(False)
                        return

                    elapsed = self.loop_elapsed()

                    if elapsed >= LOOP_DURATION:

                        await self.reset_loop()

                    else:

                        for event_time, name in self.schedule:

                            if (
                                elapsed >= event_time
                                and name not in self.event_history
                            ):

                                self.event_history.add(name)

                                try:
                                    await self.trigger_event(name)

                                except discord.NotFound:
                                    return

                                except Exception:
                                    logging.exception(
                                        f"Time Loop event failed: {name}"
                                    )

                await asyncio.sleep(1)

        except asyncio.CancelledError:
            return

    # ======================================
    # MIDNIGHT RESET
    # ======================================

    async def reset_loop(self):

        if not self.active:
            return

        if self.remaining() <= 0:

            await self.finish(False)
            return

        self.loop_id += 1

        await self.disable_events()

        self.reset_physical_state()
        self.loop_started = time.monotonic()

        await self.send(
            "1 2 : 0 0   A M",
            (
                "The telephone falls silent.\n\n"
                "The rain stops.\n\n"
                "For a moment, you cannot hear "
                "your own heartbeat.\n\n"
                "You close your eyes.\n\n"
                f"{divider()}\n\n"
                "**November 17, 1972.**\n"
                "**11:55 PM.**\n\n"
                "Two cups of coffee sit on the dining table.\n"
                "One is still warm.\n\n"
                "*Not again.*\n\n"
                f"**LOOP {self.loop_id:02d}**\n\n"
                "`Inventory reset.`\n"
                "`Environment restored.`\n"
                "`Journal retained.`\n\n"
                f"**Time remaining:** "
                f"`{format_time(self.remaining())}`"
            )
        )

        await self.update_timer()
        await self.main_menu()

    # ======================================
    # INTERRUPTION CHOICE HANDLER
    # ======================================

    def choice(
        self,
        label,
        outcome="",
        cost=0,
        reason="Time slips away.",
        memory=None,
        action=None,
        flag=None,
        reset=False
    ):

        async def selected():

            if flag:
                self.flags[flag] = True

            if cost:

                await self.lose_time(
                    cost,
                    reason
                )

            if not self.active:
                return

            if outcome:

                await self.send(
                    "C O N S E Q U E N C E",
                    outcome
                )

            if memory:

                await self.remember(
                    memory[0],
                    memory[1]
                )

            if action:

                await action()

            if reset and self.active:

                await self.reset_loop()

        return label, selected

    async def interruption(
        self,
        event_id,
        title,
        description,
        choices,
        default_index=None,
        duration=20
    ):

        if not self.active:
            return

        generation = self.generation
        loop_id = self.loop_id

        resolved = False

        expires = time.monotonic() + duration

        view = ActionView(timeout=duration)

        self.pending_events.add(event_id)

        async def resolve(interaction, action):

            nonlocal resolved

            if not await self.validate(
                interaction,
                generation,
                loop_id
            ):
                return

            if (
                resolved
                or time.monotonic() >= expires
            ):

                await private_reply(
                    interaction,
                    "This opportunity has passed."
                )

                return

            resolved = True

            await interaction.response.defer()

            view.stop()

            async with self.action_lock:

                if not await self.validate(
                    interaction,
                    generation,
                    loop_id
                ):
                    return

                self.pending_events.discard(event_id)

                await remove_view(interaction.message)

                if self.loop_elapsed() >= LOOP_DURATION:

                    await self.reset_loop()
                    return

                await action()

        for label, action in choices:

            async def callback(
                interaction,
                selected=action
            ):

                await resolve(
                    interaction,
                    selected
                )

            view.add_action(label, callback)

        message = await self.send(
            title,
            (
                f"*{self.fictional_time()}*\n\n"
                f"{description}\n\n"
                f"{divider()}\n\n"
                f"**You have {duration} seconds to respond.**"
            ),
            view,
            DARK_RED
        )

        self.event_messages.append(message)

        async def expire():

            nonlocal resolved

            await asyncio.sleep(duration)

            if resolved:
                return

            resolved = True
            view.stop()

            async with self.action_lock:

                if (
                    not self.active
                    or self.generation != generation
                    or self.loop_id != loop_id
                ):
                    return

                self.pending_events.discard(event_id)

                await remove_view(message)

                if self.remaining() <= 0:
                    return

                if self.loop_elapsed() >= LOOP_DURATION:
                    return

                if default_index is not None:

                    await choices[default_index][1]()

                else:

                    await self.send(
                        "O P P O R T U N I T Y   L O S T",
                        "*The moment passes.*"
                    )

        asyncio.create_task(expire())

    # ======================================
    # EVENT SELECTION
    # ======================================

    async def trigger_event(self, name):

        if name == "first_call":

            if not self.flags["phone_disconnected"]:
                await self.first_call()

        elif name == "visitor":

            await self.visitor_event()

        elif name == "second_call":

            if not self.flags["phone_disconnected"]:
                await self.second_call()

        elif name == "random_one":

            event = random.choice([
                self.mirror_event,
                self.blackout_event,
                self.envelope_event
            ])

            await event()

        elif name == "random_two":

            event = random.choice([
                self.record_event,
                self.scream_event,
                self.stranger_event
            ])

            await event()

        elif name == "final_event":

            await self.final_event()

    # ======================================
    # EVENT 01 — THE FIRST TELEPHONE CALL
    # ======================================

    async def first_call(self):

        await self.interruption(
            "first_call",
            "T H E   T E L E P H O N E   R I N G S",
            (
                "The telephone rings unexpectedly.\n\n"
                "You lift the receiver.\n\n"
                "A familiar voice speaks before "
                "you can say anything.\n\n"
                "*I can tell you what happened that night. "
                "But you must listen until I'm finished.*"
            ),
            [
                self.choice(
                    "Listen",
                    cost=60,
                    reason="You listened until the voice finished.",
                    flag="first_call_answered",
                    memory=(
                        "The First Caller",
                        (
                            "The apartment is not "
                            "keeping you alive.\n\n"
                            "It is keeping someone else alive.\n\n"
                            "*Break the seven anchors "
                            "before midnight.*"
                        )
                    )
                ),

                self.choice(
                    "Demand Answers",
                    cost=30,
                    reason="The caller refuses to speak quickly.",
                    memory=(
                        "The Caller",
                        "There are seven anchors."
                    )
                ),

                self.choice(
                    "Hang Up",
                    "The telephone eventually falls silent."
                )
            ],
            default_index=2
        )

    # ======================================
    # EVENT 02 — THE VISITOR
    # ======================================

    async def visitor_event(self):

        await self.interruption(
            "visitor",
            "T H R E E   K N O C K S",
            (
                "Three slow knocks interrupt the silence.\n\n"
                "A woman's voice emerges from behind the door.\n\n"
                "*Please. I know you're in there. "
                "You promised you wouldn't leave me again.*\n\n"
                "The doorknob begins to turn."
            ),
            [
                self.choice(
                    "Open Door",
                    (
                        "She steps inside.\n\n"
                        "For a moment, you recognize her face.\n\n"
                        "Everything goes black."
                    ),
                    cost=90,
                    reason="You let the visitor inside.",
                    reset=True
                ),

                self.choice(
                    "Look Through Peephole",
                    memory=(
                        "The Visitor",
                        (
                            "The woman outside has no reflection "
                            "in the hallway window.\n\n"
                            "The apartment is preserving "
                            "something that should have ended."
                        )
                    )
                ),

                self.choice(
                    "Remain Silent",
                    "Her footsteps slowly disappear."
                )
            ],
            default_index=2
        )

    # ======================================
    # EVENT 03 — THE SECOND CALL
    # ======================================

    async def second_call(self):

        await self.interruption(
            "second_call",
            "I T   R I N G S   A G A I N",
            (
                "The telephone begins ringing violently.\n\n"
                "You recognize the rhythm.\n\n"
                "For some reason, your wrist begins to burn."
            ),
            [
                self.choice(
                    "Answer",
                    (
                        "The voice on the other end is your own.\n\n"
                        "*Don't answer the second time.*\n\n"
                        "You should have remembered."
                    ),
                    cost=75,
                    reason="You answered the second call.",
                    reset=True
                ),

                self.choice(
                    "Ignore",
                    "The telephone rings until it stops.",
                    flag="second_call_ignored"
                ),

                self.choice(
                    "Disconnect",
                    action=self.disconnect_phone
                )
            ],
            default_index=1
        )

    # ======================================
    # EVENT 04 — THE REFLECTION
    # ======================================

    async def mirror_event(self):

        if (
            self.flags["mirror_covered"]
            or self.flags["mirror_broken"]
        ):

            await self.envelope_event()
            return

        await self.interruption(
            "mirror",
            "Y O U R   R E F L E C T I O N   M O V E S",
            (
                "Your reflection raises its hand.\n\n"
                "You haven't moved.\n\n"
                "It begins writing against the glass.\n\n"
                "The longer you watch, "
                "the faster your watch ticks."
            ),
            [
                self.choice(
                    "Keep Watching",
                    cost=45,
                    reason="Your reflection stole your time.",
                    memory=(
                        "The Reflection's Warning",
                        (
                            "*The witness must be blinded "
                            "before the machine is released.*"
                        )
                    )
                ),

                self.choice(
                    "Break Mirror",
                    (
                        "The glass shatters.\n\n"
                        "The writing disappears with it."
                    ),
                    cost=20,
                    reason="The shattered reflection resists.",
                    flag="mirror_broken"
                ),

                self.choice(
                    "Look Away",
                    "You refuse to acknowledge the reflection."
                )
            ],
            default_index=2
        )

    # ======================================
    # EVENT 05 — BLACKOUT
    # ======================================

    async def blackout_event(self):

        await self.interruption(
            "blackout",
            "T H E   L I G H T S   G O   O U T",
            (
                "The apartment falls into darkness.\n\n"
                "Something begins scratching inside the walls.\n\n"
                "You hear a woman's breathing."
            ),
            [
                self.choice(
                    "Investigate",
                    cost=35,
                    reason="You wandered through the darkness.",
                    memory=(
                        "The Electrical Current",
                        (
                            "The machine continues operating "
                            "after the apartment loses power.\n\n"
                            "The fuse panel is one of its anchors."
                        )
                    )
                ),

                self.choice(
                    "Cut Power",
                    action=self.cut_power
                ),

                self.choice(
                    "Wait",
                    (
                        "The lights eventually return.\n\n"
                        "Something moves behind you."
                    )
                )
            ],
            default_index=2
        )

    # ======================================
    # EVENT 06 — THE ENVELOPE
    # ======================================

    async def envelope_event(self):

        await self.interruption(
            "envelope",
            "S O M E T H I N G   U N D E R   T H E   D O O R",
            (
                "An unmarked envelope slides across the floor.\n\n"
                "The paper is warm.\n\n"
                "Your name has been written on the back."
            ),
            [
                self.choice(
                    "Open Envelope",
                    cost=30,
                    reason="The envelope contains a memory.",
                    memory=(
                        "The Unmarked Envelope",
                        (
                            "The correct broadcast originates "
                            f"from the {self.station} building."
                        )
                    )
                ),

                self.choice(
                    "Destroy",
                    (
                        "You tear the envelope into pieces.\n\n"
                        "The handwriting fades."
                    )
                ),

                self.choice(
                    "Ignore",
                    "The envelope remains on the floor."
                )
            ],
            default_index=2
        )

    # ======================================
    # EVENT 07 — THE RECORD PLAYER
    # ======================================

    async def record_event(self):

        await self.interruption(
            "record",
            "T H E   M U S I C   S T O P S",
            (
                "The record player stops abruptly.\n\n"
                "A voice whispers from beneath the needle.\n\n"
                "*You haven't been listening properly.*"
            ),
            [
                self.choice(
                    "Play Backward",
                    action=self.reverse_record
                ),

                self.choice(
                    "Restart",
                    "The melody begins again.",
                    cost=25,
                    reason="The melody repeats a forgotten moment."
                ),

                self.choice(
                    "Ignore",
                    "The record begins playing by itself."
                )
            ],
            default_index=2
        )

    # ======================================
    # EVENT 08 — THE SCREAM
    # ======================================

    async def scream_event(self):

        await self.interruption(
            "scream",
            "S O M E O N E   S C R E A M S",
            (
                "A woman screams somewhere beyond the balcony.\n\n"
                "You recognize her voice.\n\n"
                "You cannot remember where you've heard it."
            ),
            [
                self.choice(
                    "Investigate",
                    cost=40,
                    reason="You followed the scream.",
                    memory=(
                        "The Woman Outside",
                        (
                            "The scream comes from "
                            "every direction at once.\n\n"
                            "Opening the window allows "
                            "the apartment to breathe."
                        )
                    )
                ),

                self.choice(
                    "Hide",
                    (
                        "You wait for the screaming to stop.\n\n"
                        "A considerable amount of time disappears."
                    ),
                    cost=15,
                    reason="You remained hidden in the darkness."
                ),

                self.choice(
                    "Ignore",
                    "The scream fades into the rain."
                )
            ],
            default_index=2
        )

    # ======================================
    # EVENT 09 — THE STRANGER'S BARGAIN
    # ======================================

    async def stranger_event(self):

        if "stranger" in self.once_events:

            await self.record_event()
            return

        self.once_events.add("stranger")

        await self.interruption(
            "stranger",
            "K N O W L E D G E   C O M E S   A T   A   P R I C E",
            (
                "A stranger sits at the dining table.\n\n"
                "Three sealed envelopes lie before him.\n\n"
                "*You've been here before, haven't you?*\n\n"
                "He smiles.\n\n"
                "*I can help you. But nothing is free.*"
            ),
            [
                self.choice(
                    "White Envelope",
                    cost=30,
                    reason="Knowledge comes at a price.",
                    memory=(
                        "White Envelope",
                        (
                            "The archive combination is "
                            f"**{self.archive_code}**."
                        )
                    )
                ),

                self.choice(
                    "Black Envelope",
                    cost=120,
                    reason="The stranger takes two minutes.",
                    memory=(
                        "Black Envelope",
                        (
                            "Sever the telephone.\n"
                            "Cover the mirror.\n"
                            "Burn the letter.\n"
                            "Tune the radio.\n"
                            "Align the clock after 11:58:30.\n"
                            "Cut the power.\n"
                            "Open the window.\n\n"
                            "*Then activate the release.*"
                        )
                    )
                ),

                self.choice(
                    "Red Envelope",
                    (
                        "*Open the apartment door "
                        "before completing the machine.*\n\n"
                        "The handwriting looks unfamiliar.\n\n"
                        "The stranger begins laughing."
                    ),
                    cost=60,
                    reason="You accepted the stranger's deception."
                ),

                self.choice(
                    "Refuse",
                    (
                        "The stranger smiles.\n\n"
                        "*Perhaps next time.*\n\n"
                        "He disappears."
                    )
                )
            ],
            default_index=3
        )

    # ======================================
    # EVENT 10 — THE FINAL MOMENTS
    # ======================================

    async def final_event(self):

        await self.interruption(
            "final_event",
            "M I D N I G H T   A P P R O A C H E S",
            (
                "The walls begin trembling.\n\n"
                "A woman whispers your name.\n\n"
                "*Would you like to know the truth?*\n\n"
                "The apartment waits for your response."
            ),
            [
                self.choice(
                    "Listen",
                    cost=25,
                    reason="You surrendered another fragment of time.",
                    memory=(
                        "The Final Warning",
                        (
                            "The release must be activated "
                            "before midnight.\n\n"
                            "Breaking the anchors is not enough.\n\n"
                            "You must leave through the door."
                        )
                    )
                ),

                self.choice(
                    "Continue Working",
                    (
                        "You refuse to let the apartment "
                        "distract you."
                    )
                )
            ],
            default_index=1,
            duration=15
        )

    # ======================================
    # HINT SYSTEM
    # ======================================

    async def hint(self):

        hints = [
            (
                "The seven indicators correspond "
                "to seven physical conditions."
            ),

            (
                "The archive, reversed record and broadcast "
                "explain the clock mechanism."
            ),

            (
                "Knowledge survives midnight. "
                "Physical progress does not.\n\n"
                "Prepare everything within one final loop."
            )
        ]

        if self.hints_used >= len(hints):

            await self.send(
                "N O   H I N T S   R E M A I N",
                "*The apartment offers no further mercy.*"
            )

            return

        hint = hints[self.hints_used]

        self.hints_used += 1

        await self.lose_time(
            45,
            "The apartment demands payment for assistance."
        )

        if self.active:

            await self.send(
                "A   F R A G M E N T   O F   T R U T H",
                (
                    f"*{hint}*\n\n"
                    f"**Hints remaining:** "
                    f"{len(hints) - self.hints_used}/3"
                )
            )

    # ======================================
    # VICTORY ENDING
    # ======================================

    async def victory(self):

        await self.send(
            "T O M O R R O W   F I N A L L Y   C A M E",
            (
                "The apartment falls silent.\n\n"
                "You turn the doorknob one final time.\n\n"
                "The hallway is empty.\n\n"
                "Behind you, the record slowly stops spinning.\n\n"
                "The telephone does not ring.\n\n"
                "The coffee has gone cold.\n\n"
                "You step outside.\n\n"
                "For the first time, the rain touches your skin.\n\n"
                "Somewhere in the distance, "
                "a clock strikes midnight.\n\n"
                f"{divider()}\n\n"
                "**November 18, 1972.**\n"
                "**12:01 AM.**\n\n"
                "*You cannot change what happened.*\n\n"
                "*But you can finally let it go.*\n\n"
                f"{divider()}\n\n"
                "**STATUS:** ESCAPED\n"
                "**Difficulty:** ★★★★★\n"
                f"**Loops experienced:** {self.loop_id}\n"
                f"**Time remaining:** "
                f"`{format_time(self.remaining())}`\n"
                f"**Hints used:** {self.hints_used}/3\n\n"
                "This channel will close in 10 minutes."
            ),
            color=RED
        )

# ==========================================
# AUTOMATIC MAP REGISTRATION
# ==========================================

ROOM_CLASS = TimeLoopRoom