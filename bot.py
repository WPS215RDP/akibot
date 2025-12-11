
from datetime import datetime
import shlex
import asyncio
import discord
import os
import base64
import re
from discord.ext import commands

from mirror import (
    busy, MAX_SIZE,
    b64_decode, get_file_size,
    download_with_stats, upload_with_stats
)


from clean_helper import normalize, query_to_pattern

from duplicate_checker import setup_duplicate_checker

from top_req import generate_top_requests
from top_upd import generate_top_updates

TOKEN = ""

ALLOWED_USERS = [818021437666230364] 

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.messages = True

bot = commands.Bot(command_prefix="!", intents=intents)

def is_allowed_user():
    return commands.check(lambda ctx: ctx.author.id in ALLOWED_USERS)

@bot.event
async def on_ready():
    print(f"Bot connected as {bot.user}")
    #if not post_top_requests.is_running():
        #post_top_requests.start()
    #bot.loop.create_task(auto_post_updates())

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        await ctx.send("not allowed :(")

    
@bot.command(name="hello")
async def say_hello(ctx):
    await ctx.send("meow!")    

@bot.command(name="topreq")
@is_allowed_user()
async def manual_topreq(ctx):
    results = await generate_top_requests(bot, ctx.guild)
    embed = discord.Embed(title="Top Requests", color=discord.Color.green())
    embed.description = "\n".join(results)
    await ctx.send(embed=embed)

@bot.command(name="topupd")
@is_allowed_user()
async def manual_topupd(ctx):
    updates = await generate_top_updates(bot, ctx.guild)
    embed = discord.Embed(title="Top Updates (24h)", color=discord.Color.orange())
    embed.description = "\n".join(updates)
    await ctx.send(embed=embed)

@bot.command(name="cleanreq")
@is_allowed_user()
async def clean_requests(ctx, *, args: str):
    try:
        queries = shlex.split(args)
    except ValueError:
        await ctx.send("Format: `!cleanreq \"string one\" \"string two\"`")
        return

    if not queries:
        await ctx.send("Need at least one arg")
        return

    patterns = [query_to_pattern(q) for q in queries]

    target_channel = discord.utils.get(ctx.guild.text_channels, name="🎮-request-games")
    if not target_channel:
        await ctx.send("Couldn't find channel.")
        return

    deleted = 0
    scanned = 0
    log_interval = 50
    start_time = datetime.now()

    print("[clean] Starting full scan for deletion...")

    async for msg in target_channel.history(limit=None, oldest_first=False):
        scanned += 1

        if scanned % log_interval == 0:
            elapsed = (datetime.now() - start_time).total_seconds()
            print(f"[clean] Scanned {scanned} messages in {elapsed:.1f}s - Deleted {deleted}")

        content = normalize(msg.content)
        if any(p(content) for p in patterns):
            try:
                await msg.delete()
                deleted += 1
                await asyncio.sleep(0.3)
            except discord.Forbidden:
                await ctx.send("Don't have permission to delete messages.")
                return
            except Exception as e:
                print(f"[clean] Error deleting message: {e}")

    print(f"[clean] Done. Scanned {scanned}, deleted {deleted}")
    await ctx.send(f"Deleted {deleted} message(s) matching your queries." if deleted else "No messages matched")

@bot.command(name="cleanupd")
@is_allowed_user()
async def clean_updates(ctx, *, args: str):
    try:
        queries = shlex.split(args)
    except ValueError:
        await ctx.send("Format: `!clean \"string one\" \"string two\"`")
        return

    if not queries:
        await ctx.send("Need at least one arg")
        return

    patterns = [query_to_pattern(q) for q in queries]

    target_channel = discord.utils.get(ctx.guild.text_channels, name="🔃-request-updates")
    if not target_channel:
        await ctx.send("Couldn't find channel.")
        return

    deleted = 0
    scanned = 0
    log_interval = 50
    start_time = datetime.now()

    print("[clean] Starting full scan for deletion...")

    async for msg in target_channel.history(limit=None, oldest_first=False):
        scanned += 1

        if scanned % log_interval == 0:
            elapsed = (datetime.now() - start_time).total_seconds()
            print(f"[clean] Scanned {scanned} messages in {elapsed:.1f}s - Deleted {deleted}")

        content = normalize(msg.content)
        if any(p(content) for p in patterns):
            try:
                await msg.delete()
                deleted += 1
                await asyncio.sleep(0.3)
            except discord.Forbidden:
                await ctx.send("Don't have permission to delete messages.")
                return
            except Exception as e:
                print(f"[clean] Error deleting message: {e}")

    print(f"[clean] Done. Scanned {scanned}, deleted {deleted}")
    await ctx.send(f"Deleted {deleted} message(s) matching your queries." if deleted else "No messages matched")

@bot.command(name="m")
async def mirror_command(ctx, encoded: str):
    global busy

    if busy:
        await ctx.reply("Aki is busy, try later.")
        return

    # decode url
    url = b64_decode(encoded)
    if not url:
        await ctx.reply("b64 decode failed.")
        return
    
    #verify
    if not re.match(r"^http://fs\d+\.megadb\.xyz:8080/d/", url):
        await ctx.reply("Invalid. Only megadb links allowed.")
        return

    filename = url.split("/")[-1]

    busy = True
    embed = discord.Embed(title="Status", description="Verifying")
    status_msg = await ctx.reply(embed=embed)

    size = await get_file_size(url)
    if size < 0:
        busy = False
        await status_msg.edit(embed=discord.Embed(title="Status", description="Couldn't get size"))
        return
    if size > MAX_SIZE:
        busy = False
        await status_msg.edit(embed=discord.Embed(title="Status", description="< 15GB only allowed."))
        return

    async def upd(p, s):
        embed.description = f"Downloading\nProgress: {p}\nSpeed: {s}"
        await status_msg.edit(embed=embed)

    rc = await download_with_stats(url, filename, upd)
    if rc != 0:
        busy = False
        await status_msg.edit(embed=discord.Embed(title="Status", description="Download failed"))
        return

    await status_msg.edit(embed=discord.Embed(title="Status", description="Uploading"))
    fid = await upload_with_stats(filename)

    try: os.remove(filename)
    except: pass

    if not fid:
        busy = False
        await status_msg.edit(embed=discord.Embed(title="Status", description="Upload failed"))
        return

    link = f"https://buzzheavier.com/{fid}"
    encoded_link = base64.urlsafe_b64encode(link.encode()).decode()

    await ctx.reply(f"{filename} : {encoded_link}")
    await status_msg.edit(embed=discord.Embed(title="Status", description="Done"))

    busy = False


setup_duplicate_checker(bot)
    
bot.run(TOKEN)