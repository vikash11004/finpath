"""FinPath's local web application. Start with python app.py."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import sqlite3
import webbrowser
from urllib.parse import urlsplit
from uuid import UUID

from llm_service import answer
from rag_pipeline import BANK_BY_NAME, public_catalog

BASE = Path(__file__).resolve().parent
DB = Path(os.getenv("FINPATH_DB", BASE / "var" / "workspace.sqlite3"))
CATALOG = public_catalog()
ASSETS = {"/": "index.html", "/ui.js": "ui.js", "/style.css": "style.css", "/bank-glass.webp": "bank-glass.webp", "/mark.svg":"mark.svg"}

def connect():
    conn = sqlite3.connect(DB, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    DB.parent.mkdir(parents=True,exist_ok=True)
    with closing(connect()) as conn:
        conn.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS chats (
          id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, bank TEXT NOT NULL,
          updated TEXT NOT NULL, turns TEXT NOT NULL, revision INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS chat_owner_updated ON chats(owner, updated DESC);
        """)
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(chats)")}
        if "archived" not in columns:
            conn.execute("ALTER TABLE chats ADD COLUMN archived INTEGER NOT NULL DEFAULT 0")
            conn.commit()

class Problem(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message

def uuid_value(value):
    try:
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise Problem(400,"Invalid conversation or request identifier.") from None

def get_chat(conn, chat_id, owner):
    row = conn.execute("SELECT * FROM chats WHERE id=? AND owner=?", (chat_id,owner)).fetchone()
    if row is None:
        return None
    return {k:json.loads(row[k]) if k=="turns" else row[k] for k in ("id","title","bank","updated","revision","archived","turns")}

def manage_chat(owner, data):
    cid = uuid_value(data.get("id"))
    title, archived = data.get("title"), data.get("archived")
    if not isinstance(title,str) or not 1 <= len(title.strip()) <= 100 or type(archived) is not bool:
        raise Problem(400,"Enter a title of 1 to 100 characters.")
    with closing(connect()) as conn, conn:
        cur = conn.execute("UPDATE chats SET title=?, archived=? WHERE id=? AND owner=?",
                           (title.strip(),int(archived),cid,owner))
        if not cur.rowcount:
            raise Problem(404,"Conversation not found in this workspace.")
        return get_chat(conn,cid,owner)

def send_turn(owner, data):
    cid, rid = uuid_value(data.get("id")), uuid_value(data.get("request"))
    question, bank, revision = data.get("question"), data.get("bank",""), data.get("revision",0)
    if not isinstance(question,str) or not 1<=len(question.strip())<=3000:
        raise Problem(400,"Enter a question of 1 to 3,000 characters.")
    if not isinstance(bank,str) or (bank and bank not in BANK_BY_NAME) or type(revision) is not int:
        raise Problem(400,"Invalid bank or conversation version.")
    question = question.strip()
    with closing(connect()) as conn:
        chat = get_chat(conn,cid,owner)
    turns = chat["turns"] if chat else []
    if any(t["request"]==rid for t in turns):
        return chat
    if revision != len(turns):
        raise Problem(409,"This conversation changed in another tab. Review it and send your question again.")
    reply = answer(question,turns,bank)
    updated = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    turns.append(dict(question=question, request=rid, **reply))
    title = chat["title"] if chat else question[:72]
    active_bank = reply["banks"][0] if len(reply["banks"])==1 else ""
    with closing(connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        latest = get_chat(conn,cid,owner)
        if latest and any(t["request"]==rid for t in latest["turns"]):
            return latest
        if (latest["revision"] if latest else 0) != revision:
            raise Problem(409,"A newer message has arrived. Review the conversation and retry.")
        if latest:
            conn.execute("UPDATE chats SET bank=?,updated=?,turns=?,revision=? WHERE id=? AND owner=?",
                         (active_bank,updated,json.dumps(turns),len(turns),cid,owner))
        else:
            try:
                conn.execute("INSERT INTO chats (id,owner,title,bank,updated,turns,revision) VALUES (?,?,?,?,?,?,?)",
                             (cid,owner,title,active_bank,updated,json.dumps(turns),len(turns)))
            except sqlite3.IntegrityError:
                raise Problem(409,"Start a new conversation and try again.") from None
        return get_chat(conn,cid,owner)

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,kind="application/json; charset=utf-8"):
        payload = body if isinstance(body,bytes) else json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if getattr(self,"fresh_cookie",None):
            self.send_header("Set-Cookie",f"finpath_workspace={self.fresh_cookie}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000")
        self.end_headers()
        self.wfile.write(payload)

    def owner(self):
        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie",""))
        token = cookie.get("finpath_workspace")
        if token and re.fullmatch(r"[A-Za-z0-9_-]{43}",token.value):
            return token.value
        self.fresh_cookie = secrets.token_urlsafe(32)
        return self.fresh_cookie

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ASSETS:
            f = BASE / "web" / ASSETS[path]
            self.reply(200,f.read_bytes(),mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        elif path=="/api/catalog":
            self.reply(200,CATALOG)
        elif path=="/api/chats":
            with closing(connect()) as conn:
                rows = conn.execute("SELECT id,title,bank,updated,revision,archived FROM chats WHERE owner=? ORDER BY updated DESC",(self.owner(),))
                self.reply(200,[dict(row) for row in rows])
        elif re.fullmatch(r"/api/chats/[a-f0-9-]{36}",path):
            with closing(connect()) as conn:
                chat = get_chat(conn,path.split("/")[-1],self.owner())
            self.reply(200,chat) if chat else self.reply(404,{"error":"Conversation not found in this workspace."})
        else:
            self.reply(404,{"error":"Page not found."})

    def do_POST(self):
        if self.path not in ("/api/turn","/api/chat-settings"):
            self.reply(404,{"error":"Route not found."})
            return
        try:
            origin = self.headers.get("Origin")
            if origin and urlsplit(origin).netloc != self.headers.get("Host"):
                raise Problem(403,"Open FinPath in the same browser tab.")
            length = int(self.headers.get("Content-Length","0"))
            if not 0<length<=32768 or self.headers.get_content_type()!="application/json":
                raise Problem(400,"Invalid message.")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data,dict):
                raise Problem(400,"Invalid message.")
            handle = send_turn if self.path=="/api/turn" else manage_chat
            self.reply(200,handle(self.owner(),data))
        except Problem as exc:
            self.reply(exc.status,{"error":exc.message})
        except (ValueError,UnicodeError):
            self.reply(400,{"error":"Invalid message format."})
        except sqlite3.Error:
            self.reply(503,{"error":"Could not save the conversation. Please retry."})

    def log_message(self,format,*args):
        # Local use: keep chat IDs and private prompts out of access logs.
        pass

def main():
    parser = argparse.ArgumentParser(description="FinPath local banking workspace")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--open",action="store_true",help="Open the dashboard in your browser")
    args = parser.parse_args()
    init_db()
    try:
        server = ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    except OSError:
        if not args.open:
            raise
        server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
    with server:
        address = f"http://127.0.0.1:{server.server_port}"
        print(f"FinPath is available at {address}",flush=True)
        if args.open:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__=="__main__":
    main()
