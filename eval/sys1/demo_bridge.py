#!/usr/bin/env python3
"""Two small helpers of demo_up.sh (standard library only).

  demo_bridge.py serve CA                       host: plain HTTP on 127.0.0.1:8801 -> the service's HTTPS on 127.0.0.1:8800,
                                                so that a browser at the end of the ssh tunnel sees no certificate warning
  demo_bridge.py check URL LOGIN_FILE           laptop: logs in through the tunnel as the demo account (deploy.load.login)

The cookies stay `Secure`: browsers accept those from http://127.0.0.1 (a trustworthy origin). Bytes pass unchanged.
"""
import asyncio
import ssl
import sys
from pathlib import Path

LISTEN, SERVICE = 8801, 8800


async def pump(r, w):
    try:
        while data := await r.read(65536):
            w.write(data)
            await w.drain()
    except OSError:  # ssl.SSLError is one
        pass
    finally:
        w.close()


async def serve(ca: str, listen: int = LISTEN, service: int = SERVICE):
    ctx = ssl.create_default_context(cafile=ca)

    async def one(r, w):
        try:
            sr, sw = await asyncio.open_connection("127.0.0.1", service, ssl=ctx)
        except OSError:  # the web process restarts (--redeploy)
            w.close()
            return
        await asyncio.gather(pump(r, sw), pump(sr, w))
    async with await asyncio.start_server(one, "127.0.0.1", listen) as s:
        await s.serve_forever()


def check(url: str, login_file: Path) -> str:
    import http.cookiejar as cj
    import urllib.request
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    from deploy import load
    c = load.Client(url, None, timeout=20)
    jar = cj.CookieJar(cj.DefaultCookiePolicy(secure_protocols=("http", "https")))  # as a browser on 127.0.0.1
    c.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    f = dict(x.split(": ", 1) for x in login_file.read_text().splitlines())
    return load.login(c, f["帳號"], f["密碼"])["display_name"]


if __name__ == "__main__":
    if sys.argv[1] == "serve":
        asyncio.run(serve(sys.argv[2]))
    else:
        try:
            print("demo: login works through the tunnel:", check(sys.argv[2], Path(sys.argv[3])))
        except Exception as e:  # noqa: BLE001 - no password in the output
            sys.exit(f"demo: no login through the tunnel yet ({type(e).__name__})")
