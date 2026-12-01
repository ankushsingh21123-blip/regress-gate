"""Vercel entry point. Read-only public demo: seeded synthetic runs in /tmp."""
import os, sys
os.environ['READ_ONLY'] = '1'
os.environ.setdefault('DB_PATH', '/tmp/regress-gate.sqlite3')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server
server.init()
server.seed()
handler = server.Handler
