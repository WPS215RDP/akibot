import discord
from discord.ext import commands
import asyncio

def setup_duplicate_checker(bot: commands.Bot):

    @bot.event
    async def on_message(message: discord.Message):
        if message.author.bot:
            return

        if message.channel.name != "🎮-request-games":
            await bot.process_commands(message)  # Still allow commands
            return

        print("[LOG] Scanning for duplicates")

        normalized_content = message.content.strip().lower()
        count = 0

        async for old_message in message.channel.history(limit=1000, oldest_first=False):
            if old_message.id == message.id:
                continue
            if old_message.created_at > message.created_at:
                continue
            count += 1

            if old_message.content.strip().lower() == normalized_content:
                print(f"[LOG] Duplicate found at: {old_message.jump_url}")

                # Ping user
                ping_msg = await message.channel.send(f"{message.author.mention}, your message was a duplicate:")

                # Send embed
                embed = discord.Embed(
                    title="Duplicate Request Detected",
                    description=f"An identical request was already posted.\n[Jump to original]({old_message.jump_url})",
                    color=discord.Color.orange()
                )
                embed.set_footer(
                    text=f"Original by {old_message.author.display_name}",
                    icon_url=old_message.author.display_avatar.url
                )
                embed_msg = await message.channel.send(embed=embed)
    
                # Delete user's duplicate message
                try:
                    await message.delete()
                    print("[LOG] Deleted duplicate user message.")
                except discord.Forbidden:
                    print("[ERROR] Cannot delete user's message (missing permissions).")
                except discord.NotFound:
                    print("[LOG] Message already deleted by someone else.")

                # Delete bot messages after 30s
                await asyncio.sleep(30)
                for msg in [ping_msg, embed_msg]:
                    try:
                        await msg.delete()
                    except:
                        pass

                return  # ⛔ Do NOT process commands if it's a duplicate

        print(f"[LOG] No duplicates found in last {count} messages.")
        await bot.process_commands(message)  # ✅ Allow commands to work
