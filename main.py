import os
import sys
import time
import math
import random
import asyncio
import discord
import importlib
import pkgutil
import logging

from discord import app_commands
from discord.ext import commands

sys.modules.setdefault("main", sys.modules[__name__])

# ==========================================
# CONFIGURATION
# ==========================================

TOKEN = os.getenv("DISCORD_TOKEN")

RED = 0x990000
DARK_RED = 0x650000
GREEN = 0x28704A

GAME_DURATION = 1800
LOOP_DURATION = 300
MAX_PLAYERS = 6
MAX_HINTS = 3
LOBBY_TIMEOUT = 600
CLEANUP_DELAY = 600

bot = commands.Bot(
    command_prefix="!",
    intents=discord.Intents.default()
)

MAPS = {}
ROOM_CLASSES = {}
SESSIONS = {}
LOBBIES = {}

logging.basicConfig(level=logging.INFO)


# ==========================================
# UTILITIES
# ==========================================

def embed(title, description="", color=RED):
    result = discord.Embed(
        title=title,
        description=description,
        color=color
    )
    result.set_footer(text="TORU • ESCAPE ROOMS")
    return result


def divider():
    return "━━━━━━━━━━━━━━━━━━━━"


def format_time(seconds):
    minutes, seconds = divmod(
        max(0, math.ceil(seconds)), 60
    )
    return f"{minutes:02d}:{seconds:02d}"


def player_mentions(players):
    return ", ".join(f"<@{p}>" for p in players)


def player_busy(guild_id, user_id, ignore_lobby=None):
    for lobby in list(LOBBIES.values()):
        if lobby is ignore_lobby:
            continue

        if (
            lobby.guild.id == guild_id
            and not lobby.closed
            and user_id in lobby.players
        ):
            return True

    for game in list(SESSIONS.values()):
        if (
            game.channel.guild.id == guild_id
            and user_id in game.players
            and (game.active or game.awaiting_replay)
        ):
            return True

    return False


async def private_reply(interaction, message):
    if interaction.response.is_done():
        await interaction.followup.send(
            message, ephemeral=True
        )
    else:
        await interaction.response.send_message(
            message, ephemeral=True
        )


async def remove_view(message):
    if message:
        try:
            await message.edit(view=None)
        except discord.HTTPException:
            pass


# ==========================================
# BUTTON SYSTEM
# ==========================================

class ActionButton(discord.ui.Button):

    def __init__(
        self,
        label,
        action,
        style=discord.ButtonStyle.secondary,
        row=None
    ):
        super().__init__(
            label=label,
            style=style,
            row=row
        )

        self.action = action

    async def callback(self, interaction):
        await self.action(interaction)


class ActionView(discord.ui.View):

    def __init__(self, timeout=1800):
        super().__init__(timeout=timeout)

    def add_action(
        self,
        label,
        action,
        style=discord.ButtonStyle.secondary,
        row=None
    ):
        self.add_item(
            ActionButton(label, action, style, row)
        )


# ==========================================
# COMBINATION INPUT
# ==========================================

class CodeModal(discord.ui.Modal):

    def __init__(self, game, target, length):
        super().__init__(
            title=f"Unlock {target}"[:45]
        )

        self.game = game
        self.target = target
        self.generation = game.generation
        self.loop_id = game.loop_id

        self.code = discord.ui.TextInput(
            label="Enter your answer",
            placeholder="Enter combination...",
            min_length=length,
            max_length=length,
            required=True
        )

        self.add_item(self.code)

    async def on_submit(self, interaction):

        if not await self.game.validate(
            interaction,
            self.generation,
            self.loop_id
        ):
            return

        await interaction.response.defer(
            ephemeral=True
        )

        async with self.game.action_lock:

            if not await self.game.validate(
                interaction,
                self.generation,
                self.loop_id
            ):
                return

            await self.game.check_code(
                self.target,
                str(self.code.value).strip()
            )

        await interaction.followup.send(
            "Answer submitted.",
            ephemeral=True
        )


# ==========================================
# SHARED ESCAPE ROOM ENGINE
# ==========================================

class EscapeRoom:

    def __init__(
        self,
        channel,
        host_id,
        players,
        map_id
    ):
        self.channel = channel
        self.host_id = host_id
        self.players = set(players)
        self.map_id = map_id
        self.config = MAPS[map_id]

        self.active = False
        self.finished = False
        self.awaiting_replay = False

        self.deadline = 0
        self.started_at = 0
        self.ended_at = None

        self.inventory = {}
        self.journal = {}

        self.timer_message = None
        self.timer_task = None
        self.event_task = None
        self.cleanup_task = None

        self.action_lock = asyncio.Lock()

        self.generation = 0
        self.loop_id = 0

        self.hints_used = 0
        self.reminders = set()

        self.event_messages = []
        self.pending_events = set()

    # --------------------------------------
    # COUNTDOWN
    # --------------------------------------

    def remaining(self):
        now = (
            self.ended_at
            if self.ended_at is not None
            else time.monotonic()
        )

        return max(0, self.deadline - now)

    def timer_description(self):
        return (
            f"## `{format_time(self.remaining())}`\n\n"
            f"**Room:** {self.config['name']}\n"
            f"**Difficulty:** {self.config['difficulty']}"
        )

    async def update_timer(self):
        if self.timer_message:
            try:
                await self.timer_message.edit(
                    embed=embed(
                        "T I M E   R E M A I N I N G",
                        self.timer_description()
                    )
                )
            except discord.HTTPException:
                pass

    async def send_reminders(self):

        thresholds = {
            300: "you only have 5 mins to escape.",
            240: "you only have 4 mins to escape.",
            180: "you only have 3 mins to escape.",
            120: "you only have 2 mins to escape.",
            60: "you only have 1 min to escape.",
            30: "you only have 30 seconds to escape.",
            10: "you only have 10 seconds to escape."
        }

        remaining = self.remaining()

        crossed = [
            threshold
            for threshold in thresholds
            if remaining <= threshold
            and threshold not in self.reminders
        ]

        if crossed:
            self.reminders.update(crossed)

            if remaining > 0:

                if len(crossed) > 1:
                    await self.channel.send(
                        f"you only have "
                        f"{math.ceil(remaining)} "
                        "seconds to escape."
                    )
                else:
                    await self.channel.send(
                        thresholds[crossed[0]]
                    )

    async def timer_loop(self):

        try:
            while self.active:

                async with self.action_lock:

                    if not self.active:
                        return

                    if self.remaining() <= 0:
                        await self.finish(False)
                        return

                    await self.update_timer()
                    await self.send_reminders()

                await asyncio.sleep(3)

        except asyncio.CancelledError:
            return

        except discord.NotFound:
            self.active = False
            self.finished = True
            SESSIONS.pop(self.channel.id, None)

        except Exception:
            logging.exception("Timer error")

            async with self.action_lock:
                if self.active:
                    await self.finish(False)

    async def lose_time(self, seconds, reason):

        if not self.active:
            return

        previous = self.remaining()
        self.deadline -= seconds
        remaining = self.remaining()

        await self.send(
            "T I M E   S T O L E N",
            (
                f"*{reason}*\n\n"
                f"## `− {format_time(seconds)}`\n\n"
                f"**Previous time:** "
                f"{format_time(previous)}\n"
                f"**Remaining time:** "
                f"{format_time(remaining)}"
            ),
            color=DARK_RED
        )

        await self.update_timer()
        await self.send_reminders()

        if remaining <= 0:
            await self.finish(False)

    # --------------------------------------
    # INTERACTION VALIDATION
    # --------------------------------------

    async def validate(
        self,
        interaction,
        generation=None,
        loop_id=None
    ):

        if interaction.channel_id != self.channel.id:
            await private_reply(
                interaction,
                "This belongs to another room."
            )
            return False

        if interaction.user.id not in self.players:
            await private_reply(
                interaction,
                "You are not a participant."
            )
            return False

        if not self.active or self.remaining() <= 0:
            await private_reply(
                interaction,
                "This escape room has ended."
            )
            return False

        if (
            generation is not None
            and generation != self.generation
        ):
            await private_reply(
                interaction,
                "This belongs to an old attempt."
            )
            return False

        if (
            loop_id is not None
            and loop_id != self.loop_id
        ):
            await private_reply(
                interaction,
                "This belongs to a previous loop."
            )
            return False

        return True

    # --------------------------------------
    # MESSAGES AND BUTTONS
    # --------------------------------------

    async def send(
        self,
        title,
        description="",
        view=None,
        color=RED
    ):
        return await self.channel.send(
            embed=embed(title, description, color),
            view=view,
            allowed_mentions=discord.AllowedMentions.none()
        )

    def button_view(self, options):

        view = ActionView()
        generation = self.generation
        loop_id = self.loop_id

        for label, action in options:

            async def callback(
                interaction,
                selected_action=action
            ):

                if not await self.validate(
                    interaction,
                    generation,
                    loop_id
                ):
                    return

                await interaction.response.defer()

                async with self.action_lock:

                    if not await self.validate(
                        interaction,
                        generation,
                        loop_id
                    ):
                        return

                    await selected_action()

            view.add_action(label, callback)

        return view

    async def code_button(
        self,
        title,
        description,
        target,
        length
    ):

        view = ActionView()
        generation = self.generation
        loop_id = self.loop_id

        async def enter(interaction):

            if not await self.validate(
                interaction,
                generation,
                loop_id
            ):
                return

            await interaction.response.send_modal(
                CodeModal(self, target, length)
            )

        view.add_action(
            "Enter Combination",
            enter,
            discord.ButtonStyle.danger
        )

        await self.send(title, description, view)

    # --------------------------------------
    # INVENTORY AND JOURNAL
    # --------------------------------------

    async def add_item(self, name, description):

        if name in self.inventory:
            return

        self.inventory[name] = description

        await self.send(
            "I T E M   R E C O V E R E D",
            f"**{name}**\n\n{description}"
        )

    async def remember(self, name, description):

        if name in self.journal:
            return

        self.journal[name] = description

        await self.send(
            "M E M O R Y   R E C O V E R E D",
            (
                f"**{name}**\n\n"
                f"{description}\n\n"
                "*A new entry has been added "
                "to your journal.*"
            )
        )

    async def show_entries(self, title, entries):

        page = ""

        for name, detail in entries.items():

            entry = f"**{name}**\n{detail}\n\n"

            for offset in range(0, len(entry), 3900):

                part = entry[offset:offset + 3900]

                if len(page) + len(part) > 4000:
                    await self.send(title, page)
                    page = ""

                page += part

        if page:
            await self.send(title, page)

    async def show_inventory(self):

        if not self.inventory:
            await self.send(
                "I N V E N T O R Y",
                "*Your inventory is empty.*"
            )
            return

        await self.show_entries(
            "I N V E N T O R Y",
            self.inventory
        )

    async def show_journal(self):

        if not self.journal:
            await self.send(
                "J O U R N A L",
                "*Nothing has been recorded.*"
            )
            return

        await self.show_entries(
            "J O U R N A L",
            self.journal
        )

    # --------------------------------------
    # MAP FUNCTIONS
    # --------------------------------------

    async def setup(self):
        pass

    async def introduction(self):
        raise NotImplementedError

    async def main_menu(self):
        raise NotImplementedError

    async def check_code(self, target, code):
        raise NotImplementedError

    async def start_events(self):
        pass

    async def hint(self):
        await self.send(
            "H I N T",
            "No hints are available."
        )

    # --------------------------------------
    # START SESSION
    # --------------------------------------

    async def start(self):

        self.generation += 1
        self.loop_id = 0

        self.active = True
        self.finished = False
        self.awaiting_replay = False

        self.inventory.clear()
        self.journal.clear()
        self.reminders.clear()
        self.pending_events.clear()
        self.event_messages.clear()

        self.hints_used = 0

        self.started_at = time.monotonic()
        self.ended_at = None

        self.deadline = (
            self.started_at + self.config["duration"]
        )

        await self.setup()
        await self.introduction()

        self.timer_message = await self.send(
            "T I M E   R E M A I N I N G",
            self.timer_description()
        )

        await self.main_menu()

        try:
            await self.timer_message.pin()
        except discord.HTTPException:
            pass

        self.timer_task = asyncio.create_task(
            self.timer_loop()
        )

        await self.start_events()

    async def disable_events(self):

        for message in self.event_messages:
            await remove_view(message)

        self.event_messages.clear()
        self.pending_events.clear()

    # --------------------------------------
    # END SESSION
    # --------------------------------------

    async def finish(self, won, abandoned=False):

        if self.finished:
            return

        won = won and self.remaining() > 0

        self.active = False
        self.finished = True
        self.ended_at = time.monotonic()

        current = asyncio.current_task()

        for task in [self.timer_task, self.event_task]:
            if task and task != current:
                task.cancel()

        await self.disable_events()

        if self.timer_message:
            try:
                await self.timer_message.edit(
                    embed=embed(
                        "ESCAPED" if won else "SESSION ENDED",
                        f"**Time remaining:** "
                        f"`{format_time(self.remaining())}`",
                        GREEN if won else RED
                    )
                )

                await self.timer_message.unpin()

            except discord.HTTPException:
                pass

        if won:
            await self.victory()

        elif abandoned:
            await self.send(
                "S E S S I O N   A B A N D O N E D",
                "*Some doors are better left unopened.*"
            )

        elif self.config.get("replay", False):
            self.awaiting_replay = True
            await self.replay_ending()

        else:
            await self.failure()

        self.cleanup_task = asyncio.create_task(
            self.cleanup()
        )

    async def victory(self):

        elapsed = self.ended_at - self.started_at

        await self.send(
            "Y O U   E S C A P E D",
            (
                "*The door opens.*\n\n"
                "For the first time, you are free.\n\n"
                f"{divider()}\n\n"
                f"**Room:** {self.config['name']}\n"
                f"**Difficulty:** "
                f"{self.config['difficulty']}\n"
                f"**Time played:** "
                f"{format_time(elapsed)}\n"
                f"**Time remaining:** "
                f"{format_time(self.remaining())}\n"
                f"**Hints used:** {self.hints_used}\n\n"
                "This channel will close in 10 minutes."
            ),
            color=GREEN
        )

    async def failure(self):

        await self.send(
            "Y O U   F A I L E D",
            (
                "The final second passes.\n\n"
                "The lock clicks.\n\n"
                "*The room has claimed you.*\n\n"
                "This channel will close in 10 minutes."
            )
        )

    # --------------------------------------
    # REPLAY FUNCTION
    # --------------------------------------

    async def replay_ending(self):

        view = ActionView(timeout=CLEANUP_DELAY)
        generation = self.generation

        async def retry(interaction):

            if interaction.user.id != self.host_id:
                await private_reply(
                    interaction,
                    "Only the host can restart."
                )
                return

            await interaction.response.defer()

            async with self.action_lock:

                if (
                    not self.awaiting_replay
                    or generation != self.generation
                ):
                    await private_reply(
                        interaction,
                        "This option has expired."
                    )
                    return

                self.awaiting_replay = False

                if self.cleanup_task:
                    self.cleanup_task.cancel()

                view.stop()

                await remove_view(interaction.message)
                await self.start()

        async def accept(interaction):

            if interaction.user.id != self.host_id:
                await private_reply(
                    interaction,
                    "Only the host can end the session."
                )
                return

            await interaction.response.defer()

            async with self.action_lock:

                if (
                    not self.awaiting_replay
                    or generation != self.generation
                ):
                    await private_reply(
                        interaction,
                        "This option has expired."
                    )
                    return

                self.awaiting_replay = False
                view.stop()

                await remove_view(interaction.message)

                if self.cleanup_task:
                    self.cleanup_task.cancel()

                await self.send(
                    "F A T E   A C C E P T E D",
                    (
                        "*Tomorrow never came.*\n\n"
                        "This channel will close "
                        "in 30 seconds."
                    )
                )

                self.cleanup_task = asyncio.create_task(
                    self.cleanup(30)
                )

        view.add_action(
            "Begin Again",
            retry,
            discord.ButtonStyle.danger
        )

        view.add_action(
            "Accept Your Fate",
            accept
        )

        await self.send(
            "T O M O R R O W   N E V E R   C A M E",
            (
                "The clock strikes midnight.\n\n"
                "You thought this time would be different.\n\n"
                "Yet somewhere, a record begins to spin.\n\n"
                "Rain strikes the windows.\n\n"
                "Two cups of coffee sit on the dining table.\n"
                "One is still warm.\n\n"
                "*Perhaps you'll remember next time.*\n\n"
                f"{divider()}\n\n"
                f"**Difficulty:** "
                f"{self.config['difficulty']}\n"
                f"**Loops experienced:** {self.loop_id}\n"
                "**Status:** Trapped\n\n"
                "Would you like to begin again?\n\n"
                "*All progress will be reset.*"
            ),
            view
        )

    async def cleanup(self, delay=CLEANUP_DELAY):

        try:

            await asyncio.sleep(delay)

            async with self.action_lock:

                if self.active:
                    return

                self.awaiting_replay = False
                SESSIONS.pop(self.channel.id, None)

                await self.channel.delete(
                    reason="Toru escape room ended"
                )

        except (
            asyncio.CancelledError,
            discord.HTTPException
        ):
            pass


# ==========================================
# AUTOMATIC MAP LOADING
# ==========================================

def load_maps():

    import maps

    MAPS.clear()
    ROOM_CLASSES.clear()

    for info in pkgutil.iter_modules(maps.__path__):

        if info.name.startswith("_"):
            continue

        module = importlib.import_module(
            f"maps.{info.name}"
        )

        if not hasattr(module, "MAP"):
            continue

        if not hasattr(module, "ROOM_CLASS"):
            raise RuntimeError(
                f"{info.name} is missing ROOM_CLASS."
            )

        config = dict(module.MAP)

        required = {
            "id",
            "number",
            "name",
            "difficulty",
            "description"
        }

        if not required.issubset(config):
            raise RuntimeError(
                f"Invalid map: {info.name}"
            )

        config.setdefault("duration", GAME_DURATION)
        config.setdefault("replay", False)

        map_id = config["id"]

        if map_id in MAPS:
            raise RuntimeError(
                f"Duplicate map ID: {map_id}"
            )

        if not issubclass(
            module.ROOM_CLASS, EscapeRoom
        ):
            raise RuntimeError(
                f"Invalid room class: {info.name}"
            )

        MAPS[map_id] = config
        ROOM_CLASSES[map_id] = module.ROOM_CLASS

        print(
            f"Loaded: {config['number']} "
            f"— {config['name']}"
        )

    ordered = sorted(
        MAPS.items(),
        key=lambda item: item[1]["number"]
    )

    MAPS.clear()
    MAPS.update(ordered)

    print(f"Loaded {len(MAPS)} escape rooms.")


# ==========================================
# MULTIPLAYER LOBBY
# ==========================================

class EscapeLobby:

    def __init__(self, interaction, map_id):

        self.guild = interaction.guild
        self.channel = interaction.channel

        self.host_id = interaction.user.id
        self.players = {self.host_id}

        self.map_id = map_id
        self.config = MAPS[map_id]

        self.closed = False
        self.message = None
        self.lock = asyncio.Lock()

        self.key = (
            self.guild.id,
            self.host_id
        )

    def lobby_embed(self):

        participants = "\n".join(
            f"• <@{player}>"
            for player in self.players
        )

        return embed(
            f"{self.config['number']} — "
            f"{self.config['name'].upper()}",
            (
                f"{self.config['difficulty']}\n\n"
                f"*{self.config['description']}*\n\n"
                f"{divider()}\n\n"
                f"**Host:** <@{self.host_id}>\n"
                f"**Players:** "
                f"{len(self.players)}/{MAX_PLAYERS}\n\n"
                f"{participants}\n\n"
                f"**Time limit:** "
                f"{self.config['duration'] // 60} minutes\n"
                "**Mode:** Solo / Multiplayer\n\n"
                "Join before the host begins."
            )
        )

    def lobby_view(self):

        view = ActionView(timeout=LOBBY_TIMEOUT)

        view.add_action(
            "Join",
            self.join,
            discord.ButtonStyle.success
        )

        view.add_action("Leave", self.leave)

        view.add_action(
            "Start Game",
            self.start_game,
            discord.ButtonStyle.danger
        )

        view.add_action("Cancel", self.cancel)

        return view

    async def refresh(self):

        if self.message:
            await self.message.edit(
                embed=self.lobby_embed()
            )

    async def join(self, interaction):

        async with self.lock:

            if self.closed:
                return await private_reply(
                    interaction,
                    "This lobby is closed."
                )

            if interaction.user.id in self.players:
                return await private_reply(
                    interaction,
                    "You already joined."
                )

            if player_busy(
                self.guild.id,
                interaction.user.id,
                self
            ):
                return await private_reply(
                    interaction,
                    "You are already in another game."
                )

            if len(self.players) >= MAX_PLAYERS:
                return await private_reply(
                    interaction,
                    "This lobby is full."
                )

            self.players.add(interaction.user.id)

            await interaction.response.defer()
            await self.refresh()

    async def leave(self, interaction):

        async with self.lock:

            if self.closed:
                return await private_reply(
                    interaction,
                    "This lobby is closed."
                )

            if interaction.user.id == self.host_id:
                return await private_reply(
                    interaction,
                    "The host must cancel the lobby."
                )

            if interaction.user.id not in self.players:
                return await private_reply(
                    interaction,
                    "You haven't joined."
                )

            self.players.discard(interaction.user.id)

            await interaction.response.defer()
            await self.refresh()

    async def cancel(self, interaction):

        async with self.lock:

            if interaction.user.id != self.host_id:
                return await private_reply(
                    interaction,
                    "Only the host can cancel."
                )

            if self.closed:
                return await private_reply(
                    interaction,
                    "This lobby is closed."
                )

            self.closed = True
            LOBBIES.pop(self.key, None)

            await interaction.response.edit_message(
                embed=embed(
                    "L O B B Y   C A N C E L L E D",
                    "The escape room has been cancelled."
                ),
                view=None
            )

    async def expire(self):

        await asyncio.sleep(LOBBY_TIMEOUT)

        async with self.lock:

            if self.closed:
                return

            self.closed = True
            LOBBIES.pop(self.key, None)

            try:
                await self.message.edit(
                    embed=embed(
                        "L O B B Y   E X P I R E D",
                        "The host did not begin the game."
                    ),
                    view=None
                )

            except discord.HTTPException:
                pass

    async def start_game(self, interaction):

        async with self.lock:

            if interaction.user.id != self.host_id:
                return await private_reply(
                    interaction,
                    "Only the host can start."
                )

            if self.closed:
                return await private_reply(
                    interaction,
                    "This lobby is closed."
                )

            await interaction.response.defer()

            overwrites = {
                self.guild.default_role:
                    discord.PermissionOverwrite(
                        view_channel=False
                    ),

                self.guild.me:
                    discord.PermissionOverwrite(
                        view_channel=True,
                        send_messages=True,
                        read_message_history=True,
                        embed_links=True,
                        manage_channels=True
                    )
            }

            for player_id in self.players:

                member = self.guild.get_member(player_id)

                if member is None:
                    try:
                        member = await self.guild.fetch_member(
                            player_id
                        )
                    except discord.HTTPException:
                        return await private_reply(
                            interaction,
                            "A participant is unavailable."
                        )

                overwrites[member] = (
                    discord.PermissionOverwrite(
                        view_channel=True,
                        send_messages=True,
                        read_message_history=True
                    )
                )

            try:
                channel = (
                    await self.guild.create_text_channel(
                        name=(
                            f"escape-"
                            f"{self.map_id.replace('_', '-')}-"
                            f"{random.randint(1000, 9999)}"
                        ),
                        overwrites=overwrites,
                        category=getattr(
                            self.channel,
                            "category",
                            None
                        ),
                        reason="Toru escape room"
                    )
                )

            except discord.HTTPException:
                return await private_reply(
                    interaction,
                    "Unable to create the channel. "
                    "Check Toru's permissions."
                )

            game = None

            try:
                game_class = ROOM_CLASSES[self.map_id]

                game = game_class(
                    channel,
                    self.host_id,
                    self.players,
                    self.map_id
                )

                SESSIONS[channel.id] = game

                async with game.action_lock:
                    await game.start()

            except Exception:

                logging.exception("Room initialization failed")

                if game:
                    game.active = False

                    for task in [
                        game.timer_task,
                        game.event_task
                    ]:
                        if task:
                            task.cancel()

                SESSIONS.pop(channel.id, None)

                try:
                    await channel.delete()
                except discord.HTTPException:
                    pass

                return await private_reply(
                    interaction,
                    "The escape room failed to start."
                )

            self.closed = True
            LOBBIES.pop(self.key, None)

            await self.message.edit(
                embed=embed(
                    "T H E   G A M E   B E G I N S",
                    (
                        f"**{self.config['name']}**\n\n"
                        f"{self.config['difficulty']}\n\n"
                        f"Enter your room: {channel.mention}"
                    )
                ),
                view=None
            )


# ==========================================
# MAP SELECTION MENU
# ==========================================

class MapSelect(discord.ui.Select):

    def __init__(self, owner_id, map_ids):

        self.owner_id = owner_id

        options = []

        for map_id in map_ids:

            config = MAPS[map_id]

            options.append(
                discord.SelectOption(
                    label=config["name"][:100],
                    value=map_id,
                    description=(
                        f"{config['difficulty']} | "
                        f"{config['description']}"
                    )[:100]
                )
            )

        super().__init__(
            placeholder="Choose your escape room...",
            min_values=1,
            max_values=1,
            options=options
        )

    async def callback(self, interaction):

        if interaction.user.id != self.owner_id:
            return await private_reply(
                interaction,
                "This is not your selection menu."
            )

        if player_busy(
            interaction.guild.id,
            interaction.user.id
        ):
            return await private_reply(
                interaction,
                "You are already in an escape room or lobby."
            )

        lobby = EscapeLobby(
            interaction,
            self.values[0]
        )

        LOBBIES[lobby.key] = lobby

        try:
            await interaction.response.edit_message(
                embed=lobby.lobby_embed(),
                view=lobby.lobby_view()
            )
        except discord.HTTPException:
            LOBBIES.pop(lobby.key, None)
            raise

        lobby.message = interaction.message

        asyncio.create_task(lobby.expire())


def map_selection_embed(page=0):

    configs = list(MAPS.values())
    configs = configs[page * 10:(page + 1) * 10]

    description = (
        "*Choose your destination carefully. "
        "Not every room wants you to leave.*\n\n"
        f"{divider()}\n\n"
    )

    for config in configs:

        description += (
            f"**{config['number']} — "
            f"{config['name']}**\n"
            f"{config['difficulty']}\n\n"
            f"{config['description'][:180]}\n"
            f"**Time limit:** "
            f"{config['duration'] // 60} minutes\n\n"
            f"{divider()}\n\n"
        )

    description += "**Mode:** Solo / Multiplayer"

    return embed(
        "E S C A P E   R O O M S",
        description
    )


class MapSelectView(discord.ui.View):

    def __init__(self, owner_id, page=0):

        super().__init__(timeout=180)

        self.owner_id = owner_id
        self.page = page

        ids = list(MAPS)

        self.add_item(
            MapSelect(
                owner_id,
                ids[page * 10:(page + 1) * 10]
            )
        )

        if page > 0:
            self.add_item(
                ActionButton(
                    "Previous",
                    self.previous
                )
            )

        if (page + 1) * 10 < len(ids):
            self.add_item(
                ActionButton(
                    "Next",
                    self.next_page
                )
            )

    async def change_page(self, interaction, page):

        if interaction.user.id != self.owner_id:
            return await private_reply(
                interaction,
                "This is not your selection menu."
            )

        await interaction.response.edit_message(
            embed=map_selection_embed(page),
            view=MapSelectView(self.owner_id, page)
        )

    async def previous(self, interaction):
        await self.change_page(
            interaction, self.page - 1
        )

    async def next_page(self, interaction):
        await self.change_page(
            interaction, self.page + 1
        )


# ==========================================
# SLASH COMMANDS
# ==========================================

@bot.tree.command(
    name="start",
    description="Choose an escape room."
)
@app_commands.guild_only()
async def start_command(interaction: discord.Interaction):

    if not MAPS:
        return await private_reply(
            interaction,
            "No escape rooms are installed."
        )

    if player_busy(
        interaction.guild.id,
        interaction.user.id
    ):
        return await private_reply(
            interaction,
            "You are already in a game or lobby."
        )

    await interaction.response.send_message(
        embed=map_selection_embed(),
        view=MapSelectView(interaction.user.id)
    )


async def get_game(interaction):

    game = SESSIONS.get(interaction.channel_id)

    if not game:
        await private_reply(
            interaction,
            "There is no active escape room here."
        )
        return None

    if not await game.validate(interaction):
        return None

    return game


async def run_action(interaction, game, action):

    generation = game.generation
    loop_id = game.loop_id

    await interaction.response.defer(
        ephemeral=True
    )

    async with game.action_lock:

        if not await game.validate(
            interaction,
            generation,
            loop_id
        ):
            return

        await action()

    await interaction.followup.send(
        "Done.",
        ephemeral=True
    )


@bot.tree.command(
    name="room",
    description="Reopen room navigation."
)
async def room_command(interaction: discord.Interaction):

    game = await get_game(interaction)

    if game:
        await run_action(
            interaction, game, game.main_menu
        )


@bot.tree.command(
    name="inventory",
    description="View your shared inventory."
)
async def inventory_command(
    interaction: discord.Interaction
):

    game = await get_game(interaction)

    if game:
        await run_action(
            interaction, game, game.show_inventory
        )


@bot.tree.command(
    name="journal",
    description="View discovered memories and clues."
)
async def journal_command(
    interaction: discord.Interaction
):

    game = await get_game(interaction)

    if game:
        await run_action(
            interaction, game, game.show_journal
        )


@bot.tree.command(
    name="time",
    description="Check the remaining time."
)
async def time_command(interaction: discord.Interaction):

    game = await get_game(interaction)

    if game:
        await interaction.response.send_message(
            embed=embed(
                "T I M E   R E M A I N I N G",
                game.timer_description()
            )
        )


@bot.tree.command(
    name="hint",
    description="Request an escape room hint."
)
async def hint_command(interaction: discord.Interaction):

    game = await get_game(interaction)

    if game:
        await run_action(
            interaction, game, game.hint
        )


@bot.tree.command(
    name="abandon",
    description="Abandon your escape room."
)
async def abandon_command(
    interaction: discord.Interaction
):

    game = await get_game(interaction)

    if not game:
        return

    if interaction.user.id != game.host_id:
        return await private_reply(
            interaction,
            "Only the host can abandon the game."
        )

    view = ActionView(timeout=30)
    generation = game.generation

    async def confirm(button_interaction):

        if button_interaction.user.id != game.host_id:
            return await private_reply(
                button_interaction,
                "Only the host can confirm."
            )

        await button_interaction.response.defer()

        async with game.action_lock:

            if not await game.validate(
                button_interaction,
                generation
            ):
                return

            await remove_view(
                button_interaction.message
            )

            await game.finish(False, abandoned=True)

    async def cancel(button_interaction):

        if button_interaction.user.id != game.host_id:
            return await private_reply(
                button_interaction,
                "Only the host can cancel."
            )

        await button_interaction.response.edit_message(
            embed=embed(
                "C O N T I N U E",
                "Your escape room remains active."
            ),
            view=None
        )

    view.add_action(
        "Abandon Game",
        confirm,
        discord.ButtonStyle.danger
    )

    view.add_action("Continue Playing", cancel)

    await interaction.response.send_message(
        embed=embed(
            "A B A N D O N   T H E   R O O M ?",
            "All current progress will be lost."
        ),
        view=view
    )


@bot.tree.command(
    name="escapehelp",
    description="View Toru's commands."
)
async def help_command(interaction: discord.Interaction):

    await interaction.response.send_message(
        embed=embed(
            "T O R U   —   C O M M A N D S",
            (
                "**/start**\n"
                "Select an escape room.\n\n"
                "**/room**\n"
                "Reopen navigation.\n\n"
                "**/inventory**\n"
                "View collected items.\n\n"
                "**/journal**\n"
                "View discovered memories and clues.\n\n"
                "**/time**\n"
                "Check the countdown.\n\n"
                "**/hint**\n"
                "Request assistance.\n\n"
                "**/abandon**\n"
                "End the current game.\n\n"
                "**/escapehelp**\n"
                "Display this menu.\n\n"
                f"{divider()}\n\n"
                "*Every second matters.*"
            )
        )
    )


# ==========================================
# CHANNEL DELETION
# ==========================================

@bot.event
async def on_guild_channel_delete(channel):

    game = SESSIONS.pop(channel.id, None)

    if game:

        game.active = False
        game.finished = True
        game.awaiting_replay = False

        for task in [
            game.timer_task,
            game.event_task,
            game.cleanup_task
        ]:
            if task and task != asyncio.current_task():
                task.cancel()


# ==========================================
# BOT STARTUP
# ==========================================

@bot.event
async def on_ready():

    if not getattr(bot, "commands_synced", False):

        try:
            synced = await bot.tree.sync()
            bot.commands_synced = True
            print(f"Synced {len(synced)} commands.")

        except Exception:
            logging.exception("Command sync failed")

    await bot.change_presence(
        activity=discord.Game(
            name="/start | Escape Rooms"
        )
    )

    print(f"Toru is online as {bot.user}")
    print(f"Available maps: {len(MAPS)}")


if __name__ == "__main__":

    if not TOKEN:
        raise RuntimeError(
            "DISCORD_TOKEN is missing."
        )

    load_maps()

    bot.run(TOKEN)