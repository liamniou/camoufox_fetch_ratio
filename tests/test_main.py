import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

LOGIN = '<form method="post" action="/login"><input name="uid"><input name="pwd" type="password"><input type="submit"></form>'
PROFILE = '<span id="dl">1.5 TB</span><span id="ul">3,072.0 GiB</span>'


class Tracker(BaseHTTPRequestHandler):
    logins = 0

    def do_GET(self):
        if self.path == "/profile" and "session=ok" in self.headers.get("Cookie", ""):
            self.reply(PROFILE)
        else:
            self.reply(LOGIN)

    def do_POST(self):
        form = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        if form == {"uid": ["user"], "pwd": ["secret"]}:
            Tracker.logins += 1
            self.reply("welcome", cookie="session=ok; Path=/")
        else:
            self.reply(LOGIN)

    def reply(self, body, cookie=None):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(f"<!doctype html><body>{body}</body>".encode())

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Tracker)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}"
os.environ.update(MAX_RETRIES="1", SITES_CONFIG=json.dumps([{
    "name": "fake", "username": "user", "password": "secret",
    "main_url": url, "profile_url": f"{url}/profile",
    "dl_selector": "#dl", "ul_selector": "#ul",
}]))

import main  # noqa: E402


class FetchSiteDataTests(unittest.IsolatedAsyncioTestCase):
    async def asyncTearDown(self):
        await main.close_browser()

    async def test_logs_in_reads_both_values_and_reuses_the_session(self):
        for _ in range(2):
            self.assertEqual(await main.fetch_site_data(main.SITES[0]), (1.5 * 1024**4, 3 * 1024**4))
        self.assertEqual(Tracker.logins, 1)


if __name__ == "__main__":
    unittest.main()
