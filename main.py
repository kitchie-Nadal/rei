import discord
import asyncio
import json
import os
import random
import time
import yt_dlp
from collections import deque, defaultdict
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from discord.ext import commands
from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "Rin is alive!"

def run():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 8080)))

def keep_alive():
    t = Thread(target=run)
    t.start()

keep_alive()


token = os.getenv("DISCORD_TOKEN") # PALITAN MO NG TOKEN MO
OWNER_ID = 1053294333794725919
LEVEL_UP_CHANNEL_ID = None # PALITAN MO NG CHANNEL ID NG #level-ups MO
DATA_DIR = "data"
PREFIX = "?" 
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
WARNINGS_FILE = os.path.join(DATA_DIR, "warnings.json")
WHITELIST_FILE = os.path.join(DATA_DIR, "whitelist.json")
LOGS_FILE = os.path.join(DATA_DIR, "logs.json")
os.makedirs(DATA_DIR, exist_ok=True)

intents = discord.Intents.all()

started_at = time.time()

bot = commands.Bot(
    command_prefix=PREFIX,
    intents=intents,
    help_command=None
)

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}')
    print('rin_cute')
    await bot.change_presence(status=discord.Status.dnd, activity=discord.CustomActivity(name="wait Rin, u da real goat"))

# #dm_all Hello everyone!
@bot.command()
async def dm_all(ctx, *, message="Hello! This is a message from the server admin."):
    await ctx.send("Sending DMs to everyone... Please wait.")
    success = 0
    failed = 0
    for member in ctx.guild.members:
        if member.bot:
            continue
        try:
            await member.send(message)
            success += 1
            await asyncio.sleep(10)
        except:
            failed += 1
    await ctx.send(f"Done! Success: {success} | Failed: {failed}")

afk_users = {}
snipes = {}

# 1. ROLE - ?role @user @role
@bot.command()
@commands.has_permissions(manage_roles=True)
async def role(ctx, member: discord.Member, role: discord.Role):
    await member.add_roles(role)
    await ctx.send(f"You gave {member.mention} the {role.name} role.")

@role.error
async def role_error(ctx, error):
    await ctx.send("Usage: ?role @user @role")

# 2. AFK - ?afk reason mo
@bot.command()
async def afk(ctx, *, reason="AFK"):
    afk_users[ctx.author.id] = reason
    await ctx.send(f"You already AFK: {reason}")

@bot.command()
async def back(ctx):
    if ctx.author.id in afk_users:
        del afk_users[ctx.author.id]
        await ctx.send("Welcome back, AFK removed!")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Pag bumalik yung AFK na tao at nag-chat
    if message.author.id in afk_users and not message.content.startswith("!afk"):
        del afk_users[message.author.id]
        await message.channel.send(f"Welcome back {message.author.mention}, AFK removed!")

    # Pag may nag-mention sa AFK na tao
    for user in message.mentions:
        if user.id in afk_users:
            await message.channel.send(f"{user.name} is currently AFK: {afk_users[user.id]}")

    await bot.process_commands(message)

# 3. SNIPE - ?snipe
@bot.event
async def on_message_delete(message):
    if message.author.bot:
        return
    snipes[message.channel.id] = {
        "content": message.content,
        "author": message.author,
        "image": message.attachments[0].url if message.attachments else None
    }

@bot.command()
async def snipe(ctx):
    data = snipes.get(ctx.channel.id)
    if not data:
        await ctx.send("none.")
        return

    embed = discord.Embed(
        description=data["content"] or "[pic]",
        color=discord.Color.blurple()
    )
    embed.set_author(name=f"Deleted by {data['author']}", icon_url=data["author"].display_avatar.url)
    if data["image"]:
        embed.set_image(url=data["image"])
    await ctx.send(embed=embed)

# ===== AUTO-MOD =====
user_messages = defaultdict(list)
user_warnings = defaultdict(int)
MUTE_ROLE_NAME = "Muted"
async def get_or_create_muted_role(guild):
    role = discord.utils.get(guild.roles, name=MUTE_ROLE_NAME)
    if not role:
        role = await guild.create_role(name=MUTE_ROLE_NAME, reason="Auto-Mod Muted Role")
        for channel in guild.channels:
            await channel.set_permissions(role, send_messages=False, speak=False, add_reactions=False)
    return role

@bot.command()
async def say(ctx, channel: discord.TextChannel, *, message):
    embed = discord.Embed(title=" .𖥔 ݁ ˖ִ ࣪⚝₊ ⊹˚ ", description=message, color=0x3d0c02)
    embed.set_footer(text=f"**{ctx.guild.name}**")
    await channel.send(embed=embed)
    await ctx.send(f"Message sent to {channel.mention}!")

@bot.command()
async def dm(ctx, member: discord.Member, *, message):
    try:
        await member.send(message)
        await ctx.send(f"Message sent to {member.name}!")
    except:
        await ctx.send(f"Could not send message to {member.name}.")

@bot.command()
async def announce(ctx, channel: discord.TextChannel, *, message):
    embed = discord.Embed(title="📢 ANNOUNCEMENT", description=message, color=0x3d0c02)
    embed.set_footer(text=f"**{ctx.guild.name}**")
    await channel.send(embed=embed)
    await ctx.send(f"Announcement sent to {channel.mention}!")

@bot.command()
async def warnings(ctx, member: discord.Member = None):
    user = member or ctx.author
    await ctx.send(f"{user.mention} has **{user_warnings[user.id]}** warning(s).")

@bot.command()
async def clearwarns(ctx, member: discord.Member):
    if not ctx.author.guild_permissions.manage_messages:
        await ctx.send("You don't have permission!")
        return
    user_warnings[member.id] = 0
    await ctx.send(f"Cleared warnings for {member.mention} ✅")

@bot.command()
async def warn(ctx, member: discord.Member, *, reason="No reason"):
    if not ctx.author.guild_permissions.manage_messages:
        await ctx.send("You don't have permission!")
        return
    user_warnings[member.id] += 1
    warns = user_warnings[member.id]
    embed = discord.Embed(title="⚠️ WARNING", description=f"{member.mention} has been warned!", color=0x800000)
    embed.add_field(name="reason", value=reason, inline=False)
    embed.add_field(name="Total Warning", value=f"{warns}/3", inline=False)
    await ctx.send(embed=embed)
    try:
        await member.send(f"Rin, warned you in **{ctx.guild.name}** for: {reason} - You have {warns}/3 warnings.")
    except:
        pass
    if warns >= 3:
        muted_role = await get_or_create_muted_role(ctx.guild)
        await member.add_roles(muted_role)
        await ctx.send(f"{member.mention} muted for 3 warnings! 🔇")
        user_warnings[member.id] = 0

@bot.command()
async def sticker(ctx):
    sticker_id = 123456789012345678
    try:
        sticker = await bot.fetch_sticker(sticker_id)
        await ctx.send(stickers=[sticker])
    except:
        await ctx.send("https://i.pinimg.com/736x/e2/31/29/e23129c3c256de1ba722ecc1cfec88cc.jpg")



# new
# Install: pip install -U discord.py
# Set DISCORD_TOKEN as an environment variable before running.
def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


config = load_json(CONFIG_FILE, {})
warnings_db = load_json(WARNINGS_FILE, {})
whitelist_db = load_json(WHITELIST_FILE, {})
logs_db = load_json(LOGS_FILE, {})
join_times = defaultdict(deque)
lockdown_snapshots = {}

def is_whitelisted(guild_id, user_id):
    return str(user_id) in whitelist_db.get(str(guild_id), [])


async def record(guild, text):
    entry = {
        "time": datetime.now(timezone.utc).isoformat(),
        "event": text
    }
    logs_db.setdefault(str(guild.id), []).append(entry)
    logs_db[str(guild.id)] = logs_db[str(guild.id)][-300:]
    save_json(LOGS_FILE, logs_db)

    channel_id = config.get(str(guild.id), {}).get("log_channel")
    channel = guild.get_channel(channel_id) if channel_id else None
    if channel:
        try:
            await channel.send(f"```{text[:1800]}```")
        except discord.HTTPException:
            pass


async def security_alert(guild, text):
    await record(guild, "SECURITY ALERT: " + text)


async def lock_guild(guild):
    everyone = guild.default_role
    changed = 0
    for channel in guild.text_channels:
        try:
            overwrites = channel.overwrites_for(everyone)
            key = (guild.id, channel.id)
            if key not in lockdown_snapshots:
                lockdown_snapshots[key] = overwrites.send_messages
            overwrites.send_messages = False
            await channel.set_permissions(
                everyone, overwrite=overwrites,
                reason="Emergency security lockdown"
            )
            changed += 1
        except (discord.Forbidden, discord.HTTPException):
            continue
    return changed


async def unlock_guild(guild):
    everyone = guild.default_role
    restored = 0
    for channel in guild.text_channels:
        key = (guild.id, channel.id)
        if key not in lockdown_snapshots:
            continue
        try:
            overwrites = channel.overwrites_for(everyone)
            overwrites.send_messages = lockdown_snapshots.pop(key)
            await channel.set_permissions(
                everyone, overwrite=overwrites,
                reason="End emergency security lockdown"
            )
            restored += 1
        except (discord.Forbidden, discord.HTTPException):
            continue
    return restored


@bot.event
async def on_member_join(member):
    guild = member.guild
    now = time.time()
    q = join_times[guild.id]
    q.append(now)
    while q and now - q[0] > 20:
        q.popleft()

    await record(guild, f"Member joined: {member} ({member.id})")
    try:
        await member.send(
            f"Hello {member.name}! Welcome to *Noir*! HSV mo na kami, kasi kung hindi magtatampo ako."
        )
    except discord.HTTPException:
        print(f"Could not DM {member.name}")

    threshold = config.get(str(guild.id), {}).get("raid_threshold", 8)
    if len(q) >= threshold:
        await security_alert(
            guild,
            f"Possible join raid: {len(q)} members joined within 20 seconds."
        )


@bot.event
async def on_member_remove(member):
    await record(member.guild, f"Member left: {member} ({member.id})")


@bot.event
async def on_guild_channel_delete(channel):
    await security_alert(
        channel.guild,
        f"Channel deleted: {channel.name} ({channel.id}). Check Audit Log."
    )


@bot.event
async def on_guild_role_delete(role):
    await security_alert(
        role.guild,
        f"Role deleted: {role.name} ({role.id}). Check Audit Log."
    )


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.reply("You don't have permission to use that command.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.reply(f"Missing argument: `{error.param.name}`.")
    elif isinstance(error, commands.BadArgument):
        await ctx.reply("Invalid argument. Check the command usage.")
    elif isinstance(error, commands.CommandNotFound):
        return
    else:
        print(f"Command error: {error}")
        await ctx.reply("Something went wrong while running that command.")

@bot.command()
async def rin(ctx):
    embed = discord.Embed(
        title="Discord Security Bot — Commands",
        description=f"Prefix: `{PREFIX}` | Sensitive commands require permissions.",
        color=discord.Color(0x800000)
    )
    sections = {
        "Yap": (
            "`say` `announce` `dm`"
        ),
        
        "Rank & Economy": (
            "`rank` `leaderboard` `balance` `bal` `daily` "
            "`beg` `coinflip` `slots` `gamble` `pay` `rich`"
        ),

        "Music": "`join` `play` `stop` `pause` `resume` `leave`",

        "Security": (
            "`antinuke` `antiraid` `security` `raidstatus` "
            "`panic` `lockdown` `unlock` `whitelist` "
            "`unwhitelist` `raidlogs`"
        ),

        "Moderation": (
            "`ban` `kick` `timeout` `untimeout` `warn` "
            "`warnings` `purge` `slowmode` `unban` `clearwarns` ` role` `roles` `snipe` `afk`"
        ),

        "Server Info": (
            "`serverinfo` `userinfo` `roleinfo` "
            "`channelinfo` `servericon` `membercount`"
        ),

        "Utility": "`ping` `uptime` `botinfo` `avatar` `poll`",

        "Logging & Backup": (
            "`logsetup` `modlogs` `joinlogs` `actionlogs` "
            "`exportlogs` `backup`"
        ),

        "Rin Cute": (
            "`sticker`"
        )
    }

    for name, value in sections.items():
        embed.add_field(name=name, value=value, inline=False)

    await ctx.reply(embed=embed)

# SECURITY
@bot.command()
@commands.has_permissions(administrator=True)
async def antinuke(ctx, state: str = None):
    if state not in ("on", "off"):
        return await ctx.reply("Usage: `?antinuke on` or `?antinuke off`")
    config.setdefault(str(ctx.guild.id), {})["antinuke"] = state == "on"
    save_json(CONFIG_FILE, config)
    await ctx.reply(f"Anti-nuke monitoring: **{state.upper()}**")
    await record(ctx.guild, f"Anti-nuke monitoring set to {state} by {ctx.author}.")


@bot.command()
@commands.has_permissions(administrator=True)
async def antiraid(ctx, state: str = None):
    if state not in ("on", "off"):
        return await ctx.reply("Usage: `?antiraid on` or `?antiraid off`")
    config.setdefault(str(ctx.guild.id), {})["antiraid"] = state == "on"
    save_json(CONFIG_FILE, config)
    await ctx.reply(f"Anti-raid monitoring: **{state.upper()}**")


@bot.command()
@commands.has_permissions(administrator=True)
async def security(ctx):
    c = config.get(str(ctx.guild.id), {})
    await ctx.reply(
        f"🛡️ Security status\n"
        f"Anti-nuke monitoring: **{'ON' if c.get('antinuke') else 'OFF'}**\n"
        f"Anti-raid monitoring: **{'ON' if c.get('antiraid') else 'OFF'}**\n"
        f"Raid threshold: **{c.get('raid_threshold', 8)} joins / 20 sec**"
    )


@bot.command()
@commands.has_permissions(administrator=True)
async def raidstatus(ctx):
    q = join_times[ctx.guild.id]
    await ctx.reply(f"Recent joins in the last 20 seconds: **{len(q)}**")


@bot.command()
@commands.has_permissions(administrator=True)
async def panic(ctx):
    count = await lock_guild(ctx.guild)
    await record(ctx.guild, f"Emergency lockdown started by {ctx.author}.")
    await ctx.reply(f"🚨 Lockdown enabled in {count} text channels.")


@bot.command()
@commands.has_permissions(administrator=True)
async def lockdown(ctx):
    count = await lock_guild(ctx.guild)
    await record(ctx.guild, f"Lockdown started by {ctx.author}.")
    await ctx.reply(f"🔒 Locked {count} text channels.")


@bot.command()
@commands.has_permissions(administrator=True)
async def unlock(ctx):
    count = await unlock_guild(ctx.guild)
    await record(ctx.guild, f"Lockdown ended by {ctx.author}.")
    await ctx.reply(f"🔓 Restored saved permissions in {count} text channels.")


@bot.command()
@commands.has_permissions(administrator=True)
async def whitelist(ctx, member: discord.Member):
    ids = whitelist_db.setdefault(str(ctx.guild.id), [])
    if str(member.id) not in ids:
        ids.append(str(member.id))
    save_json(WHITELIST_FILE, whitelist_db)
    await ctx.reply(f"Added {member.mention} to the trusted-user list.")


@bot.command()
@commands.has_permissions(administrator=True)
async def unwhitelist(ctx, member: discord.Member):
    ids = whitelist_db.setdefault(str(ctx.guild.id), [])
    if str(member.id) in ids:
        ids.remove(str(member.id))
    save_json(WHITELIST_FILE, whitelist_db)
    await ctx.reply(f"Removed {member.mention} from the trusted-user list.")


@bot.command()
@commands.has_permissions(administrator=True)
async def raidlogs(ctx):
    entries = logs_db.get(str(ctx.guild.id), [])[-10:]
    if not entries:
        return await ctx.reply("No saved security logs.")
    lines = [f"{e['time']} — {e['event']}" for e in entries]
    await ctx.reply("**Recent logs**\n" + "\n".join(lines)[-1800:])


@bot.command()
@commands.has_permissions(administrator=True)
async def alertsetup(ctx, channel: discord.TextChannel):
    config.setdefault(str(ctx.guild.id), {})["log_channel"] = channel.id
    save_json(CONFIG_FILE, config)
    await ctx.reply(f"Security alerts will be sent to {channel.mention}.")


@bot.command()
@commands.has_permissions(administrator=True)
async def raidtest(ctx):
    await security_alert(ctx.guild, "TEST: Simulated join-raid alert. No members were affected.")
    await ctx.reply("Test alert recorded. No raid was performed.")

@bot.command()
@commands.has_permissions(administrator=True)
async def nuketest(ctx):
    await security_alert(ctx.guild, "TEST: Simulated channel/role deletion alert. No server changes were made.")
    await ctx.reply("Test nuke alert recorded. No server changes were made.")


# MODERATION
@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason provided"):
    await member.ban(reason=reason)
    await record(ctx.guild, f"{member} banned by {ctx.author}: {reason}")
    await ctx.reply(f"Banned {member}.")


@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="No reason provided"):
    await member.kick(reason=reason)
    await record(ctx.guild, f"{member} kicked by {ctx.author}: {reason}")
    await ctx.reply(f"Kicked {member}.")


@bot.command()
@commands.has_permissions(moderate_members=True)
async def timeout(ctx, member: discord.Member, minutes: int, *, reason="No reason provided"):
    minutes = max(1, min(minutes, 10080))
    await member.timeout(discord.utils.utcnow() + timedelta(minutes=minutes), reason=reason)
    await ctx.reply(f"Timed out {member} for {minutes} minutes.")

@bot.command()
@commands.has_permissions(moderate_members=True)
async def untimeout(ctx, member: discord.Member):
    await member.timeout(None)
    await ctx.reply(f"Removed timeout for {member}.")


@bot.command()
@commands.has_permissions(manage_messages=True)
async def purge(ctx, amount: int):
    amount = max(1, min(amount, 100))
    deleted = await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"Deleted {len(deleted)-1} messages.", delete_after=5)


@bot.command()
@commands.has_permissions(manage_channels=True)
async def slowmode(ctx, seconds: int):
    seconds = max(0, min(seconds, 21600))
    await ctx.channel.edit(slowmode_delay=seconds)
    await ctx.reply(f"Slowmode set to {seconds} seconds.")


@bot.command()
@commands.has_permissions(ban_members=True)
async def unban(ctx, user_id: int):
    user = await bot.fetch_user(user_id)
    await ctx.guild.unban(user)
    await ctx.reply(f"Unbanned {user}.")


# SERVER INFORMATION
@bot.command()
async def serverinfo(ctx):
    g = ctx.guild
    embed = discord.Embed(title=g.name, color=discord.Color.blurple())
    embed.add_field(name="Members", value=g.member_count)
    embed.add_field(name="Channels", value=len(g.channels))
    embed.add_field(name="Roles", value=len(g.roles))
    embed.add_field(name="Created", value=discord.utils.format_dt(g.created_at, "D"))
    if g.icon:
        embed.set_thumbnail(url=g.icon.url)
    await ctx.reply(embed=embed)


@bot.command()
async def userinfo(ctx, member: discord.Member = None):
    member = member or ctx.author
    await ctx.reply(
        f"**{member}**\nID: `{member.id}`\n"
        f"Joined: {discord.utils.format_dt(member.joined_at, 'F') if member.joined_at else 'Unknown'}\n"
        f"Created: {discord.utils.format_dt(member.created_at, 'F')}"
    )


@bot.command()
async def roleinfo(ctx, *, role: discord.Role):
    await ctx.reply(f"**{role.name}** | ID: `{role.id}` | Members: {len(role.members)}")


@bot.command()
async def channelinfo(ctx, channel: discord.TextChannel = None):
    channel = channel or ctx.channel
    await ctx.reply(f"**{channel.name}** | ID: `{channel.id}` | Category: {channel.category}")


@bot.command()
async def servericon(ctx):
    if ctx.guild.icon:
        await ctx.reply(ctx.guild.icon.url)
    else:
        await ctx.reply("This server has no icon.")


@bot.command()
async def membercount(ctx):
    await ctx.reply(f"Members: **{ctx.guild.member_count}**")


# UTILITY
@bot.command()
async def ping(ctx):
    await ctx.reply(f"Pong! `{round(bot.latency * 1000)} ms`")


@bot.command()
async def uptime(ctx):
    seconds = int(time.time() - started_at)
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    await ctx.reply(f"Uptime: {hours}h {minutes}m {secs}s") 

@bot.command()
async def botinfo(ctx):
    await ctx.reply(f"**{bot.user}** | Python discord.py bot | {len(bot.guilds)} servers")


@bot.command()
async def avatar(ctx, member: discord.Member = None):
    member = member or ctx.author
    await ctx.reply(member.display_avatar.url)


@bot.command()
@commands.has_permissions(manage_messages=True)
async def poll(ctx, *, question):
    msg = await ctx.send(f"📊 **Poll:** {question}")
    await msg.add_reaction("👍")
    await msg.add_reaction("👎")

# LOGGING / BACKUP
@bot.command()
@commands.has_permissions(administrator=True)
async def logsetup(ctx, channel: discord.TextChannel):
    config.setdefault(str(ctx.guild.id), {})["log_channel"] = channel.id
    save_json(CONFIG_FILE, config)
    await ctx.reply(f"Log channel set to {channel.mention}.")


@bot.command()
@commands.has_permissions(administrator=True)
async def modlogs(ctx):
    await raidlogs(ctx)


@bot.command()
@commands.has_permissions(administrator=True)
async def joinlogs(ctx):
    entries = [e for e in logs_db.get(str(ctx.guild.id), []) if "joined" in e["event"] or "left" in e["event"]]
    lines = [f"{e['time']} — {e['event']}" for e in entries[-10:]]
    await ctx.reply("\n".join(lines)[-1800:] if lines else "No join/leave logs.")


@bot.command()
@commands.has_permissions(administrator=True)
async def actionlogs(ctx):
    await raidlogs(ctx)


@bot.command()
@commands.has_permissions(administrator=True)
async def exportlogs(ctx):
    entries = logs_db.get(str(ctx.guild.id), [])
    path = os.path.join(DATA_DIR, f"logs_{ctx.guild.id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)
    await ctx.reply(file=discord.File(path))


@bot.command()
@commands.has_permissions(administrator=True)
async def backup(ctx):
    g = ctx.guild
    data = {
        "guild_id": g.id,
        "guild_name": g.name,
        "created_at": g.created_at.isoformat(),
        "roles": [
            {"name": r.name, "permissions": r.permissions.value, "color": r.color.value,
             "hoist": r.hoist, "mentionable": r.mentionable}
            for r in g.roles if not r.is_default()
        ],
        "categories": [c.name for c in g.categories],
        "text_channels": [
            {"name": c.name, "topic": c.topic, "slowmode_delay": c.slowmode_delay,
             "category": c.category.name if c.category else None}
            for c in g.text_channels
        ],
        "voice_channels": [
            {"name": c.name, "bitrate": c.bitrate,
             "category": c.category.name if c.category else None}
            for c in g.voice_channels
        ]
    }
    path = os.path.join(DATA_DIR, f"backup_{g.id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    await ctx.reply("Server structure backup created (JSON only; no changes made).",
                    file=discord.File(path))

bot.run(token)
