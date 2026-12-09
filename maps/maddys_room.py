import asyncio
import random
import time
import calendar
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
    "id": "maddys_room",
    "number": "003",
    "name": "Maddy's Room",
    "difficulty": "★★★☆☆",
    "description": (
        "Everyone remembers Maddy. "
        "Except Maddy herself."
    ),
    "duration": 1800,
    "replay": False
}


# ==========================================
# MADDY'S ROOM
# ==========================================

class MaddysRoom(EscapeRoom):

    async def setup(self):

        self.month = random.randint(1, 12)
        self.day = random.randint(1, 28)

        self.desk_code = (
            f"{self.month:02d}{self.day:02d}"
        )

        self.symbols = random.sample(
            ["Rose", "Moon", "Star", "Eye"],
            3
        )

        self.correct_frame = random.choice([
            "Gold", "Silver", "Black"
        ])

        self.ribbon_number = str(
            random.randint(1, 9)
        )

        self.photo_number = str(
            random.randint(1, 9)
        )

        self.charm_number = str(
            random.randint(10, 99)
        )

        self.final_code = (
            self.ribbon_number
            + self.photo_number
            + self.charm_number
        )

        self.desk_open = False
        self.music_open = False
        self.photo_restored = False

        self.event_history = set()

        characters = [
            "sqooq",
            "lu",
            "maddy",
            "toru",
            "haven",
            "caitlyn"
        ]

        random.shuffle(characters)

        self.event_schedule = [
            (random.randint(15, 25), "chub")
        ]

        for index, character in enumerate(characters):

            event_time = (
                75
                + index * 55
                + random.randint(-10, 10)
            )

            self.event_schedule.append(
                (event_time, character)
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
                "You are trapped inside Maddy's room, alone."
            )

        else:

            opening = (
                "You are trapped inside Maddy's room "
                f"with {player_mentions(self.players)}."
            )

        await self.send(
            "003 — M A D D Y ' S   R O O M",
            (
                "★★★☆☆\n\n"
                "*Everyone remembers Maddy. "
                "Except Maddy herself.*\n\n"
                f"{divider()}\n\n"
                f"{opening}\n\n"
                "You have **30 minutes to escape** "
                "before the room erases every memory "
                "of the girl who once lived here.\n\n"
                "The room smells of roses and vanilla. "
                "Burgundy curtains conceal the windows, "
                "and several candles burn beside an antique vanity.\n\n"
                "A birthday cake sits untouched on a small table.\n\n"
                "No one has blown out the candles.\n\n"
                "Seven names are written inside a guestbook:\n\n"
                "*chub, sqooq, lu, maddy, toru, haven, caitlyn.*\n\n"
                "Someone has crossed out Maddy's name.\n\n"
                "A handwritten note lies beneath the door.\n\n"
                "*Find what she wore.*\n"
                "*Find what she kept.*\n"
                "*Find what she listened to.*\n\n"
                "*Only then will she remember.*\n\n"
                "You hear footsteps approaching."
            )
        )

    # ======================================
    # MAIN NAVIGATION
    # ======================================

    async def main_menu(self):

        await self.panel(
            "M A D D Y ' S   R O O M",
            (
                "The candles flicker gently.\n\n"
                "The bedroom is unusually beautiful, "
                "yet nothing about it feels comforting.\n\n"
                "Where would you like to investigate?"
            ),
            [
                ("Vanity", self.vanity),
                ("Writing Desk", self.desk),
                ("Bookshelf", self.bookshelf),
                ("Music Box", self.music_box),
                ("Picture Wall", self.picture_wall),
                ("Photo Album", self.album),
                ("Bedroom Door", self.door),
                ("Inventory", self.show_inventory),
                ("Journal", self.show_journal),
                ("Request Hint", self.hint)
            ]
        )

    # ======================================
    # VANITY
    # ======================================

    async def vanity(self):

        await self.panel(
            "T H E   V A N I T Y",
            (
                "A silver hairbrush rests beside "
                "a collection of perfume bottles.\n\n"
                "A birthday invitation is tucked "
                "between the mirror and its frame.\n\n"
                "Someone has written a sentence "
                "across the glass in lipstick."
            ),
            [
                ("Read Invitation", self.invitation),
                ("Inspect Mirror", self.mirror),
                ("Inspect Perfume", self.perfume),
                ("Return", self.main_menu)
            ]
        )

    async def invitation(self):

        date = (
            f"{self.day} "
            f"{calendar.month_name[self.month]}"
        )

        await self.remember(
            "Birthday Invitation",
            (
                "*You're invited to Maddy's birthday.*\n\n"
                f"**Date:** {date}\n\n"
                "*Don't forget. She hates being forgotten.*"
            )
        )

    async def mirror(self):

        await self.remember(
            "Lipstick Inscription",
            (
                "*Not every picture remembers the light.*\n\n"
                "*Look behind the one that casts no shadow.*"
            )
        )

    async def perfume(self):

        await self.send(
            "T H E   P E R F U M E",
            (
                "The bottle is nearly empty.\n\n"
                "Its label reads:\n\n"
                "*For Maddy, with love.*\n\n"
                "The scent reminds you of someone "
                "you cannot quite remember."
            )
        )

    # ======================================
    # WRITING DESK
    # ======================================

    async def desk(self):

        await self.panel(
            "T H E   W R I T I N G   D E S K",
            (
                "Several unfinished letters are "
                "scattered across the desk.\n\n"
                "The bottom drawer is secured "
                "with a four-digit combination lock.\n\n"
                "An inscription above the lock reads:\n\n"
                "*The day everyone remembered me.*"
            ),
            [
                ("Read Letters", self.desk_letters),
                ("Unlock Drawer", self.drawer),
                ("Return", self.main_menu)
            ]
        )

    async def desk_letters(self):

        await self.remember(
            "Maddy's Letters",
            (
                "*I kept every ribbon, every photograph, "
                "every little melody.*\n\n"
                "*If I ever forget who I am, "
                "please bring them back to me.*\n\n"
                "A note beneath the handwriting reads:\n\n"
                "*Month before day.*"
            )
        )

    async def drawer(self):

        if self.desk_open:

            await self.send(
                "T H E   D R A W E R",
                "The drawer is already empty."
            )

            return

        await self.code_button(
            "T H E   L O C K E D   D R A W E R",
            (
                "The combination requires four digits.\n\n"
                "*The day everyone remembered me.*"
            ),
            "Drawer",
            4
        )

    # ======================================
    # BOOKSHELF
    # ======================================

    async def bookshelf(self):

        await self.panel(
            "T H E   B O O K S H E L F",
            (
                "The bookshelf contains old novels, "
                "pressed flowers and handwritten poetry.\n\n"
                "One small book has been placed "
                "upside down between the others."
            ),
            [
                ("Open Poetry Book", self.poetry),
                ("Read Guestbook", self.guestbook),
                ("Inspect Novels", self.novels),
                ("Return", self.main_menu)
            ]
        )

    async def poetry(self):

        lines = {
            "Rose": "Roses remember what the heart forgets.",
            "Moon": "Moonlight lingers where you once stood.",
            "Star": "Stars disappear beneath the morning sky.",
            "Eye": "Even closed eyes remember familiar faces."
        }

        poem = "\n\n".join(
            f"*{lines[symbol]}*"
            for symbol in self.symbols
        )

        await self.remember(
            "The Three-Line Poem",
            (
                f"{poem}\n\n"
                "Beneath the poem, someone has written:\n\n"
                "*Every beginning has a meaning.*"
            )
        )

    async def guestbook(self):

        await self.remember(
            "The Guestbook",
            (
                "**chub** — I hope you liked the cake.\n\n"
                "**sqooq** — Check behind the pictures.\n\n"
                "**lu** — Some memories belong to you alone.\n\n"
                "**maddy** — [Entry crossed out.]\n\n"
                "**toru** — Remember to watch the time.\n\n"
                "**haven** — Our song is still playing.\n\n"
                "**caitlyn** — Please don't forget us."
            )
        )

    async def novels(self):

        await self.send(
            "T H E   N O V E L S",
            (
                "One novel has a pressed rose "
                "between its final pages.\n\n"
                "The last sentence has been underlined:\n\n"
                "*To be remembered is to remain alive.*"
            )
        )

    # ======================================
    # MUSIC BOX
    # ======================================

    async def music_box(self):

        await self.panel(
            "T H E   M U S I C   B O X",
            (
                "A small wooden music box rests beside the bed.\n\n"
                "A silver ballerina stands motionless "
                "beneath its glass lid.\n\n"
                "The box has a winding mechanism "
                "and three rotating symbols.\n\n"
                "*Rose. Moon. Star. Eye.*"
            ),
            [
                ("Wind Music Box", self.wind_music),
                ("Inspect Symbols", self.inspect_symbols),
                ("Return", self.main_menu)
            ]
        )

    async def inspect_symbols(self):

        await self.send(
            "T H E   S Y M B O L S",
            (
                "The symbols form a sequence of three.\n\n"
                "An inscription is engraved beneath them:\n\n"
                "*A melody begins where the poem begins.*"
            )
        )

    async def wind_music(self):

        if self.music_open:

            await self.send(
                "T H E   M E L O D Y",
                "The music box is already open."
            )

            return

        if "Winding Key" not in self.inventory:

            await self.send(
                "M I S S I N G   K E Y",
                "The music box cannot be wound without its key."
            )

            return

        await self.choose_symbol(())

    async def choose_symbol(self, selected):

        if self.music_open:
            return

        if len(selected) == 3:

            if list(selected) != self.symbols:

                await self.lose_time(
                    20,
                    "The music box rejects the melody."
                )

                if self.active:

                    await self.panel(
                        "T H E   W R O N G   M E L O D Y",
                        (
                            "The ballerina turns backward.\n\n"
                            "The symbols return to their "
                            "original positions."
                        ),
                        [
                            ("Try Again", self.wind_music),
                            ("Return", self.main_menu)
                        ]
                    )

                return

            self.music_open = True

            await self.send(
                "T H E   M E L O D Y   R E T U R N S",
                (
                    "The ballerina begins to dance.\n\n"
                    "A familiar melody fills the bedroom.\n\n"
                    "A hidden compartment opens beneath her."
                )
            )

            await self.add_item(
                "Silver Charm",
                (
                    "A small charm from Maddy's favorite music box.\n\n"
                    f"Engraved number: **{self.charm_number}**"
                )
            )

            return

        options = []

        for symbol in [
            "Rose", "Moon", "Star", "Eye"
        ]:

            if symbol in selected:
                continue

            async def choose(value=symbol):

                await self.choose_symbol(
                    selected + (value,)
                )

            options.append((symbol, choose))

        options.append(
            ("Return", self.music_box)
        )

        await self.panel(
            "T H E   M E L O D Y",
            (
                f"**Position:** {len(selected) + 1}/3\n\n"
                f"**Selected:** "
                f"{' · '.join(selected) or 'None'}\n\n"
                "Choose the next symbol."
            ),
            options
        )

    # ======================================
    # PICTURE WALL
    # ======================================

    async def picture_wall(self):

        descriptions = []

        for frame in ["Gold", "Silver", "Black"]:

            if frame == self.correct_frame:

                detail = (
                    "The candlelight reaches it, "
                    "but it casts no shadow."
                )

            else:

                detail = (
                    "A faint shadow falls behind its frame."
                )

            descriptions.append(
                f"**{frame} Frame**\n{detail}"
            )

        await self.panel(
            "T H E   P I C T U R E   W A L L",
            (
                "Three photographs hang above the bed.\n\n"
                + "\n\n".join(descriptions)
            ),
            [
                ("Gold Frame", self.gold_frame),
                ("Silver Frame", self.silver_frame),
                ("Black Frame", self.black_frame),
                ("Return", self.main_menu)
            ]
        )

    async def gold_frame(self):
        await self.inspect_frame("Gold")

    async def silver_frame(self):
        await self.inspect_frame("Silver")

    async def black_frame(self):
        await self.inspect_frame("Black")

    async def inspect_frame(self, frame):

        if frame != self.correct_frame:

            await self.send(
                "T H E   P H O T O G R A P H",
                (
                    "You carefully lift the picture.\n\n"
                    "There is nothing behind it."
                )
            )

            return

        if (
            "Torn Photograph" in self.inventory
            or self.photo_restored
        ):

            await self.send(
                "T H E   E M P T Y   F R A M E",
                "You have already retrieved its contents."
            )

            return

        await self.add_item(
            "Torn Photograph",
            (
                "A torn fragment of a birthday photograph.\n\n"
                "Seven people appear to be standing together.\n\n"
                "One half of the photograph is missing."
            )
        )

    # ======================================
    # PHOTO ALBUM
    # ======================================

    async def album(self):

        await self.panel(
            "T H E   P H O T O   A L B U M",
            (
                "A faded velvet album rests beneath the bed.\n\n"
                "Every photograph has been removed "
                "except one.\n\n"
                "Half of Maddy's face is missing."
            ),
            [
                ("Restore Photograph", self.restore_photo),
                ("Read Inscription", self.album_inscription),
                ("Return", self.main_menu)
            ]
        )

    async def album_inscription(self):

        await self.remember(
            "Photo Album Inscription",
            (
                "*Seven people. One birthday.*\n\n"
                "*She never looked happier.*\n\n"
                "The missing piece belongs "
                "somewhere inside the room."
            )
        )

    async def restore_photo(self):

        if self.photo_restored:

            await self.show_inventory()
            return

        if "Torn Photograph" not in self.inventory:

            await self.send(
                "M I S S I N G   P I E C E",
                (
                    "The other half of the photograph "
                    "must be somewhere in the bedroom."
                )
            )

            return

        self.inventory.pop(
            "Torn Photograph", None
        )

        self.photo_restored = True

        await self.add_item(
            "Restored Photograph",
            (
                "The two pieces fit perfectly.\n\n"
                "Maddy stands in the center, "
                "surrounded by her six friends.\n\n"
                "On the back is a handwritten number.\n\n"
                f"**{self.photo_number}**"
            )
        )

    # ======================================
    # BEDROOM DOOR
    # ======================================

    def memories_restored(self):

        return all(
            item in self.inventory
            for item in [
                "Silk Ribbon",
                "Restored Photograph",
                "Silver Charm"
            ]
        )

    async def door(self):

        await self.panel(
            "T H E   B E D R O O M   D O O R",
            (
                "The door is locked from the inside.\n\n"
                "A four-digit keypad glows beside the handle.\n\n"
                "Three empty spaces have been carved "
                "into the wooden surface.\n\n"
                "*The promise she wore.*\n"
                "*The face she kept.*\n"
                "*The song she heard.*"
            ),
            [
                ("Restore Memories", self.restore_memories),
                ("Inspect Keypad", self.door_keypad),
                ("Return", self.main_menu)
            ]
        )

    async def restore_memories(self):

        description = "\n".join([
            (
                "● Silk Ribbon"
                if "Silk Ribbon" in self.inventory
                else "○ Missing Promise"
            ),
            (
                "● Restored Photograph"
                if self.photo_restored
                else "○ Missing Face"
            ),
            (
                "● Silver Charm"
                if self.music_open
                else "○ Missing Song"
            )
        ])

        await self.panel(
            "T H E   T H R E E   M E M O R I E S",
            (
                f"{description}\n\n"
                "*Every memory carries a number.*"
            ),
            [
                ("Enter Code", self.door_keypad),
                ("Return", self.main_menu)
            ]
        )

    async def door_keypad(self):

        if not self.memories_restored():

            await self.send(
                "M E M O R I E S   M I S S I N G",
                (
                    "The keypad remains unresponsive.\n\n"
                    "*She doesn't remember enough yet.*"
                )
            )

            return

        await self.code_button(
            "T H E   F I N A L   M E M O R Y",
            (
                "All three memories have been recovered.\n\n"
                "*The promise. The face. The song.*\n\n"
                "Enter the four-digit combination."
            ),
            "Bedroom Door",
            4
        )

    # ======================================
    # COMBINATION VALIDATION
    # ======================================

    async def check_code(self, target, code):

        if not code.isascii() or not code.isdigit():

            await self.send(
                "I N V A L I D   C O D E",
                "Only numerical combinations are accepted."
            )

            return

        if target == "Drawer":

            if self.desk_open:
                return

            if code != self.desk_code:

                await self.send(
                    "I N C O R R E C T",
                    "The drawer remains locked."
                )

                return

            self.desk_open = True

            await self.send(
                "T H E   D R A W E R   O P E N S",
                (
                    "You hear a quiet click.\n\n"
                    "Two objects lie inside."
                )
            )

            await self.add_item(
                "Winding Key",
                "A small silver key for a music box."
            )

            await self.add_item(
                "Silk Ribbon",
                (
                    "A burgundy ribbon Maddy once wore "
                    "as a promise never to forget her friends.\n\n"
                    f"Stitched number: **{self.ribbon_number}**"
                )
            )

        elif target == "Bedroom Door":

            if not self.memories_restored():
                return

            if code != self.final_code:

                await self.lose_time(
                    15,
                    "The room rejects your memories."
                )

                return

            await self.finish(True)

    # ======================================
    # CHARACTER INTERRUPTION ENGINE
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

                    for event_time, character in self.event_schedule:

                        if (
                            elapsed >= event_time
                            and character not in self.event_history
                        ):

                            self.event_history.add(character)

                            await self.character_event(
                                character
                            )

                await asyncio.sleep(1)

        except asyncio.CancelledError:
            return

        except discord.NotFound:
            return

    # ======================================
    # CHOICE SYSTEM
    # ======================================

    def choice(
        self,
        label,
        response="",
        cost=0,
        memory=None,
        reason="A moment slips away."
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
        character,
        title,
        description,
        choices,
        duration=25
    ):

        generation = self.generation
        resolved = False
        expires = time.monotonic() + duration

        view = ActionView(timeout=duration)

        self.pending_events.add(character)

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
                    "This opportunity has passed."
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

                self.pending_events.discard(character)

                await remove_view(
                    interaction.message
                )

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

            view.add_action(
                label,
                callback
            )

        message = await self.send(
            title,
            (
                f"*An unexpected visitor — {character}.*\n\n"
                f"{description}\n\n"
                f"{divider()}\n\n"
                f"**Time to respond:** {duration} seconds."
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
                    or generation != self.generation
                    or self.remaining() <= 0
                ):
                    return

                self.pending_events.discard(character)

                await remove_view(message)

                await self.send(
                    "A   M I S S E D   O P P O R T U N I T Y",
                    (
                        f"{character} disappears "
                        "before you can respond."
                    )
                )

        asyncio.create_task(expire())

    # ======================================
    # CHARACTER SELECTION
    # ======================================

    async def character_event(self, character):

        events = {
            "chub": self.chub_event,
            "sqooq": self.sqooq_event,
            "lu": self.lu_event,
            "maddy": self.maddy_event,
            "toru": self.toru_event,
            "haven": self.haven_event,
            "caitlyn": self.caitlyn_event
        }

        await events[character]()

    # ======================================
    # CHUB — SHE/HER
    # ======================================

    async def chub_event(self):

        await self.interruption(
            "chub",
            "C H U B   I S   H E R E",
            (
                "Three gentle knocks come from the wardrobe.\n\n"
                "Chub steps out, holding a slice of birthday cake.\n\n"
                "*Wait... why hasn't anyone started the party?*\n\n"
                "She stares at the untouched candles.\n\n"
                "*Maddy was so excited about today.*"
            ),
            [
                self.choice(
                    "Ask About Birthday",
                    (
                        "Chub puts the cake down.\n\n"
                        "*She kept her invitation by the mirror. "
                        "She was scared we'd forget the date.*"
                    ),
                    memory=(
                        "Chub's Advice",
                        "Look for the birthday invitation at the vanity."
                    )
                ),

                self.choice(
                    "Eat Cake",
                    (
                        "The cake tastes strangely familiar.\n\n"
                        "When you look up, Chub is gone.\n\n"
                        "The candles are burning lower."
                    ),
                    cost=25,
                    reason="You lost track of time."
                ),

                self.choice(
                    "Ask Her to Leave",
                    (
                        "Chub looks disappointed.\n\n"
                        "*Fine. But don't forget her.*"
                    )
                )
            ]
        )

    # ======================================
    # SQOOQ — HE/HIM
    # ======================================

    async def sqooq_event(self):

        await self.interruption(
            "sqooq",
            "S Q O O Q   K N O C K S",
            (
                "Someone taps against the bedroom window.\n\n"
                "Sqooq is standing on the other side.\n\n"
                "*Why are you taking so long?*\n\n"
                "He points toward the photographs above the bed.\n\n"
                "*One of those looks wrong.*"
            ),
            [
                self.choice(
                    "Ask Which Picture",
                    (
                        "*Look at the shadows, obviously.*\n\n"
                        "He rolls his eyes."
                    ),
                    memory=(
                        "Sqooq's Warning",
                        "The unusual frame casts no shadow."
                    )
                ),

                self.choice(
                    "Open Window",
                    (
                        "You pull back the curtains.\n\n"
                        "Sqooq is no longer outside.\n\n"
                        "There is only a brick wall."
                    ),
                    cost=30,
                    reason="The window leads nowhere."
                ),

                self.choice(
                    "Ignore Him",
                    (
                        "He taps the glass once more "
                        "before disappearing."
                    )
                )
            ]
        )

    # ======================================
    # LU — SHE/HER
    # ======================================

    async def lu_event(self):

        await self.interruption(
            "lu",
            "A   L E T T E R   F R O M   L U",
            (
                "An envelope slides beneath the bedroom door.\n\n"
                "You recognize Lu's handwriting.\n\n"
                "*Some things cannot be explained. "
                "They have to be felt.*\n\n"
                "A dried rose is pressed against the seal.\n\n"
                "You hear her voice from the hallway.\n\n"
                "*Will you read it?*"
            ),
            [
                self.choice(
                    "Read Letter",
                    (
                        "The letter contains a short poem.\n\n"
                        "*The things she wore, the faces she kept, "
                        "the songs she loved.*\n\n"
                        "*That is how you bring her back.*"
                    ),
                    cost=20,
                    reason="You linger over Lu's letter.",
                    memory=(
                        "Lu's Letter",
                        (
                            "The final memories are ordered:\n"
                            "Promise, face, song."
                        )
                    )
                ),

                self.choice(
                    "Keep Rose",
                    (
                        "You take the rose.\n\n"
                        "Its petals crumble into dust."
                    )
                ),

                self.choice(
                    "Leave Envelope",
                    "The envelope slowly disappears."
                )
            ]
        )

    # ======================================
    # MADDY — SHE/HER
    # ======================================

    async def maddy_event(self):

        await self.interruption(
            "maddy",
            "M A D D Y   D O E S N ' T   R E M E M B E R",
            (
                "A girl appears in the vanity mirror.\n\n"
                "It is Maddy.\n\n"
                "She looks at you with unfamiliar eyes.\n\n"
                "*I'm sorry... do I know you?*\n\n"
                "She touches the mirror from the other side.\n\n"
                "*Why can't I remember anyone?*"
            ),
            [
                self.choice(
                    "Ask What She Remembers",
                    (
                        "Maddy closes her eyes.\n\n"
                        "*A burgundy ribbon... "
                        "a photograph... music.*\n\n"
                        "*Those things feel important.*"
                    ),
                    memory=(
                        "Maddy's Memories",
                        (
                            "A silk ribbon, a complete photograph "
                            "and a silver musical charm."
                        )
                    )
                ),

                self.choice(
                    "Touch Mirror",
                    (
                        "Your hand meets hers.\n\n"
                        "For a moment, every candle goes out.\n\n"
                        "When the light returns, she is gone."
                    ),
                    cost=40,
                    reason="The reflection steals your time."
                ),

                self.choice(
                    "Reassure Her",
                    (
                        "*You haven't forgotten everyone.*\n\n"
                        "Maddy smiles faintly.\n\n"
                        "*Please hurry.*"
                    )
                )
            ]
        )

    # ======================================
    # TORU — HE/HIM
    # ======================================

    async def toru_event(self):

        await self.interruption(
            "toru",
            "T O R U   H A S   A N   O F F E R",
            (
                "Toru appears beside the locked door.\n\n"
                "He examines a silver pocket watch.\n\n"
                "*You know, time is a rather interesting thing.*\n\n"
                "He holds out his hand.\n\n"
                "*Would you trade some of yours for a clue?*"
            ),
            [
                self.choice(
                    "Accept His Offer",
                    (
                        "Toru closes the pocket watch.\n\n"
                        "*Begin with the birthday. "
                        "It opens the writing desk.*\n\n"
                        "*Everything else follows.*"
                    ),
                    cost=35,
                    reason="Toru takes his payment.",
                    memory=(
                        "Toru's Bargain",
                        (
                            "The writing desk uses Maddy's "
                            "birthday in MMDD format."
                        )
                    )
                ),

                self.choice(
                    "Ask for More Time",
                    (
                        "Toru laughs quietly.\n\n"
                        "*That isn't how this works.*"
                    ),
                    cost=15,
                    reason="The negotiation wastes time."
                ),

                self.choice(
                    "Refuse",
                    (
                        "*Very well.*\n\n"
                        "He disappears, still holding the watch."
                    )
                )
            ]
        )

    # ======================================
    # HAVEN — HE/HIM
    # ======================================

    async def haven_event(self):

        await self.interruption(
            "haven",
            "H A V E N ' S   M E L O D Y",
            (
                "A distant melody begins playing.\n\n"
                "Haven is sitting beside the music box.\n\n"
                "He gently taps its wooden lid.\n\n"
                "*You can't play the right song "
                "if you don't understand its beginning.*"
            ),
            [
                self.choice(
                    "Ask About the Melody",
                    (
                        "Haven points toward the bookshelf.\n\n"
                        "*Read the poem. "
                        "Look at how every line starts.*"
                    ),
                    memory=(
                        "Haven's Advice",
                        (
                            "The first letters of the three "
                            "poetry lines identify the symbols."
                        )
                    )
                ),

                self.choice(
                    "Listen to Him Play",
                    (
                        "The melody is beautiful.\n\n"
                        "You briefly forget why you are here."
                    ),
                    cost=30,
                    reason="The melody distracts you.",
                    memory=(
                        "Haven's Song",
                        (
                            "The correct symbols are:\n\n"
                            f"**{' — '.join(self.symbols)}**"
                        )
                    )
                ),

                self.choice(
                    "Continue Exploring",
                    (
                        "Haven nods.\n\n"
                        "*Don't forget the music.*"
                    )
                )
            ]
        )

    # ======================================
    # CAITLYN — SHE/HER
    # ======================================

    async def caitlyn_event(self):

        await self.interruption(
            "caitlyn",
            "C A I T L Y N ' S   W A R N I N G",
            (
                "Caitlyn is standing beside the birthday cake.\n\n"
                "She looks worried.\n\n"
                "*The candles are getting shorter.*\n\n"
                "She glances toward the bedroom door.\n\n"
                "*Have you noticed the three spaces "
                "carved into it?*"
            ),
            [
                self.choice(
                    "Ask About the Door",
                    (
                        "*Every object has a number.*\n\n"
                        "*Put them in the order "
                        "the door describes.*"
                    ),
                    memory=(
                        "Caitlyn's Warning",
                        (
                            "Combine the ribbon's number, "
                            "the photograph's number and "
                            "the charm's number in that order."
                        )
                    )
                ),

                self.choice(
                    "Blow Out Candles",
                    (
                        "Caitlyn reaches toward you.\n\n"
                        "*No, don't—*\n\n"
                        "The room falls into darkness "
                        "before the candles relight."
                    ),
                    cost=45,
                    reason="You extinguished a forgotten memory."
                ),

                self.choice(
                    "Reassure Her",
                    (
                        "Caitlyn smiles nervously.\n\n"
                        "*Please don't leave Maddy here.*"
                    )
                )
            ]
        )

    # ======================================
    # HINT SYSTEM
    # ======================================

    async def hint(self):

        if self.hints_used >= 3:

            await self.send(
                "N O   H I N T S   R E M A I N",
                "You must continue on your own."
            )

            return

        if not self.desk_open:

            hint = (
                "Maddy's birthday invitation is at the vanity. "
                "The desk remembers the date."
            )

        elif not self.photo_restored:

            hint = (
                "One picture casts no shadow. "
                "Look behind it, then visit the photo album."
            )

        elif not self.music_open:

            hint = (
                "The first letter of each poetry line "
                "identifies a music box symbol."
            )

        else:

            hint = (
                "The ribbon represents the promise, "
                "the photograph represents the face, "
                "and the charm represents the song."
            )

        self.hints_used += 1

        await self.send(
            "A   F O R G O T T E N   M E M O R Y",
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
            "S H E   R E M E M B E R S",
            (
                "The keypad flashes green.\n\n"
                "The candles stop flickering.\n\n"
                "The bedroom door slowly opens.\n\n"
                "Maddy steps out of the mirror, "
                "holding the photograph in her hands.\n\n"
                "She looks at each familiar face.\n\n"
                "*Chub. Sqooq. Lu. Toru. Haven. Caitlyn.*\n\n"
                "She begins to smile.\n\n"
                "*I remember you.*\n\n"
                "Somewhere behind her, "
                "the music box begins playing.\n\n"
                "For the first time that evening, "
                "the birthday candles are blown out.\n\n"
                f"{divider()}\n\n"
                "**STATUS:** ESCAPED\n"
                "**Difficulty:** ★★★☆☆\n"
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
            "S H E   F O R G O T",
            (
                "The final candle extinguishes itself.\n\n"
                "The music box falls silent.\n\n"
                "One by one, the faces in the "
                "photographs begin to fade.\n\n"
                "Maddy looks at you one final time.\n\n"
                "*I'm sorry... who are you?*\n\n"
                "Her reflection disappears.\n\n"
                "The bedroom door will never open again.\n\n"
                f"{divider()}\n\n"
                "**STATUS:** FAILED\n"
                "**Difficulty:** ★★★☆☆\n\n"
                "This channel will close in 10 minutes."
            )
        )


# ==========================================
# AUTOMATIC MAP REGISTRATION
# ==========================================

ROOM_CLASS = MaddysRoom