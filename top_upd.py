import re
from datetime import datetime
import discord

async def generate_top_updates(bot, guild):
    channel = discord.utils.get(guild.text_channels, name="🔃-most-requested")
    if not channel:
        print("[topupd] Channel not found.")
        return ["Couldn't find #🔃-most-requested"]

    pattern = re.compile(
        r"[⭐🌟💫✨]\s+\*\*(\d+)\*\*\s+\|\s+https://discord\.com/channels/\d+/(\d+)/(\d+)"
    )

    buckets = {
        "✨": [],
        "💫": [],
        "🌟": [],
        "⭐": [],
    }

    seen = set()
    scanned = 0
    min_star_level = 0
    log_interval = 50
    start_time = datetime.now()

    def insert_bucket(bucket_list, item):
        star_count, created_at, content = item
        for s, c, _ in bucket_list:
            if s == star_count and c == created_at:
                return
        bucket_list.append(item)
        bucket_list.sort(key=lambda m: (-m[0], -m[1].timestamp()))

    print("[topupd] Starting full scan of 🔃-most-requested...")

    async for msg in channel.history(limit=None, oldest_first=False):
        scanned += 1
        if scanned % log_interval == 0:
            elapsed = (datetime.now() - start_time).total_seconds()
            total_collected = sum(len(b) for b in buckets.values())
            print(f"[topupd] Scanned {scanned} messages in {elapsed:.1f}s - {total_collected} collected")

        match = pattern.search(msg.content)
        if not match:
            continue

        star_count = int(match.group(1))
        chan_id = int(match.group(2))
        msg_id = int(match.group(3))

        if min_star_level == 30 and star_count < 30:
            continue
        if min_star_level == 20 and star_count < 20:
            continue
        if min_star_level == 10 and star_count < 10:
            continue

        if star_count >= 30:
            key = "✨"
        elif star_count >= 20:
            key = "💫"
        elif star_count >= 10:
            key = "🌟"
        else:
            key = "⭐"

        try:
            linked_channel = await bot.fetch_channel(chan_id)
            linked_msg = await linked_channel.fetch_message(msg_id)
            content = " ".join(linked_msg.content.strip().splitlines())
        except Exception as e:
            print(f"[topupd] Failed to fetch linked message: {e}")
            continue

        norm_key = (star_count, content.strip().lower())
        if norm_key in seen:
            continue
        seen.add(norm_key)
        insert_bucket(buckets[key], (star_count, msg.created_at, content))

        if len(buckets["✨"]) >= 15:
            min_star_level = 30
        elif len(buckets["✨"]) + len(buckets["💫"]) >= 15:
            min_star_level = 20
        elif len(buckets["✨"]) + len(buckets["💫"]) + len(buckets["🌟"]) >= 15:
            min_star_level = 10

    all_results = buckets["✨"] + buckets["💫"] + buckets["🌟"] + buckets["⭐"]
    all_results.sort(key=lambda m: (-m[0], -m[1].timestamp()))
    top_results = all_results[:15]

    print(f"[topupd] Done. Scanned {scanned}, found {len(all_results)} updates.")

    if not top_results:
        return ["No starred updates found."]

    lines = ["**Top Updates:**"]
    for i, (stars, _, content) in enumerate(top_results, start=1):
        snippet = content[:100] + ("..." if len(content) > 100 else "")
        lines.append(f"{i:>2}. ⭐ {stars:>3} : `{snippet}`")

    return lines
