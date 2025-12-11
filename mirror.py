# mirror.py

import asyncio
import re
import json
import base64

UPLOAD_TOKEN = "2EV61HM4ZXYKS6RV"
B64_PREFIX = "aHR0cDovL2ZzMTYubWVnYWRiLnh5ejo4MDgwL2Q"
MAX_SIZE = 15 * 1024 * 1024 * 1024
busy = False


def b64_decode(s):
    try:
        return base64.urlsafe_b64decode(s.encode()).decode()
    except:
        return None


async def get_file_size(url):
    p = await asyncio.create_subprocess_exec(
        "curl", "-I", "-s", url,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT
    )
    out = (await p.stdout.read()).decode(errors="ignore")
    m = re.search(r"Content-Length:\s*(\d+)", out, re.I)
    return int(m.group(1)) if m else -1


async def download_with_stats(url, filename, cb):
    cmd = ["aria2c", "-x", "16", "-s", "16",
           "--console-log-level=warn", "--summary-interval=1",
           url, "-o", filename]

    p = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT
    )

    while True:
        line = await p.stdout.readline()
        if not line:
            break
        t = line.decode(errors="ignore").rstrip()
        m = re.search(r"\((\d+%)\).*DL:([0-9\.A-Za-z]+)", t)
        if m:
            await cb(m.group(1), m.group(2))

    await p.wait()
    return p.returncode


async def upload_with_stats(filename):
    url = f"https://w.buzzheavier.com/qa02gnlwfw0p/{filename}"
    cmd = [
        "curl", "--progress-bar",
        "-T", filename,
        "-H", f"Authorization: Bearer {UPLOAD_TOKEN}",
        url,
        "-s"
    ]

    p = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    while True:
        chunk = await p.stderr.read(4096)
        if not chunk:
            break
        print("[curl-stderr]", chunk.decode(errors="ignore").replace("\r", "\n"))

    out = (await p.stdout.read()).decode().strip()
    try:
        return json.loads(out)["data"]["id"]
    except:
        return None

