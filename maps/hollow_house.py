import asyncio
import random
import time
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
    RED,
    DARK_RED
)

# ==========================================
# MAP CONFIGURATION
# ==========================================

MAP = {
    "id": "hollow_house",
    "number": "004",
    "name": "The Hollow House",
    "difficulty": "★★★★☆",
    "description": (
        "The house knows your name. "
        "Do not let it learn your voice."
    ),
    "duration": 1800,
    "replay": False
}

# ==========================================
# THE HOLLOW HOUSE
# ==========================================

class HollowHouse(EscapeRoom):

    async def setup(self):

        self.names = ["Iris", "Edith", "Clara"]

        self.real_name = random.choice(self.names)

        self.keepsakes = dict(zip(
            self.names,
            random.sample(
                ["Moth", "Rose", "Moon"],
                3
            )
        ))

        self.real_keepsake = (
            self.keepsakes[self.real_name]
        )

        self.phrase = random.choice([
            "Wait for me beneath the willow.",
            "The moon will guide you home.",
            "Even winter forgets the snow."
        ])

        self.paintings = random.sample(
            ["Crow", "Rose", "Key", "Moth"],
            4
        )

        self.cipher = dict(zip(
            self.paintings,
            random.sample(
                list("0123456789"),
                4
            )
        ))

        self.safe_code = "".join(
            self.cipher[symbol]
            for symbol in self.paintings
        )

        self.incident_order = random.sample(
            ["Bell", "Lamp", "Door"],
            3
        )

        self.breaker_order = list(
            reversed(self.incident_order)
        )

        self.safe_open = False
        self.breaker_solved = False
        self.voice_verified = False
        self.door_unsealed = False

        self.ritual_step = 0

        self.events_seen = set()

        self.event_schedule = [
            (random.randint(15, 25), "knocking"),
            (random.randint(65, 85), "false_toru"),
            (random.randint(125, 155), "child"),
            (random.randint(200, 235), "blackout"),
            (random.randint(290, 340), "mirror"),
            (random.randint(410, 460), "bargain"),
            (random.randint(600, 660), "footsteps"),
            (random.randint(850, 910), "whispers")
        ]

        wrong_names = [
            name for name in self.names
            if name != self.real_name
        ]

        self.voices = [
            {
                "real": True,
                "text": (
                    f"*My name is {self.real_name}.*\n\n"
                    f"*{self.phrase}*\n\n"
                    "*Please don't open the door for it.*"
                )
            },
            {
                "real": False,
                "text": (
                    f"*My name is {self.real_name}.*\n\n"
                    "*The stars remember everything.*\n\n"
                    "*Open the front door. "
                    "I'm waiting outside.*"
                )
            },
            {
                "real": False,
                "text": (
                    f"*My name is {wrong_names[0]}.*\n\n"
                    f"*{self.phrase}*\n\n"
                    "*Come closer. Let me see your face.*"
                )
            }
        ]

        random.shuffle(self.voices)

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
                "You are trapped inside "
                "an abandoned house, alone."
            )

        else:

            opening = (
                "You are trapped inside an abandoned house "
                f"with {player_mentions(self.players)}."
            )

        await self.send(
            "004 — T H E   H O L L O W   H O U S E",
            (
                "★★★★☆\n\n"
                "*The house knows your name. "
                "Do not let it learn your voice.*\n\n"
                f"{divider()}\n\n"
                f"{opening}\n\n"
                "You have **30 minutes to escape** before "
                "the house takes your voice and seals "
                "every exit forever.\n\n"
                "The house has been abandoned since 1936.\n\n"
                "A child disappeared here on a winter evening. "
                "Her body was never found.\n\n"
                "For decades, people claimed they could hear "
                "her crying through the walls.\n\n"
                "You didn't believe them.\n\n"
                "Not until you arrived.\n\n"
                "The front door closes behind you. "
                "A grandfather clock begins ticking, "
                "although its hands are missing.\n\n"
                "Somewhere upstairs, a music box plays "
                "a distorted lullaby.\n\n"
                "Then you hear something far worse.\n\n"
                "A voice calls your name from the basement.\n\n"
                "**It sounds exactly like you.**"
            )
        )

    # ======================================
    # MAIN NAVIGATION
    # ======================================

    async def main_menu(self):

        await self.panel(
            "T H E   H O L L O W   H O U S E",
            (
                "The floorboards creak beneath your feet.\n\n"
                "You cannot tell whether the sound "
                "of breathing belongs to you.\n\n"
                "Where would you like to go?"
            ),
            [
                ("Entrance Hall", self.hall),
                ("Nursery", self.nursery),
                ("Library", self.library),
                ("Archive", self.archive),
                ("Cellar", self.cellar),
                ("Seance Room", self.seance),
                ("Inventory", self.show_inventory),
                ("Journal", self.show_journal),
                ("Request Hint", self.hint)
            ]
        )

    # ======================================
    # LOCATION 01 — ENTRANCE HALL
    # ======================================

    async def hall(self):

        await self.panel(
            "T H E   E N T R A N C E   H A L L",
            (
                "A chandelier hangs crookedly "
                "above the entrance.\n\n"
                "Four paintings line the staircase.\n\n"
                "A household register lies beneath "
                "a thick layer of dust.\n\n"
                "Something has scratched the inside "
                "of the front door."
            ),
            [
                ("Inspect Paintings", self.painting_wall),
                ("Read Register", self.register),
                ("Inspect Clock", self.clock),
                ("Front Door", self.front_door),
                ("Return", self.main_menu)
            ]
        )

    async def painting_wall(self):

        order = "\n".join(
            f"{index + 1}. {symbol}"
            for index, symbol in enumerate(self.paintings)
        )

        await self.remember(
            "The Four Paintings",
            (
                "From left to right:\n\n"
                f"{order}\n\n"
                "A plaque beneath them reads:\n\n"
                "*Every image has a numerical identity.*"
            )
        )

    async def register(self):

        records = "\n\n".join(
            f"**{name}**\n"
            f"Personal emblem: {emblem}"
            for name, emblem in self.keepsakes.items()
        )

        await self.remember(
            "Household Register",
            (
                "**Registered residents — 1936**\n\n"
                f"{records}\n\n"
                "One of these three names belongs "
                "to the child who disappeared."
            )
        )

    async def clock(self):

        await self.send(
            "T H E   H A N D L E S S   C L O C K",
            (
                "The clock has no hands.\n\n"
                "Its pendulum has been removed.\n\n"
                "Yet the ticking grows louder "
                "when you stand beside it.\n\n"
                "Something whispers from inside:\n\n"
                "*It isn't me.*"
            )
        )

    async def front_door(self):

        if self.door_unsealed:

            await self.panel(
                "T H E   F R O N T   D O O R",
                (
                    "The lock has finally released.\n\n"
                    "Cold air enters through the doorway."
                ),
                [
                    ("Leave House", self.leave_house),
                    ("Return", self.main_menu)
                ]
            )

            return

        await self.panel(
            "T H E   F R O N T   D O O R",
            (
                "The door is sealed by an unfamiliar lock.\n\n"
                "There is no keyhole.\n\n"
                "Carved into the wood are the words:\n\n"
                "*The seal obeys the truth, not the living.*"
            ),
            [
                ("Force Door", self.force_door),
                ("Return", self.main_menu)
            ]
        )

    async def force_door(self):

        await self.lose_time(
            40,
            "The house refuses to let you leave."
        )

        if self.active:

            await self.send(
                "S O M E T H I N G   H O L D S   I T",
                (
                    "The door moves slightly.\n\n"
                    "Something enormous breathes "
                    "on the other side.\n\n"
                    "You instinctively step away."
                )
            )

    # ======================================
    # LOCATION 02 — NURSERY
    # ======================================

    async def nursery(self):

        await self.panel(
            "T H E   N U R S E R Y",
            (
                "The wallpaper has peeled away in strips.\n\n"
                "A small bed stands against the wall.\n\n"
                "A rocking horse moves gently, "
                "although the windows are closed.\n\n"
                "Something beneath the bed "
                "makes a scratching sound."
            ),
            [
                ("Inspect Blanket", self.blanket),
                ("Read Diary", self.diary),
                ("Look Under Bed", self.under_bed),
                ("Rocking Horse", self.rocking_horse),
                ("Return", self.main_menu)
            ]
        )

    async def blanket(self):

        await self.remember(
            "The Child's Blanket",
            (
                "A faded emblem has been embroidered "
                "into the corner of the blanket.\n\n"
                f"**{self.real_keepsake}**\n\n"
                "The name beside it has been torn away."
            )
        )

    async def diary(self):

        await self.remember(
            "The Child's Diary",
            (
                "*Mother used to say something "
                "before I went to sleep.*\n\n"
                f"*{self.phrase}*\n\n"
                "*Last night, I heard her outside my door.*\n\n"
                "*But she said the words wrong.*\n\n"
                "*I don't think it was Mother.*"
            )
        )

    async def under_bed(self):

        await self.send(
            "B E N E A T H   T H E   B E D",
            (
                "You kneel beside the bed.\n\n"
                "Two pale eyes stare back at you.\n\n"
                "You blink.\n\n"
                "There is nothing beneath it.\n\n"
                "Only a note:\n\n"
                "*The house can imitate "
                "a voice, but not a memory.*"
            )
        )

    async def rocking_horse(self):

        await self.send(
            "T H E   R O C K I N G   H O R S E",
            (
                "You place your hand on its wooden head.\n\n"
                "It stops moving.\n\n"
                "From somewhere upstairs, "
                "a child begins to laugh."
            )
        )

    # ======================================
    # LOCATION 03 — LIBRARY
    # ======================================

    async def library(self):

        await self.panel(
            "T H E   L I B R A R Y",
            (
                "Books have been scattered across the floor.\n\n"
                "A small illustrated dictionary "
                "rests beside an unlit candle.\n\n"
                "A newspaper clipping has been "
                "pinned to the wall."
            ),
            [
                ("Illustrated Dictionary", self.dictionary),
                ("Read Newspaper", self.newspaper),
                ("Inspect Walls", self.library_walls),
                ("Return", self.main_menu)
            ]
        )

    async def dictionary(self):

        entries = "\n".join(
            f"**{symbol}** — {self.cipher[symbol]}"
            for symbol in [
                "Crow", "Rose", "Key", "Moth"
            ]
        )

        await self.remember(
            "Illustrated Dictionary",
            (
                "**Household identification system:**\n\n"
                f"{entries}\n\n"
                "*Pictures were assigned numbers "
                "to conceal private household records.*"
            )
        )

    async def newspaper(self):

        await self.remember(
            "Newspaper — December 1936",
            (
                "**LOCAL CHILD DISAPPEARS**\n\n"
                "Authorities searched the property "
                "for three consecutive days.\n\n"
                "The girl's father insisted that "
                "something inside the house had taken her.\n\n"
                "He claimed it had learned to speak "
                "in the voices of his family.\n\n"
                "No evidence of an intruder was discovered."
            )
        )

    async def library_walls(self):

        await self.send(
            "T H E   W A L L S",
            (
                "Long scratches cover the wooden panels.\n\n"
                "Someone has carved a sentence "
                "over and over again:\n\n"
                "*DON'T BELIEVE THE FIRST VOICE.*"
            )
        )

    # ======================================
    # LOCATION 04 — ARCHIVE
    # ======================================

    async def archive(self):

        await self.panel(
            "T H E   A R C H I V E",
            (
                "The room is filled with sealed documents.\n\n"
                "An iron safe stands beside a broken cabinet.\n\n"
                "Four empty spaces surround "
                "its numerical combination lock."
            ),
            [
                ("Unlock Safe", self.safe),
                ("Read Cabinet Note", self.cabinet_note),
                ("Return", self.main_menu)
            ]
        )

    async def cabinet_note(self):

        await self.remember(
            "The Archivist's Note",
            (
                "*The order hangs in the entrance hall.*\n\n"
                "*Their meanings are hidden among the books.*"
            )
        )

    async def safe(self):

        if self.safe_open:

            await self.send(
                "T H E   E M P T Y   S A F E",
                "Everything has been collected."
            )

            return

        await self.code_button(
            "T H E   I R O N   S A F E",
            (
                "The lock requires four digits.\n\n"
                "Four small paintings are engraved "
                "above the keypad."
            ),
            "Archive Safe",
            4
        )

    async def check_code(self, target, code):

        if target != "Archive Safe":
            return

        if self.safe_open:
            return

        if code != self.safe_code:

            await self.lose_time(
                20,
                "The safe rejects your combination."
            )

            if self.active:

                await self.send(
                    "I N C O R R E C T",
                    "The lock refuses to move."
                )

            return

        self.safe_open = True

        await self.send(
            "T H E   S A F E   O P E N S",
            (
                "The mechanism clicks.\n\n"
                "Inside lies a brass key "
                "and a handwritten incident report."
            )
        )

        await self.add_item(
            "Cellar Key",
            "A heavy key marked CELLAR."
        )

        incidents = {
            "Bell": "The servant bell rang by itself.",
            "Lamp": "Every lamp extinguished simultaneously.",
            "Door": "The nursery door locked from the outside."
        }

        moments = ["11:41 PM", "11:46 PM", "11:52 PM"]

        report = "\n\n".join(
            f"**{moment}**\n{incidents[event]}"
            for moment, event in zip(
                moments,
                self.incident_order
            )
        )

        await self.remember(
            "Incident Report — November 1936",
            (
                f"{report}\n\n"
                "*The disturbances began in this order.*\n\n"
                "*The emergency mechanism was designed "
                "to undo them.*"
            )
        )

        await self.remember(
            "The Father's Confession",
            (
                "*My daughter is still somewhere inside.*\n\n"
                "*I built a device to separate her voice "
                "from the thing pretending to be her.*\n\n"
                "*Her name and her mother's lullaby "
                "are the only reliable proof of her identity.*"
            )
        )

    # ======================================
    # LOCATION 05 — CELLAR
    # ======================================

    async def cellar(self):

        if "Cellar Key" not in self.inventory:

            await self.send(
                "T H E   L O C K E D   C E L L A R",
                (
                    "A heavy iron lock seals the cellar door.\n\n"
                    "Something whispers through the keyhole.\n\n"
                    "*I've been waiting for you.*"
                )
            )

            return

        await self.panel(
            "T H E   C E L L A R",
            (
                "The brass key turns reluctantly.\n\n"
                "You descend into a freezing room.\n\n"
                "Three switches are mounted "
                "on a strange electrical mechanism.\n\n"
                "Beside it stands a locked compartment.\n\n"
                "There are handprints on the ceiling."
            ),
            [
                ("Inspect Mechanism", self.mechanism),
                ("Operate Switches", self.breaker),
                ("Inspect Handprints", self.handprints),
                ("Return", self.main_menu)
            ]
        )

    async def mechanism(self):

        await self.remember(
            "Emergency Mechanism",
            (
                "Three switches bear the symbols:\n\n"
                "**Bell — Lamp — Door**\n\n"
                "An engraving reads:\n\n"
                "*Undo what happened.*\n\n"
                "*The last disturbance must be "
                "the first to be silenced.*"
            )
        )

    async def handprints(self):

        await self.send(
            "T H E   H A N D P R I N T S",
            (
                "The handprints begin near the floor "
                "and continue vertically up the wall.\n\n"
                "They lead across the ceiling.\n\n"
                "Whatever left them was not walking."
            )
        )

    async def breaker(self):

        if "Cellar Key" not in self.inventory:
            return

        if self.breaker_solved:

            await self.send(
                "T H E   M E C H A N I S M",
                "The mechanism is already operational."
            )

            return

        await self.select_switch(())

    async def select_switch(self, selected):

        if self.breaker_solved:
            return

        if len(selected) == 3:

            if list(selected) != self.breaker_order:

                await self.lose_time(
                    35,
                    "The mechanism activates in the wrong order."
                )

                if self.active:

                    await self.panel(
                        "T H E   H O U S E   S C R E A M S",
                        (
                            "A shriek travels through the pipes.\n\n"
                            "The switches reset themselves."
                        ),
                        [
                            ("Try Again", self.breaker),
                            ("Return", self.main_menu)
                        ]
                    )

                return

            self.breaker_solved = True

            await self.send(
                "T H E   M E C H A N I S M   A W A K E N S",
                (
                    "The three switches lock into position.\n\n"
                    "A hidden compartment opens.\n\n"
                    "Inside lies a wax recording cylinder."
                )
            )

            await self.add_item(
                "Wax Cylinder",
                (
                    "An old recording cylinder containing "
                    "three separate voices.\n\n"
                    "It belongs to the phonograph "
                    "in the seance room."
                )
            )

            return

        options = []

        for symbol in ["Bell", "Lamp", "Door"]:

            if symbol in selected:
                continue

            async def choose(value=symbol):

                await self.select_switch(
                    selected + (value,)
                )

            options.append((symbol, choose))

        options.append(
            ("Return", self.cellar)
        )

        await self.panel(
            "T H E   E M E R G E N C Y   S W I T C H E S",
            (
                f"**Position:** {len(selected) + 1}/3\n\n"
                f"**Sequence:** "
                f"{' — '.join(selected) or 'None'}\n\n"
                "Choose the next switch."
            ),
            options
        )

    # ======================================
    # LOCATION 06 — SEANCE ROOM
    # ======================================

    async def seance(self):

        await self.panel(
            "T H E   S E A N C E   R O O M",
            (
                "A circular table stands in darkness.\n\n"
                "Three chairs surround a single burning candle.\n\n"
                "An antique phonograph rests beside "
                "a sealed mirror.\n\n"
                "Someone has drawn a circle "
                "around the table.\n\n"
                "There are four chairs reflected "
                "in the mirror."
            ),
            [
                ("Phonograph", self.phonograph),
                ("Inspect Circle", self.circle),
                ("Perform Ritual", self.ritual),
                ("Return", self.main_menu)
            ]
        )

    async def circle(self):

        await self.remember(
            "The Ritual Circle",
            (
                "Three instructions surround the circle:\n\n"
                "*Speak the name that was forgotten.*\n\n"
                "*Silence the house with the iron seal.*\n\n"
                "*Only then may the final latch be lifted.*\n\n"
                "A fourth sentence has been "
                "violently scratched out."
            )
        )

    async def phonograph(self):

        if "Wax Cylinder" not in self.inventory:

            await self.send(
                "T H E   P H O N O G R A P H",
                (
                    "The machine is missing "
                    "its recording cylinder."
                )
            )

            return

        await self.panel(
            "T H E   T H R E E   V O I C E S",
            (
                "The cylinder begins turning.\n\n"
                "Three recordings emerge from the speaker.\n\n"
                "All three sound like the same child.\n\n"
                "Only one is telling the truth."
            ),
            [
                ("Listen to Voice A", self.voice_a),
                ("Listen to Voice B", self.voice_b),
                ("Listen to Voice C", self.voice_c),
                ("Identify Real Voice", self.identify_voice),
                ("Return", self.main_menu)
            ]
        )

    async def voice_a(self):
        await self.listen_voice(0)

    async def voice_b(self):
        await self.listen_voice(1)

    async def voice_c(self):
        await self.listen_voice(2)

    async def listen_voice(self, index):

        letters = ["A", "B", "C"]

        await self.remember(
            f"Recording {letters[index]}",
            self.voices[index]["text"]
        )

    async def identify_voice(self):

        if "Wax Cylinder" not in self.inventory:
            return

        if self.voice_verified:

            await self.send(
                "T H E   R E A L   V O I C E",
                "The child has already been identified."
            )

            return

        await self.panel(
            "W H I C H   O N E   I S   R E A L ?",
            (
                "The three voices wait in silence.\n\n"
                "*Choose carefully.*"
            ),
            [
                ("Voice A", self.confirm_a),
                ("Voice B", self.confirm_b),
                ("Voice C", self.confirm_c),
                ("Return", self.phonograph)
            ]
        )

    async def confirm_a(self):
        await self.confirm_voice(0)

    async def confirm_b(self):
        await self.confirm_voice(1)

    async def confirm_c(self):
        await self.confirm_voice(2)

    async def confirm_voice(self, index):

        if self.voice_verified:
            return

        if not self.voices[index]["real"]:

            await self.lose_time(
                55,
                "You trusted the thing inside the house."
            )

            if self.active:

                await self.send(
                    "T H A T   I S N ' T   H E R",
                    (
                        "The recording begins laughing.\n\n"
                        "The laugh gradually changes "
                        "until it sounds exactly like yours.\n\n"
                        "*Thank you for believing me.*"
                    )
                )

            return

        self.voice_verified = True

        await self.send(
            "T H E   C H I L D   I S   F O U N D",
            (
                "The other recordings fall silent.\n\n"
                "The remaining voice begins to cry.\n\n"
                "*You remembered me.*\n\n"
                "*It kept my name from me. "
                "It wanted everyone to forget.*\n\n"
                "*Please don't let it keep yours.*\n\n"
                "An object falls from beneath the phonograph."
            )
        )

        await self.add_item(
            "Iron Seal",
            (
                "A small iron medallion engraved "
                "with protective symbols.\n\n"
                "The father's final protection "
                "against the house."
            )
        )

    # ======================================
    # FINAL RITUAL
    # ======================================

    async def ritual(self):

        if self.door_unsealed:

            await self.front_door()
            return

        if not self.voice_verified:

            await self.send(
                "T H E   C I R C L E   I S   S I L E N T",
                (
                    "The ritual cannot begin until "
                    "the child's true voice is identified."
                )
            )

            return

        if "Iron Seal" not in self.inventory:

            await self.send(
                "T H E   S E A L   I S   M I S S I N G",
                "Something is still missing."
            )

            return

        options = []

        for name in self.names:

            async def speak(value=name):

                await self.ritual_action(
                    f"Speak {value}"
                )

            options.append(
                (f"Speak {name}", speak)
            )

        options.extend([
            ("Place Iron Seal", self.place_seal),
            ("Lift Latch", self.lift_latch),
            ("Blow Out Candle", self.blow_candle),
            ("Return", self.main_menu)
        ])

        await self.panel(
            "T H E   F I N A L   R I T U A L",
            (
                "The house begins trembling.\n\n"
                "The sealed mirror cracks.\n\n"
                f"**Ritual progress:** "
                f"{self.ritual_step}/3\n\n"
                "Perform the ritual in the correct order."
            ),
            options
        )

    async def place_seal(self):
        await self.ritual_action("Place Iron Seal")

    async def lift_latch(self):
        await self.ritual_action("Lift Latch")

    async def blow_candle(self):
        await self.ritual_action("Blow Out Candle")

    async def ritual_action(self, action):

        if self.door_unsealed:
            return

        if (
            not self.voice_verified
            or "Iron Seal" not in self.inventory
        ):
            return

        correct_order = [
            f"Speak {self.real_name}",
            "Place Iron Seal",
            "Lift Latch"
        ]

        expected = correct_order[self.ritual_step]

        if action != expected:

            self.ritual_step = 0

            await self.lose_time(
                35,
                "The ritual has been performed incorrectly."
            )

            if self.active:

                await self.send(
                    "T H E   C I R C L E   B R E A K S",
                    (
                        "The candle flickers violently.\n\n"
                        "A fourth chair appears beside you.\n\n"
                        "Someone sits down.\n\n"
                        "You cannot see their face.\n\n"
                        "The ritual must begin again."
                    )
                )

            return

        self.ritual_step += 1

        if self.ritual_step == 1:

            await self.send(
                "T H E   N A M E   R E T U R N S",
                (
                    f"You speak the name {self.real_name}.\n\n"
                    "A child begins crying behind the mirror.\n\n"
                    "*That's me.*"
                )
            )

        elif self.ritual_step == 2:

            await self.send(
                "T H E   H O U S E   I S   S I L E N C E D",
                (
                    "You place the iron seal "
                    "inside the circle.\n\n"
                    "Every voice stops at once."
                )
            )

        elif self.ritual_step == 3:

            self.door_unsealed = True

            await self.panel(
                "T H E   S E A L   I S   B R O K E N",
                (
                    "A lock clicks somewhere downstairs.\n\n"
                    "The front door is finally open.\n\n"
                    "A child's voice whispers:\n\n"
                    "*Go. Before it remembers how to speak.*"
                ),
                [
                    ("Leave House", self.leave_house)
                ]
            )

            return

        await self.ritual()

    async def leave_house(self):

        if self.door_unsealed:

            await self.finish(True)

    # ======================================
    # INTERRUPTION ENGINE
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

                    elapsed = (
                        time.monotonic() - self.started_at
                    )

                    for event_time, event_name in (
                        self.event_schedule
                    ):

                        if (
                            elapsed >= event_time
                            and event_name not in self.events_seen
                        ):

                            self.events_seen.add(event_name)

                            try:

                                await self.trigger_event(
                                    event_name
                                )

                            except discord.NotFound:
                                return

                            except Exception:

                                logging.exception(
                                    f"Horror event failed: "
                                    f"{event_name}"
                                )

                await asyncio.sleep(1)

        except asyncio.CancelledError:
            return

    # ======================================
    # INTERRUPTION CHOICES
    # ======================================

    def choice(
        self,
        label,
        response="",
        cost=0,
        memory=None,
        reason="The house steals your time."
    ):

        async def action():

            if cost:

                await self.lose_time(
                    cost,
                    reason
                )

            if not self.active:
                return

            if response:

                await self.send(
                    "C O N S E Q U E N C E",
                    response
                )

            if memory:

                await self.remember(
                    memory[0],
                    memory[1]
                )

        return label, action

    async def interruption(
        self,
        event_name,
        title,
        description,
        choices,
        duration=20
    ):

        generation = self.generation

        resolved = False

        expires = time.monotonic() + duration

        view = ActionView(timeout=duration)

        self.pending_events.add(event_name)

        async def resolve(interaction, action):

            nonlocal resolved

            if not await self.validate(
                interaction,
                generation
            ):
                return

            if (
                resolved
                or time.monotonic() >= expires
            ):

                await private_reply(
                    interaction,
                    "The opportunity has passed."
                )

                return

            resolved = True

            await interaction.response.defer()

            view.stop()

            async with self.action_lock:

                if not await self.validate(
                    interaction,
                    generation
                ):
                    return

                self.pending_events.discard(event_name)

                await remove_view(interaction.message)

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
                    or self.remaining() <= 0
                ):
                    return

                self.pending_events.discard(event_name)

                await remove_view(message)

                await self.send(
                    "T H E   M O M E N T   P A S S E S",
                    (
                        "Whatever was there "
                        "has disappeared."
                    )
                )

        asyncio.create_task(expire())

    # ======================================
    # HORROR INTERRUPTIONS
    # ======================================

    async def trigger_event(self, event_name):

        events = {

            # EVENT 01

            "knocking": (
                "T H R E E   K N O C K S",
                (
                    "Three slow knocks come "
                    "from inside the front door.\n\n"
                    "A woman begins shouting.\n\n"
                    "*Please let me in. "
                    "My daughter is still inside.*\n\n"
                    "The handle begins turning."
                ),
                [
                    self.choice(
                        "Open Door",
                        (
                            "The door opens an inch.\n\n"
                            "Something pushes against it "
                            "with unnatural strength.\n\n"
                            "You barely manage to close it."
                        ),
                        cost=60,
                        reason="You allowed the house to approach."
                    ),
                    self.choice(
                        "Ask Her Name",
                        (
                            "The woman stops speaking.\n\n"
                            "After several seconds, "
                            "she repeats your question "
                            "in your own voice."
                        ),
                        memory=(
                            "The Visitor's Voice",
                            (
                                "The imitation can repeat "
                                "what you say but struggles "
                                "to provide genuine memories."
                            )
                        )
                    ),
                    self.choice(
                        "Remain Silent",
                        (
                            "The knocking becomes frantic.\n\n"
                            "Then it stops."
                        )
                    )
                ]
            ),

            # EVENT 02

            "false_toru": (
                "A   M E S S A G E   F R O M   T O R U ?",
                (
                    "A voice speaks from the staircase.\n\n"
                    "*Hello. It's Toru.*\n\n"
                    "*There has been an error "
                    "with your escape room.*\n\n"
                    "*Follow me and I'll let you out.*\n\n"
                    "You cannot see who is speaking."
                ),
                [
                    self.choice(
                        "Follow Voice",
                        (
                            "You follow the voice upstairs.\n\n"
                            "The staircase stretches endlessly.\n\n"
                            "When you turn around, "
                            "you are back where you started."
                        ),
                        cost=75,
                        reason="You followed the imitation."
                    ),
                    self.choice(
                        "Question Voice",
                        (
                            "You ask the voice "
                            "how much time remains.\n\n"
                            "It answers:\n\n"
                            "*You have always been here.*"
                        ),
                        memory=(
                            "The False Guide",
                            "The house is imitating Toru."
                        )
                    ),
                    self.choice(
                        "Ignore Voice",
                        (
                            "The voice repeats your name.\n\n"
                            "You refuse to respond."
                        )
                    )
                ]
            ),

            # EVENT 03

            "child": (
                "A   C H I L D   I S   C R Y I N G",
                (
                    "A child begins crying behind the wall.\n\n"
                    "*Please. I forgot my name.*\n\n"
                    "*Can you remember it for me?*"
                ),
                [
                    self.choice(
                        "Comfort Child",
                        (
                            "The crying grows quieter.\n\n"
                            "A small voice whispers:\n\n"
                            "*Mother sewed something "
                            "into my blanket.*"
                        ),
                        memory=(
                            "The Forgotten Child",
                            (
                                "The emblem on the blanket "
                                "corresponds to a name "
                                "in the household register."
                            )
                        )
                    ),
                    self.choice(
                        "Reach Into Wall",
                        (
                            "Something grasps your wrist.\n\n"
                            "Its fingers are impossibly cold."
                        ),
                        cost=45,
                        reason="You touched something unseen."
                    ),
                    self.choice(
                        "Walk Away",
                        "The crying continues behind you."
                    )
                ]
            ),

            # EVENT 04

            "blackout": (
                "T H E   L I G H T S   G O   O U T",
                (
                    "Every light extinguishes simultaneously.\n\n"
                    "You hear furniture moving.\n\n"
                    "Something crawls across the ceiling.\n\n"
                    "You feel a breath against your neck."
                ),
                [
                    self.choice(
                        "Run",
                        (
                            "You run through the darkness.\n\n"
                            "Every hallway leads back "
                            "to the same room."
                        ),
                        cost=40,
                        reason="The darkness disorients you."
                    ),
                    self.choice(
                        "Listen Carefully",
                        (
                            "A bell rings.\n\n"
                            "Someone whispers:\n\n"
                            "*The last must become the first.*"
                        ),
                        memory=(
                            "The Reversal",
                            (
                                "The cellar mechanism "
                                "reverses the incident sequence."
                            )
                        )
                    ),
                    self.choice(
                        "Stay Still",
                        (
                            "The lights return.\n\n"
                            "There is something written "
                            "on the ceiling."
                        )
                    )
                ]
            ),

            # EVENT 05

            "mirror": (
                "Y O U R   R E F L E C T I O N",
                (
                    "Your reflection remains still "
                    "after you move away.\n\n"
                    "Slowly, it smiles.\n\n"
                    "*You're taking too long.*"
                ),
                [
                    self.choice(
                        "Ask What It Wants",
                        (
                            "*Your voice.*\n\n"
                            "The reflection's smile widens."
                        ),
                        cost=30,
                        memory=(
                            "The Reflection",
                            (
                                "The entity wants a voice "
                                "and identity of its own."
                            )
                        )
                    ),
                    self.choice(
                        "Break Mirror",
                        (
                            "The glass cracks.\n\n"
                            "Behind it, another mirror appears.\n\n"
                            "Your reflection is still smiling."
                        ),
                        cost=45,
                        reason="The house resists your escape."
                    ),
                    self.choice(
                        "Look Away",
                        (
                            "You turn away.\n\n"
                            "Your reflection doesn't."
                        )
                    )
                ]
            ),

            # EVENT 06

            "bargain": (
                "A   F I G U R E   I N   T H E   D A R K",
                (
                    "A tall figure stands beside the staircase.\n\n"
                    "Its face is hidden beneath a veil.\n\n"
                    "*Would you trade a piece of your life "
                    "for the truth?*"
                ),
                [
                    self.choice(
                        "Accept Bargain",
                        (
                            "The figure whispers a number "
                            "into your ear."
                        ),
                        cost=90,
                        reason="The figure claims its payment.",
                        memory=(
                            "The Figure's Bargain",
                            (
                                "The archive safe combination is "
                                f"**{self.safe_code}**."
                            )
                        )
                    ),
                    self.choice(
                        "Ask About Child",
                        (
                            "*A name and a remembered sentence.*\n\n"
                            "*Neither is enough without the other.*"
                        ),
                        cost=25,
                        memory=(
                            "The Two Proofs",
                            (
                                "The real recording must contain "
                                "both the child's correct name "
                                "and her mother's remembered phrase."
                            )
                        )
                    ),
                    self.choice(
                        "Refuse",
                        (
                            "The figure bows.\n\n"
                            "*Then I shall wait.*"
                        )
                    )
                ]
            ),

            # EVENT 07

            "footsteps": (
                "D O N ' T   T U R N   A R O U N D",
                (
                    "You hear footsteps behind you.\n\n"
                    "When you stop, they stop.\n\n"
                    "When you move, they move.\n\n"
                    "They are getting closer."
                ),
                [
                    self.choice(
                        "Turn Around",
                        (
                            "You turn abruptly.\n\n"
                            "For a moment, you see yourself "
                            "standing at the end of the hallway."
                        ),
                        cost=35
                    ),
                    self.choice(
                        "Keep Moving",
                        (
                            "The footsteps gradually "
                            "fall behind you."
                        )
                    ),
                    self.choice(
                        "Speak to It",
                        (
                            "It repeats every word you say.\n\n"
                            "Even after you stop speaking."
                        ),
                        cost=20
                    )
                ]
            ),

            # EVENT 08

            "whispers": (
                "T H E   H O U S E   I S   L E A R N I N G",
                (
                    "Every wall begins whispering.\n\n"
                    "The voices are no longer "
                    "those of strangers.\n\n"
                    "They sound like you.\n\n"
                    "*Stay with us. You belong here.*"
                ),
                [
                    self.choice(
                        "Answer",
                        (
                            "The voices begin laughing.\n\n"
                            "You immediately regret speaking."
                        ),
                        cost=60
                    ),
                    self.choice(
                        "Listen",
                        (
                            "Beneath the whispers, "
                            "you hear the child calling."
                        ),
                        cost=30,
                        memory=(
                            "The Final Instructions",
                            (
                                "Speak the child's name, "
                                "place the iron seal, "
                                "and lift the latch."
                            )
                        )
                    ),
                    self.choice(
                        "Remain Silent",
                        (
                            "The whispers grow frustrated.\n\n"
                            "Eventually, they fade."
                        )
                    )
                ]
            )
        }

        title, description, choices = events[event_name]

        await self.interruption(
            event_name,
            title,
            description,
            choices
        )

    # ======================================
    # HINT SYSTEM
    # ======================================

    async def hint(self):

        if self.hints_used >= 3:

            await self.send(
                "N O   H I N T S   R E M A I N",
                "*The house is listening.*"
            )

            return

        if not self.safe_open:

            hint = (
                "The paintings establish an order. "
                "The illustrated dictionary "
                "establishes their numbers."
            )

        elif not self.breaker_solved:

            hint = (
                "Read the incident report chronologically. "
                "Then reverse that order "
                "when operating the switches."
            )

        elif not self.voice_verified:

            hint = (
                "Match the blanket's emblem "
                "to the household register. "
                "Then compare the child's diary "
                "with the three recordings."
            )

        else:

            hint = (
                "The ritual circle describes "
                "three actions in the required order."
            )

        self.hints_used += 1

        await self.lose_time(
            30,
            "Knowledge demands a sacrifice."
        )

        if self.active:

            await self.send(
                "A   W H I S P E R   O F   T R U T H",
                (
                    f"*{hint}*\n\n"
                    f"**Hints remaining:** "
                    f"{3 - self.hints_used}/3"
                )
            )

    # ======================================
    # VICTORY ENDING
    # ======================================

    async def victory(self):

        await self.send(
            "T H E   H O U S E   F A L L S   S I L E N T",
            (
                "You step outside.\n\n"
                "For the first time, "
                "the night feels completely still.\n\n"
                "Behind you, every window turns dark.\n\n"
                f"A little girl stands in the doorway.\n\n"
                f"{self.real_name} smiles faintly.\n\n"
                "*Thank you for remembering me.*\n\n"
                "She disappears into the morning fog.\n\n"
                "You begin walking away.\n\n"
                "Then, from inside the house, "
                "you hear a familiar voice.\n\n"
                "Your own.\n\n"
                "*Come back.*\n\n"
                "You do not turn around.\n\n"
                f"{divider()}\n\n"
                "**STATUS:** ESCAPED\n"
                "**Difficulty:** ★★★★☆\n"
                f"**Time remaining:** "
                f"`{format_time(self.remaining())}`\n"
                f"**Hints used:** {self.hints_used}/3\n\n"
                "This channel will close in 10 minutes."
            ),
            color=RED
        )

    # ======================================
    # FAILURE ENDING
    # ======================================

    async def failure(self):

        await self.send(
            "T H E   H O U S E   R E M E M B E R S   Y O U",
            (
                "The final second passes.\n\n"
                "The grandfather clock stops ticking.\n\n"
                "Every door locks simultaneously.\n\n"
                "You try to scream.\n\n"
                "No sound leaves your mouth.\n\n"
                "From upstairs, you hear someone "
                "speaking in your voice.\n\n"
                "*Hello? Is anyone there?*\n\n"
                "*Please help me. I'm trapped.*\n\n"
                "The house has learned your voice.\n\n"
                "And someday, someone will believe it.\n\n"
                f"{divider()}\n\n"
                "**STATUS:** FAILED\n"
                "**Difficulty:** ★★★★☆\n\n"
                "This channel will close in 10 minutes."
            )
        )

# ==========================================
# AUTOMATIC MAP REGISTRATION
# ==========================================

ROOM_CLASS = HollowHouse