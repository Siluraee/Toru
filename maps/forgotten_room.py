import random
import calendar

from main import EscapeRoom, player_mentions


# ==========================================
# MAP CONFIGURATION
# ==========================================

MAP = {
    "id": "forgotten",
    "number": "001",
    "name": "The Forgotten Room",
    "difficulty": "★★☆☆☆",
    "description": (
        "An abandoned room. A forgotten birthday. "
        "A family's buried secrets."
    ),
    "duration": 1800,
    "replay": False
}


# ==========================================
# THE FORGOTTEN ROOM
# ==========================================

class ForgottenRoom(EscapeRoom):

    async def setup(self):

        self.desk_code = "0815"
        self.safe_code = "492"

        self.month = random.randint(1, 12)
        self.day = random.randint(1, 28)

        self.final_code = (
            f"{self.month:02d}{self.day:02d}"
        )

        self.drawer_open = False
        self.clock_open = False
        self.safe_open = False
        self.portrait_removed = False
        self.handle_attached = False
        self.locket_open = False

    # ======================================
    # INTRODUCTION
    # ======================================

    async def introduction(self):

        if len(self.players) == 1:
            opening = (
                "You are trapped inside an "
                "unfamiliar room, alone."
            )
        else:
            opening = (
                "You are trapped inside an unfamiliar "
                f"room with {player_mentions(self.players)}."
            )

        await self.send(
            "001 — THE FORGOTTEN ROOM",
            (
                "★★☆☆☆\n\n"
                "*Some things are never forgotten.*\n\n"
                f"{opening}\n\n"
                "You have **30 minutes to escape** "
                "before the room is permanently sealed.\n\n"
                "You don't remember how you got here. "
                "Your head aches, and the air smells "
                "faintly of burnt wood.\n\n"
                "A wooden desk sits beneath a dusty "
                "window. An old grandfather clock stands "
                "against the wall, and a framed family "
                "portrait hangs slightly crooked above "
                "the fireplace.\n\n"
                "The clock has stopped at 8:15, "
                "although you can still hear something ticking.\n\n"
                "On the opposite side of the room is "
                "a heavy metal door with a four-digit keypad.\n\n"
                "Someone has scratched four words "
                "into its surface.\n\n"
                "*She never forgot.*\n\n"
                "Everything has been left exactly as it was.\n\n"
                "**Almost everything.**"
            )
        )

    # ======================================
    # MAIN NAVIGATION
    # ======================================

    async def main_menu(self):

        await self.send(
            "T H E   R O O M",
            (
                "The room remains silent, except for "
                "the faint ticking of the clock.\n\n"
                "What would you like to investigate?"
            ),
            self.button_view([
                ("Wooden Desk", self.desk),
                ("Window", self.window),
                ("Grandfather Clock", self.clock),
                ("Portrait", self.portrait),
                ("Fireplace", self.fireplace),
                ("Metal Door", self.door),
                ("Inventory", self.show_inventory),
                ("Request Hint", self.hint)
            ])
        )

    # ======================================
    # WOODEN DESK
    # ======================================

    async def desk(self):

        await self.send(
            "T H E   W O O D E N   D E S K",
            (
                "The desk is covered in scratches "
                "and old ink stains.\n\n"
                "An unfinished letter lies beside "
                "an empty picture frame.\n\n"
                "The bottom drawer has a small "
                "four-digit combination lock."
            ),
            self.button_view([
                ("Read Letter", self.read_letter),
                ("Open Drawer", self.drawer),
                ("Inspect Frame", self.inspect_frame),
                ("Return", self.main_menu)
            ])
        )

    async def read_letter(self):

        await self.send(
            "T H E   U N F I N I S H E D   L E T T E R",
            (
                "*My dearest Evelyn,*\n\n"
                "*I have kept the clock exactly "
                "as you left it. I cannot bear "
                "to move its hands.*\n\n"
                "*The drawer will remember "
                "what I cannot forget.*\n\n"
                "*Forgive me.*"
            ),
            self.button_view([
                ("Return", self.desk)
            ])
        )

    async def inspect_frame(self):

        await self.send(
            "T H E   E M P T Y   F R A M E",
            (
                "The photograph has been removed.\n\n"
                "A handwritten inscription remains "
                "on the back of the frame.\n\n"
                "*Evelyn — Always.*"
            ),
            self.button_view([
                ("Return", self.desk)
            ])
        )

    async def drawer(self):

        if self.drawer_open:

            await self.send(
                "T H E   D R A W E R",
                "You have already collected its contents.",
                self.button_view([
                    ("Return", self.desk)
                ])
            )

            return

        await self.code_button(
            "T H E   D R A W E R",
            "A four-digit combination lock.",
            "Drawer",
            4
        )

    # ======================================
    # WINDOW
    # ======================================

    async def window(self):

        await self.send(
            "T H E   W I N D O W",
            (
                "You wipe away a thick layer of dust.\n\n"
                "Behind the glass is nothing but "
                "a brick wall.\n\n"
                "Someone has deliberately sealed "
                "it from the outside.\n\n"
                "A wilted rose rests on the windowsill.\n\n"
                "Three Roman numerals have been "
                "carved into the wood.\n\n"
                "*IV — IX — II*"
            ),
            self.button_view([
                ("Retrieve Paper", self.retrieve_paper),
                ("Inspect Rose", self.inspect_rose),
                ("Examine Numerals", self.numerals),
                ("Return", self.main_menu)
            ])
        )

    async def retrieve_paper(self):

        if "Folded Note" in self.inventory:

            await self.send(
                "T H E   W I N D O W",
                "You have already retrieved the note."
            )
            return

        await self.add_item(
            "Folded Note",
            (
                "*October 12th, 1987.*\n\n"
                "*Father changed the locks again. "
                "He thinks I've forgotten her birthday, "
                "but I haven't.*\n\n"
                "*He took everything that belonged to her, "
                "except the things he couldn't bear "
                "to look at.*\n\n"
                "*I wish the clock would start moving again.*\n\n"
                "The remainder of the note "
                "has been torn off."
            )
        )

        await self.send(
            "T H E   W I N D O W",
            "The window frame is now empty.",
            self.button_view([
                ("Inspect Rose", self.inspect_rose),
                ("Examine Numerals", self.numerals),
                ("Return", self.main_menu)
            ])
        )

    async def inspect_rose(self):

        await self.send(
            "T H E   W I L T E D   R O S E",
            (
                "The petals crumble at your touch.\n\n"
                "A thin ribbon is tied around its stem.\n\n"
                "The letter **E** is embroidered into it."
            ),
            self.button_view([
                ("Return", self.window)
            ])
        )

    async def numerals(self):

        await self.send(
            "T H E   C A R V E D   N U M E R A L S",
            (
                "Three numerals have been scratched "
                "deeply into the wood.\n\n"
                "## IV — IX — II\n\n"
                "The scratches look newer than "
                "everything else in the room."
            ),
            self.button_view([
                ("Return", self.window)
            ])
        )

    # ======================================
    # GRANDFATHER CLOCK
    # ======================================

    async def clock(self):

        await self.send(
            "T H E   G R A N D F A T H E R   C L O C K",
            (
                "The clock's hands are frozen at **8:15**.\n\n"
                "Despite its motionless hands, "
                "you can hear a faint ticking.\n\n"
                "The lower compartment is secured "
                "with a small brass lock."
            ),
            self.button_view([
                ("Inspect Clock Face", self.clock_face),
                ("Open Compartment", self.clock_compartment),
                ("Return", self.main_menu)
            ])
        )

    async def clock_face(self):

        await self.send(
            "T H E   C L O C K   F A C E",
            (
                "The hour hand rests just past eight.\n\n"
                "The minute hand points toward three.\n\n"
                "Neither hand will move."
            ),
            self.button_view([
                ("Return", self.clock)
            ])
        )

    async def clock_compartment(self):

        if self.clock_open:

            await self.send(
                "T H E   C O M P A R T M E N T",
                "The compartment is already empty."
            )
            return

        if "Brass Key" not in self.inventory:

            await self.send(
                "L O C K E D",
                "A small brass key is required."
            )
            return

        self.clock_open = True

        await self.add_item(
            "Small Iron Handle",
            (
                "The brass key turns smoothly.\n\n"
                "Inside the compartment is a small "
                "iron handle with a square base, "
                "wrapped in a piece of cloth."
            )
        )

        await self.send(
            "T H E   C L O C K",
            (
                "The ticking continues, although "
                "there is no visible mechanism moving."
            ),
            self.button_view([
                ("Return", self.main_menu)
            ])
        )

    # ======================================
    # FAMILY PORTRAIT
    # ======================================

    async def portrait(self):

        await self.send(
            "T H E   F A M I L Y   P O R T R A I T",
            (
                "A man, a woman, and a young girl "
                "stand together beneath a flowering tree.\n\n"
                "The woman holds a red rose.\n\n"
                "The portrait hangs slightly crooked.\n\n"
                "There are scratches on the wall "
                "beneath its frame."
            ),
            self.button_view([
                ("Remove Portrait", self.remove_portrait),
                ("Return", self.main_menu)
            ])
        )

    async def remove_portrait(self):

        self.portrait_removed = True

        await self.send(
            "B E H I N D   T H E   P O R T R A I T",
            (
                "You carefully lift the portrait "
                "from the wall.\n\n"
                "Behind it is a small metal safe "
                "with a three-digit combination lock.\n\n"
                "Its handle has been removed, "
                "leaving a square opening."
            ),
            self.button_view([
                ("Attach Handle", self.attach_handle),
                ("Unlock Safe", self.safe),
                ("Return", self.main_menu)
            ])
        )

    async def attach_handle(self):

        if not self.portrait_removed:
            return

        if "Small Iron Handle" not in self.inventory:

            await self.send(
                "M I S S I N G   I T E M",
                "You haven't found the handle."
            )
            return

        self.handle_attached = True

        await self.send(
            "H A N D L E   A T T A C H E D",
            (
                "The iron handle fits perfectly "
                "into the square opening."
            ),
            self.button_view([
                ("Unlock Safe", self.safe),
                ("Return", self.main_menu)
            ])
        )

    async def safe(self):

        if self.safe_open:

            await self.send(
                "T H E   E M P T Y   S A F E",
                "You have already collected its contents."
            )
            return

        if not self.handle_attached:

            await self.send(
                "L O C K E D",
                "The safe is missing its handle."
            )
            return

        await self.code_button(
            "T H E   H I D D E N   S A F E",
            "A three-digit combination lock.",
            "Safe",
            3
        )

    # ======================================
    # FIREPLACE
    # ======================================

    async def fireplace(self):

        await self.send(
            "T H E   F I R E P L A C E",
            (
                "The fireplace is filled with cold ash.\n\n"
                "Someone has attempted to burn "
                "a collection of photographs and letters.\n\n"
                "Something metallic glimmers "
                "beneath the ashes."
            ),
            self.button_view([
                ("Search Ashes", self.ashes),
                ("Examine Burnt Letters", self.burnt_letters),
                ("Open Locket", self.open_locket),
                ("Return", self.main_menu)
            ])
        )

    async def ashes(self):

        if "Silver Locket" in self.inventory:

            await self.send(
                "T H E   A S H E S",
                "Nothing else remains beneath the ashes."
            )
            return

        await self.add_item(
            "Silver Locket",
            (
                "An old silver locket engraved "
                "with the letter E.\n\n"
                "Its clasp is broken, and you cannot "
                "open it with your fingers."
            )
        )

        await self.send(
            "T H E   F I R E P L A C E",
            "The remaining ashes are cold.",
            self.button_view([
                ("Open Locket", self.open_locket),
                ("Examine Burnt Letters", self.burnt_letters),
                ("Return", self.main_menu)
            ])
        )

    async def burnt_letters(self):

        await self.send(
            "T H E   B U R N T   L E T T E R S",
            (
                "Most of the writing has been "
                "destroyed by the fire.\n\n"
                "Only a single sentence remains.\n\n"
                "*He can burn the photographs, "
                "but he cannot change the day she was born.*"
            ),
            self.button_view([
                ("Return", self.fireplace)
            ])
        )

    async def open_locket(self):

        if "Silver Locket" not in self.inventory:

            await self.send(
                "M I S S I N G   I T E M",
                "You haven't found a locket."
            )
            return

        if "Letter Opener" not in self.inventory:

            await self.send(
                "S T U C K",
                (
                    "You need something thin enough "
                    "to lift the broken clasp."
                )
            )
            return

        if self.locket_open:

            await self.show_inventory()
            return

        self.locket_open = True

        await self.add_item(
            "Locket Photograph",
            (
                "You slide the letter opener beneath "
                "the broken clasp.\n\n"
                "The locket opens, revealing a tiny "
                "photograph of Evelyn holding her daughter.\n\n"
                "On the back is an inscription.\n\n"
                "*Her birthday — month first, then day.*"
            )
        )

        await self.send(
            "T H E   L O C K E T",
            "Something about the photograph feels familiar.",
            self.button_view([
                ("Return", self.main_menu)
            ])
        )

    # ======================================
    # METAL DOOR
    # ======================================

    async def door(self):

        await self.send(
            "T H E   M E T A L   D O O R",
            (
                "The door has no handle on this side.\n\n"
                "A four-digit keypad glows faintly "
                "beside the words scratched into the metal.\n\n"
                "*She never forgot.*"
            ),
            self.button_view([
                ("Enter Code", self.door_keypad),
                ("Inspect Door", self.inspect_door),
                ("Return", self.main_menu)
            ])
        )

    async def inspect_door(self):

        await self.send(
            "T H E   I N S C R I P T I O N",
            (
                "You run your fingers over "
                "the words carved into the metal.\n\n"
                "*She never forgot.*\n\n"
                "The keypad requires exactly four digits."
            ),
            self.button_view([
                ("Enter Code", self.door_keypad),
                ("Return", self.main_menu)
            ])
        )

    async def door_keypad(self):

        await self.code_button(
            "T H E   D O O R   K E Y P A D",
            "*She never forgot.*",
            "Metal Door",
            4
        )

    # ======================================
    # PUZZLE VALIDATION
    # ======================================

    async def check_code(self, target, code):

        if not code.isascii() or not code.isdigit():

            await self.send(
                "I N V A L I D   C O D E",
                "The combination must contain only digits."
            )
            return

        # DRAWER COMBINATION

        if target == "Drawer":

            if self.drawer_open:
                return

            if code != self.desk_code:

                await self.send(
                    "I N C O R R E C T",
                    "The drawer remains locked."
                )
                return

            self.drawer_open = True

            await self.send(
                "T H E   D R A W E R   O P E N S",
                (
                    "You hear a faint click.\n\n"
                    "Inside the drawer are two objects."
                )
            )

            await self.add_item(
                "Brass Key",
                "A small brass key with an ornate head."
            )

            await self.add_item(
                "Letter Opener",
                "A thin silver letter opener."
            )

            await self.send(
                "T H E   D R A W E R",
                "The drawer is now empty.",
                self.button_view([
                    ("Return", self.main_menu)
                ])
            )

        # SAFE COMBINATION

        elif target == "Safe":

            if not self.handle_attached:
                return

            if self.safe_open:
                return

            if code != self.safe_code:

                await self.send(
                    "I N C O R R E C T",
                    "The safe remains locked."
                )
                return

            self.safe_open = True

            birthday = (
                f"{calendar.month_name[self.month]} "
                f"{self.day}, 1972"
            )

            await self.send(
                "T H E   S A F E   O P E N S",
                (
                    "The mechanism clicks into place.\n\n"
                    "Inside is a single document, "
                    "preserved in a sealed envelope."
                )
            )

            await self.add_item(
                "Birth Certificate",
                (
                    "**Name:** Evelyn\n"
                    f"**Date of birth:** {birthday}"
                )
            )

            await self.send(
                "T H E   H I D D E N   S A F E",
                "Nothing else remains inside.",
                self.button_view([
                    ("Return", self.main_menu)
                ])
            )

        # FINAL ESCAPE CODE

        elif target == "Metal Door":

            if code != self.final_code:

                await self.send(
                    "I N C O R R E C T",
                    "The metal door refuses to open."
                )
                return

            await self.finish(True)

    # ======================================
    # HINT SYSTEM
    # ======================================

    async def hint(self):

        if self.hints_used >= 3:

            await self.send(
                "N O   H I N T S   R E M A I N",
                "*You must continue on your own.*"
            )
            return

        if not self.drawer_open:

            hint = (
                "The unfinished letter mentions "
                "something that has remained unchanged. "
                "Look at the clock."
            )

        elif not self.clock_open:

            hint = (
                "The brass key belongs to something "
                "smaller than the metal door."
            )

        elif not self.portrait_removed:

            hint = (
                "The family portrait is not hanging straight."
            )

        elif not self.handle_attached:

            hint = (
                "The iron handle might fit "
                "something behind the portrait."
            )

        elif not self.safe_open:

            hint = (
                "The numerals carved into the windowsill "
                "correspond to three digits."
            )

        elif not self.locket_open:

            hint = (
                "Something survived the fire. "
                "The letter opener may help you examine it."
            )

        else:

            hint = (
                "The birth certificate contains a date. "
                "The locket tells you the order."
            )

        self.hints_used += 1

        await self.send(
            "A   F R A G M E N T   O F   T R U T H",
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

        from main import format_time, divider, RED

        await self.send(
            "Y O U   E S C A P E D",
            (
                "The keypad flashes green.\n\n"
                "For the first time in years, "
                "the metal door opens.\n\n"
                "Behind you, the grandfather clock "
                "begins to move again.\n\n"
                "*She never forgot.*\n\n"
                f"{divider()}\n\n"
                "**Room:** The Forgotten Room\n"
                "**Difficulty:** ★★☆☆☆\n"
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
            "Y O U   F A I L E D   T O   E S C A P E",
            (
                "The ticking suddenly stops.\n\n"
                "You hear something moving behind "
                "the metal door.\n\n"
                "A heavy mechanism slides into place.\n\n"
                "The room falls silent.\n\n"
                "*Everything has been left exactly as it was.*\n\n"
                "This channel will close in 10 minutes."
            )
        )


# ==========================================
# AUTOMATIC MAP REGISTRATION
# ==========================================

ROOM_CLASS = ForgottenRoom