#!/usr/bin/env python3
"""Natural German narration with Microsoft's neural voices (edge-tts), through the session proxy.

Usage:  python3 tools/tts.py VOICE "Text" OUT.mp3 [--rate -5%] [--pitch +0Hz]
Voices: de-DE-KatjaNeural, de-DE-ConradNeural, de-DE-SeraphinaMultilingualNeural,
        de-DE-FlorianMultilingualNeural, de-DE-AmalaNeural, de-DE-KillianNeural, ...
"""
import asyncio, os, ssl, sys
import aiohttp, edge_tts

CA = "/root/.ccr/ca-bundle.crt"

async def speak(voice, text, out, rate="+0%", pitch="+0Hz"):
    ctx = ssl.create_default_context(cafile=CA) if os.path.exists(CA) else ssl.create_default_context()
    conn = aiohttp.TCPConnector(ssl=ctx)
    c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, connector=conn,
                             proxy=os.environ.get("HTTPS_PROXY"))
    await c.save(out)

def say(voice, text, out, rate="+0%", pitch="+0Hz"):
    asyncio.run(speak(voice, text, out, rate, pitch))

if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    say(a[0], a[1], a[2], opt("--rate", "+0%"), opt("--pitch", "+0Hz"))
