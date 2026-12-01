"""Vercel entry point. Read-only public demo: seeded synthetic runs in /tmp."""
import os, sys
from http.server import BaseHTTPRequestHandler
os.environ['READ_ONLY'] = '1'
os.environ.setdefault('DB_PATH', '/tmp/regress-gate.sqlite3')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server
server.init()
server.seed()


class handler(BaseHTTPRequestHandler):
    send = server.Handler.send
    do_GET = server.Handler.do_GET
    do_POST = server.Handler.do_POST
