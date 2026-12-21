#!/usr/bin/env python3
"""
phonechatXI bridge v1.1.3

Tails feed-<Character>.log files written by the phonechat addon, keeps recent
history in memory, serves the phone page on your home network, and passes
replies and server commands from the phone back to the addon.

    python3 bridge.py [--dir /home/deck/phonechat] [--port 8765] [--host 0.0.0.0] [--open]

The addon copies this folder into its shared folder (<shared>/bridge) and starts it from
there, so the shared folder is normally just the folder above this one.
Needs Python 3.7 or newer (Steam's game container ships 3.7).

Rules this file enforces (see the spec):
  * Nothing is sent unless the phone asked for that one message. The bridge never
    makes up a message on its own: no auto replies, triggers, timers or repeats.
  * Chat goes only to LS1, LS2, party, tells, say and shout. Commands are the
    CatsEye ! server commands and the stock emotes listed in commands.json.
    Everything else is refused. With the server set to "other" (/pchat server other),
    ! commands are refused too: only chat and emotes go out.
  * Only tells can be saved to disk, and only when saving is turned on.

Needs only the Python standard library.
"""

import argparse
import atexit
import glob
import html
import ipaddress
import json
import os
import re
import secrets
import shutil
import signal
import socket
import sys
import threading
import unicodedata
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

VERSION = "1.1.3"
HERE = os.path.dirname(os.path.abspath(__file__))

def build_id():
    try:
        with open(os.path.join(HERE, "manifest.txt"), encoding="utf-8") as f:
            line = f.readline().strip()
        return line[8:] if re.fullmatch(r"# build [A-Za-z0-9-]{1,64}", line) else "unknown"
    except OSError:
        return "unknown"


# Max messages kept in memory per channel, so shout/yell spam can't push out LS or tells.
CAPS = {
    "ls1": 500, "ls2": 500, "party": 500, "tell": 600,
    "unity": 300, "say": 300, "shout": 300, "yell": 300, "emote": 200,
    "venture": 200, "server": 100, "system": 150, "zone": 100, "echo": 50,
    "_ack": 300, "_game": 5, "finder": 300, "bazaar": 100, "sale": 100, "motd": 10,
}
SCROLLBACK = (1, 2, 4)          # Settings > Scrollback multiplies the chat caps above
DEFAULT_CAP = 200

FEED_ROTATE_BYTES = 5 * 1024 * 1024
POLL_SECONDS = 0.5
STATUS_SECONDS = 3
GAME_QUIET_SECONDS = 10         # no "game still here" note from the addon this long = the game may be gone
AUTO_CLOSE_SECONDS = 90         # ...and after that much longer, the bridge closes itself
TEASER_HOLD_SECONDS = 3.0

SEND_GAP_SECONDS = 1.0          # one line into the game per second at most
SEND_QUEUE_MAX = 8              # lines waiting; more than this is refused
CONFIRM_SECONDS = 8.0          # no echo from the game after this = "unconfirmed"
FAIL_LINK_SECONDS = 5.0        # a mode 123 line this soon after a send = that send failed
LINE_BYTES = 130                # FFXI's chat line limit; counted on the whole typed line, prefix included
LIVE_SECONDS = 300              # a character with chat in this window counts as logged in (older addons only)
BEAT_FRESH_SECONDS = 8          # a character whose own heartbeat file is this fresh is running phonechat
TELLS_KEEP = 50                 # saved lines per person

TARGETS = {"ls1": "/l", "ls2": "/l2", "party": "/p", "tell": "/t", "say": "/s", "shout": "/sh"}
NAME_RE = re.compile(r"^[A-Za-z]{3,15}$")
ARGS_RE = re.compile(r"^[A-Za-z0-9 _\-]{0,40}$")
# Chat lines that may start with / or !: a wave and three reactions. None can name a command.
REACTIONS = ("/", "!", "!!", "!?")
CALL_RE = re.compile(r"<\s*call\s*(\d{1,2})\s*>", re.I)
# Sub-target tokens make the game open target selection. Never sent from the phone.
SUBTARGET_RE = re.compile(r"<\s*(?:st|stpc|stnpc|stpt|stal|lastst)\s*>", re.I)
ZONE_RE = re.compile(r"^\s*(.+?)\s*\(([A-Z]-\d+)\)\s*$")
YELL_RE = re.compile(r"^(.+?)\[(.*)\]$")

CURLY = {"‘": "'", "’": "'", "“": '"', "”": '"', "…": "...",
         "–": "-", "—": "-", " ": " "}


def parse_zones(body):
    """'Fort Karugo-Narugo [S] (G-5) / Grauberg [S] (J-9)' -> [{zone, grid}, ...] or None."""
    parts = [p for p in body.split(" / ") if p.strip()]
    zones = []
    for p in parts:
        m = ZONE_RE.match(p)
        if not m:
            return None
        zones.append({"zone": m.group(1), "grid": m.group(2)})
    return zones or None


def norm(s):
    return " ".join((s or "").split()).lower()


# --------------------------------------------------------------------------------------------
# History
# --------------------------------------------------------------------------------------------

class Store:
    """In-memory history with per-channel caps and a condition variable for live streaming."""

    def __init__(self):
        self.cond = threading.Condition()
        self.next_id = 1
        self.by_ch = {}
        self.boot = int(time.time() * 1000)
        self.mult = 1

    def add(self, msg):
        with self.cond:
            msg["id"] = self.next_id
            self.next_id += 1
            dq = self.by_ch.setdefault(msg["ch"], deque())
            dq.append(msg)
            cap = CAPS.get(msg["ch"], DEFAULT_CAP) * self.mult
            while len(dq) > cap:
                dq.popleft()
            self.cond.notify_all()
        return msg

    def _since(self, last_id):
        items = [m for dq in self.by_ch.values() for m in dq if m["id"] > last_id]
        items.sort(key=lambda m: m["id"])
        return items

    def reset(self, keep=None):
        """Forget history (optionally keep some messages) and tell clients to start over."""
        with self.cond:
            for ch, dq in self.by_ch.items():
                self.by_ch[ch] = deque(m for m in dq if keep and keep(m))
            self.boot = max(int(time.time() * 1000), self.boot + 1)
            self.cond.notify_all()


store = Store()


# --------------------------------------------------------------------------------------------
# Saved tells (opt-in)
# --------------------------------------------------------------------------------------------

class Tells:
    def __init__(self, folder, cfg, save_cfg):
        self.root = os.path.join(folder, "tells")
        self.cfg = cfg
        self.save_cfg = save_cfg
        self.lock = threading.Lock()

    @property
    def enabled(self):
        return bool(self.cfg.get("save_tells", False))

    def set_enabled(self, on):
        self.cfg["save_tells"] = bool(on)
        self.save_cfg()

    def _path(self, char, peer):
        return os.path.join(self.root, char, peer + ".jsonl")

    def record(self, msg):
        if not self.enabled or msg.get("ch") != "tell" or msg.get("saved"):
            return
        peer = msg.get("name") or ""
        char = msg.get("char") or ""
        if not NAME_RE.fullmatch(peer) or not re.fullmatch(r"[A-Za-z0-9_\-]+", char):
            return
        row = {k: msg[k] for k in ("ts", "dir", "name", "body")}
        path = self._path(char, peer)
        with self.lock:
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                lines = []
                if os.path.exists(path):
                    with open(path, "r", encoding="utf-8") as f:
                        lines = f.read().splitlines()
                lines.append(json.dumps(row, ensure_ascii=False))
                lines = lines[-TELLS_KEEP:]
                tmp = path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
                os.replace(tmp, path)
            except OSError as exc:
                print("could not save tell:", exc, file=sys.stderr)

    def load(self, only_char=None):
        """Put saved tells back into memory (marked saved) so the Tells tab has history."""
        if not os.path.isdir(self.root):
            return
        rows = []
        for path in glob.glob(os.path.join(self.root, "*", "*.jsonl")):
            char = os.path.basename(os.path.dirname(path))
            if only_char and char != only_char:
                continue
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        try:
                            r = json.loads(line)
                        except ValueError:
                            continue
                        rows.append({"ts": int(r.get("ts", 0)), "char": char, "ch": "tell",
                                     "dir": r.get("dir", "in"), "name": r.get("name", ""),
                                     "body": r.get("body", ""), "saved": True})
            except OSError:
                pass
        rows.sort(key=lambda m: m["ts"])
        for r in rows:
            store.add(r)

    def clear(self):
        with self.lock:
            shutil.rmtree(self.root, ignore_errors=True)
        store.reset(keep=lambda m: not m.get("saved"))


# --------------------------------------------------------------------------------------------
# Sending (phone -> outbox -> addon)
# --------------------------------------------------------------------------------------------

class SendError(Exception):
    pass


def clean_text(text):
    text = "".join(CURLY.get(c, c) for c in (text or ""))
    text = re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", text)     # control characters and newlines
    out = []
    for c in text:
        if "\ue000" <= c <= "\uf8ff":
            continue    # private use: cp932 turns some of these into raw 0xFD-0xFF bytes (0xFD = auto-translate)
        try:
            c.encode("cp932")
        except UnicodeEncodeError:
            continue                                        # emoji and anything the game can't show
        out.append(c)
    return " ".join("".join(out).split())


SERVERS = ("catseye", "other")


def read_server(folder):
    """Which server the addon is set to (/pchat server), from its addon-settings.txt. Defaults to CatsEyeXI."""
    try:
        with open(os.path.join(folder, "addon-settings.txt"), "r", encoding="utf-8", errors="replace") as f:
            m = re.search(r"^server\s*=\s*(\w+)\s*$", f.read(), re.M)
    except OSError:
        return "catseye"
    return m.group(1) if m and m.group(1) in SERVERS else "catseye"


class Commands:
    server = "catseye"     # "other" turns the ! server commands off (list, labels and sending)

    def __init__(self, path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.info = dict(data.get("info", {}))
        self.action = dict(data.get("action", {}))
        self.emotes = set(data.get("emotes", []))
        self.jobs = set(j.upper() for j in data.get("jobs", []))
        self.modes_asof = str(data.get("_modes_asof", ""))
        # Which game modes a command works in, for commands that aren't in every mode. Label and filter only.
        MODES = ("ace", "cw", "wew")
        self.modes = {}
        for n, ms in data.get("modes", {}).items():
            keep = [m for m in MODES if isinstance(ms, list) and m in ms]
            if (n in self.info or n in self.action) and 0 < len(keep) < len(MODES):   # all three = no label
                self.modes[n] = keep

    def public(self):
        cats = self.server == "catseye"
        return {"server": self.server, "info": self.info if cats else {}, "action": self.action if cats else {},
                "modes": self.modes if cats else {}, "modes_asof": self.modes_asof if cats else "",
                "emotes": sorted(self.emotes), "jobs": sorted(self.jobs)}

    def emote(self, text):
        """'/wave', '/wave motion', '/wave text', '/sitchair 2', '/jobemote war' -> line, or None."""
        m = re.match(r"^/([a-z][a-z0-9]*)(?:\s+([a-z0-9]+))?$", text.lower())
        if not m:
            return None
        name, opt = m.group(1), m.group(2) or ""
        if name == "jobemote":
            return "/jobemote " + opt if opt.upper() in self.jobs else None
        if name not in self.emotes:
            return None
        if opt in ("", "motion", "text") or (name == "sitchair" and opt in ("1", "2", "3", "4")):
            return "/" + name + ((" " + opt) if opt else "")
        return None

    def check(self, text, confirmed):
        """Return the game command for an allowed command, or raise SendError."""
        text = clean_text(text)
        if not text:
            raise SendError("Empty command.")
        line = self.emote(text)
        if line:
            return line, False
        m = re.match(r"^!([A-Za-z]+)(?:\s+(.*))?$", text)
        if not m:
            raise SendError("Blocked: not an allowed command.")
        if self.server != "catseye":
            raise SendError("Server commands are off: phonechatXI is set to Other server (/pchat server).")
        name, args = m.group(1).lower(), (m.group(2) or "").strip()
        if name not in self.info and name not in self.action:
            raise SendError("Blocked: not an allowed command.")
        if not ARGS_RE.fullmatch(args):
            raise SendError("Blocked: arguments can only use letters, numbers, spaces, _ and -.")
        if not confirmed:   # every ! command, typed or tapped, is confirmed on the phone first
            raise SendError("needs_confirm")
        return "/say !" + name + ((" " + args) if args else ""), name in self.action


class Sender(threading.Thread):
    def __init__(self, folder):
        super().__init__(daemon=True)
        self.folder = folder
        self.lock = threading.Lock()
        self.queue = deque()           # lines waiting to go into the outbox
        self.pending = {}              # pid -> info, for chat lines waiting on the game's echo
        self.last_cmd = 0.0            # when the last command went out (for showing replies)
        self.char = None               # character the outbox belongs to
        self.heard = {}                # character -> when their feed last had new lines

    def beating(self, now):
        """Characters running phonechat right now: each addon rewrites game.heartbeat-<name> every 2 seconds."""
        live = []
        for path in glob.glob(os.path.join(self.folder, "game.heartbeat-*")):
            name = os.path.basename(path)[len("game.heartbeat-"):]
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,24}", name):
                continue
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    parts = f.read().split()
                if len(parts) < 2:
                    # Caught mid-rewrite (the addon empties the file, then writes it). Go by when it was
                    # last touched, so a character is never missed and a send let through by mistake.
                    beat, said = os.path.getmtime(path), name
                else:
                    beat, said = int(parts[0]), parts[1]
            except (OSError, ValueError):
                continue
            self.beats_seen = True
            if said == name and abs(now - beat) < BEAT_FRESH_SECONDS:
                live.append(name)
        return sorted(live)

    def check_one_char(self):
        """Refuse to send while more than one character is running phonechat, so a line can never be
        typed by a different character than the one you're reading. Returns the one character that is
        running it, when that's known."""
        now = time.time()
        beats = self.beating(now)
        if getattr(self, "beats_seen", False):
            if len(beats) > 1:
                if beats != getattr(self, "paused_for", None):
                    self.paused_for = beats
                    say("Sending paused: phonechat is running on %s." % " and ".join(beats))
                raise SendError("Sending is paused: phonechat is running on two of your characters. Unload it on one "
                                "(/addon unload phonechat). Sending resumes a few seconds later.")
            self.paused_for = None
            return beats[0] if beats else None
        # An addon from before 1.1.1 writes no per-character heartbeat: go by recent chat, as 1.1.0 did.
        live = sorted(c for c, t in list(self.heard.items()) if now - t < LIVE_SECONDS)
        if len(live) > 1:
            if live != getattr(self, "paused_for", None):
                self.paused_for = live
                say("Sending paused: %s are both logged in." % " and ".join(live))
            raise SendError("Sending is paused: two of your characters are logged in. It resumes about %d minutes "
                            "after only one has chat." % (LIVE_SECONDS // 60))
        return None

    def outbox(self):
        if not self.char:
            raise SendError("The game is not connected yet (no character seen).")
        only = self.check_one_char()
        # With exactly one character running phonechat, that's who types it, whichever feed was written last.
        return os.path.join(self.folder, "outbox-%s.log" % (only or self.char))

    def enqueue(self, items):
        with self.lock:
            if len(self.queue) + len(items) > SEND_QUEUE_MAX:
                raise SendError("Too many messages waiting. Try again in a few seconds.")
            self.outbox()
            for it in items:
                self.queue.append(it)

    def chat(self, target, peer, text):
        if target not in TARGETS:
            raise SendError("That channel can't be sent to.")
        text = clean_text(text)
        if not text:
            raise SendError("Nothing to send after cleaning the text.")
        # Checked after cleaning, so a hidden character can't sneak a command past this.
        # Checked on a copy with full-width lookalikes folded to ASCII (／ ！ ； ＜ｓｔ＞ ...); the text sent is unchanged.
        chk = unicodedata.normalize("NFKC", text)
        # A lone "/" is a wave, and "!", "!!" or "!?" a reaction: neither can name a command.
        if chk[:1] in ("/", "!") and chk not in REACTIONS:
            raise SendError("Use the Emotes or Server tab for those, not chat.")
        if re.search(r";\s*[/!]", chk):
            raise SendError("Blocked: a ; followed by a command.")
        if SUBTARGET_RE.search(chk):
            raise SendError("Blocked: target tokens like <st> can't be sent from the phone.")
        prefix = TARGETS[target]
        if target == "tell":
            if not NAME_RE.fullmatch(peer or ""):
                raise SendError("Tell needs a character name (letters only).")
            prefix = "/t " + peer
        room = LINE_BYTES - len((prefix + " ").encode("cp932"))
        size = len(text.encode("cp932"))
        if size > room:
            # One tap = one line. Never split a message into several sends.
            raise SendError("Too long for one chat line: %d over the %d limit." % (size - room, room))
        item = {"pid": secrets.token_hex(4) + "-0", "kind": "chat", "ch": target, "peer": peer if target == "tell" else "",
                "text": text, "line": prefix + " " + text}
        self.enqueue([item])
        return [{"pid": item["pid"], "text": text}]      # a list for the page; always exactly one line

    def command(self, line):
        pid = "c" + secrets.token_hex(4)
        self.enqueue([{"pid": pid, "kind": "cmd", "ch": "cmd", "peer": "", "text": line, "line": line}])
        return pid

    # ----- matching what comes back from the game -----

    def match_echo(self, ch, name, body):
        """An outgoing line showed up in the feed. Return the pid it confirms, if any."""
        now = time.time()
        with self.lock:
            best = None
            for pid, p in self.pending.items():
                if p["state"] != "sending" or p["ch"] != ch:
                    continue
                if ch == "tell" and p["peer"].lower() != (name or "").lower():
                    continue
                if norm(p["text"]) == norm(body):
                    best = pid
                    break
                if best is None and norm(body)[:12] == norm(p["text"])[:12] and now - p["at"] < CONFIRM_SECONDS:
                    best = pid
            if best:
                self.pending[best]["state"] = "sent"
        if best:
            ack(best, "sent")
        return best

    def match_failure(self, body):
        # Only the game's own failure lines mark a send as failed (seen in CatsEye captures, mode 123):
        #   tell:  "Your tell was not received. The recipient is either offline or changing areas."
        #   party: "There are no party members."
        # The game shows the line as sent first and the failure right after, so a failure can turn a
        # "sent" line into "failed" for a few seconds. Any other system line is ignored, so a line is
        # never shown as failed by mistake (which would invite a second send).
        low = (body or "").lower()
        if "not received" in low:
            ch = "tell"
        elif "no party members" in low:
            ch = "party"
        else:
            return False
        now = time.time()
        with self.lock:
            hits = [pid for pid, p in self.pending.items()
                    if p["ch"] == ch and p["state"] in ("sending", "sent", "unconfirmed") and now - p["at"] <= FAIL_LINK_SECONDS]
            if len({self.pending[pid]["peer"].lower() for pid in hits}) > 1:
                # Tells to more than one person in the last few seconds, and the game doesn't say which one
                # failed: say so on each instead of guessing (a wrong guess hides the real failure).
                reason = "One of your last tells wasn't received, and the game doesn't say which. Check in game."
            else:
                hits = sorted(hits, key=lambda pid: -self.pending[pid]["at"])[:1]
                reason = body
            for pid in hits:
                self.pending[pid]["state"] = "failed"
        for pid in hits:
            ack(pid, "failed", reason)
        return bool(hits)

    def run(self):
        while True:
            item = None
            with self.lock:
                if self.queue:
                    item = self.queue.popleft()
            if item:
                self.write(item)
                time.sleep(SEND_GAP_SECONDS)
            else:
                time.sleep(0.2)
            self.expire()

    def write(self, item):
        try:
            line = "%s\t%d\t%s\n" % (item["pid"], int(time.time()), item["line"])
            with open(self.outbox(), "ab") as f:
                f.write(line.encode("cp932", errors="ignore"))
        except (OSError, SendError) as exc:
            ack(item["pid"], "failed", "Could not write to the game: %s" % exc)
            return
        if item["kind"] == "cmd":
            self.last_cmd = time.time()
            ack(item["pid"], "sent")
        else:
            with self.lock:
                self.pending[item["pid"]] = {"ch": item["ch"], "peer": item["peer"], "text": item["text"],
                                             "at": time.time(), "state": "sending"}

    def expire(self):
        now = time.time()
        late = []
        with self.lock:
            for pid, p in list(self.pending.items()):
                if p["state"] == "sending" and now - p["at"] > CONFIRM_SECONDS:
                    p["state"] = "unconfirmed"
                    late.append(pid)
                if now - p["at"] > 120:
                    del self.pending[pid]
        for pid in late:
            ack(pid, "unconfirmed")


def game_state(state, closes_at=0):
    """Tells open phone pages whether the game has gone quiet, so they say what the window says."""
    store.add({"ts": int(time.time()), "char": "", "ch": "_game", "dir": "", "name": "", "body": "",
               "state": state, "closes_at": int(closes_at)})


def ack(pid, state, reason=""):
    store.add({"ts": int(time.time()), "char": "", "ch": "_ack", "dir": "", "name": "", "body": "",
               "pid": pid, "state": state, "reason": reason})


# --------------------------------------------------------------------------------------------
# Feed tailing (addon -> bridge)
# --------------------------------------------------------------------------------------------

class Tailer(threading.Thread):
    def __init__(self, folder, sender, tells):
        super().__init__(daemon=True)
        self.folder = folder
        self.sender = sender
        self.tells = tells
        self.files = {}
        self.pending = {}
        self.plock = threading.Lock()

    def handle_line(self, char, raw):
        text = raw.decode("cp932", errors="replace").rstrip("\r")
        parts = text.split("\t", 4)
        if len(parts) != 5:
            return
        ts, ch, direction, name, body = parts
        if ch.startswith("_"):
            return                               # _ack and _game come only from the bridge itself
        try:
            ts = int(ts)
        except ValueError:
            return
        body = body.replace("\x0b", "\n")
        msg = {"ts": ts, "char": char, "ch": ch, "dir": direction, "name": name, "body": body}

        if ch == "yell":
            m = YELL_RE.match(name)
            if m:
                msg["name"], msg["zone"] = m.group(1), m.group(2)
        calls = [int(n) for n in CALL_RE.findall(body) if 1 <= int(n) <= 25]
        if calls:
            msg["calls"] = calls
            msg["callonly"] = CALL_RE.sub("", body).strip() == ""

        if direction == "out" and ch in TARGETS:
            pid = self.sender.match_echo(ch, msg["name"], body)
            if pid:
                msg["pid"] = pid
        if ch == "system" and self.sender.match_failure(body):
            return                               # shown on the failed line itself, so not again as its own line

        if ch == "venture":
            self.handle_venture(char, msg)
            return
        if ch == "echo" and time.time() - self.sender.last_cmd > 10:
            return                               # only show /echo output right after a phone command
        store.add(msg)
        if ch == "tell":
            self.tells.record(msg)

    def handle_venture(self, char, msg):
        zones = parse_zones(msg["body"])
        with self.plock:
            held = self.pending.pop(char, None)
            if held:
                held[1].cancel()
            if zones:
                msg["zones"] = zones
                if held:
                    msg["teaser"] = held[0]["body"]
                    msg["ts"] = held[0]["ts"]
                store.add(msg)
                return
            if held:
                store.add(held[0])
            if msg["name"] == "Populox":
                timer = threading.Timer(TEASER_HOLD_SECONDS, self.flush_teaser, args=(char, msg))
                timer.daemon = True
                self.pending[char] = (msg, timer)
                timer.start()
            else:
                store.add(msg)

    def flush_teaser(self, char, msg):
        with self.plock:
            held = self.pending.get(char)
            if held and held[0] is msg:
                del self.pending[char]
                store.add(msg)

    def poll_file(self, path):
        char = os.path.basename(path)[len("feed-"):-len(".log")]
        try:
            size = os.path.getsize(path)
        except OSError:
            return
        st = self.files.get(path)
        if st is None:
            st = {"off": 0, "buf": b""}
            self.files[path] = st
        elif size < st["off"]:
            # Addon reloaded and emptied the file: start over for this character.
            store.reset(keep=lambda m: m.get("char") != char)
            self.tells.load(only_char=char)
            st["off"], st["buf"] = 0, b""
        self.sender.char = char          # replies go to the character whose feed is live

        if size > st["off"]:
            try:
                with open(path, "rb") as f:
                    f.seek(st["off"])
                    data = f.read(size - st["off"])
            except OSError:
                return
            st["off"] += len(data)
            if data.strip():
                self.sender.heard[char] = time.time()
            data = st["buf"] + data
            lines = data.split(b"\n")
            st["buf"] = lines.pop()
            for line in lines:
                if line:
                    self.handle_line(char, line)

        if st["off"] > FEED_ROTATE_BYTES:
            # Move the file aside, read anything the addon appended in the meantime, then drop
            # it. The addon opens the feed for each line, so its next line starts a new file.
            old = path + ".old"
            try:
                os.replace(path, old)
            except OSError:
                return      # in use right now (Windows): keep our place and try again on the next check
            try:
                with open(old, "rb") as f:
                    f.seek(st["off"])
                    rest = f.read()
            except OSError:
                rest = b""
            try:
                os.remove(old)
            except OSError:
                pass
            data = st["buf"] + rest
            st["off"], st["buf"] = 0, b""
            for line in data.split(b"\n"):
                if line:
                    self.handle_line(char, line)

    def run(self):
        while True:
            try:
                paths = glob.glob(os.path.join(self.folder, "feed-*.log"))
                paths.sort(key=lambda p: os.path.getmtime(p))     # newest last = current character
                for gone in set(self.files) - set(paths):
                    del self.files[gone]
                for p in paths:
                    self.poll_file(p)
            except Exception as exc:  # keep the bridge alive no matter what
                print("tailer error:", exc, file=sys.stderr)
            time.sleep(POLL_SECONDS)


# --------------------------------------------------------------------------------------------
# Config, address, status
# --------------------------------------------------------------------------------------------

CFG_PATH = os.path.join(HERE, "config.json")


def load_config():
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    try:
        tmp = CFG_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=1)
        os.replace(tmp, CFG_PATH)
    except OSError as exc:
        print("could not save config:", exc, file=sys.stderr)


LINK = {"cfg": None, "port": 0, "folder": ""}


# --------------------------------------------------------------------------------------------
# The bridge window: plain words, plain ASCII (the Deck's Python 3.7 may print to an ASCII log)
# --------------------------------------------------------------------------------------------

def say(*lines):
    """One event in the window: the time, then its lines lined up under each other."""
    stamp = time.strftime("%H:%M")
    for i, line in enumerate(lines):
        print(("  %s  " % stamp if i == 0 else "         ") + line)
    sys.stdout.flush()


def shown_link(url):
    """The phone link for the window. In a log file (bridge.log on the Deck) the token is left out, so it
    can't end up pasted into a bug report; the in-game /pchat window has the QR."""
    if sys.stdout.isatty():
        return url
    return re.sub(r"([?&]t=)[^&\s]+", r"\1(hidden in the log: see /pchat in game)", url)


def banner(url, port, folder):
    rule = "  " + "-" * 64
    print("")
    print(rule)
    print("   phonechatXI bridge %s" % VERSION)
    print(rule)
    print("   This window is phonechatXI's local relay. It passes chat between")
    print("   the game and your phone over your home Wi-Fi only. Nothing here")
    print("   goes to the internet. Leave it open while you use phonechatXI.")
    print("")
    print("   Phone link   %s" % shown_link(url))
    print("   QR code      http://localhost:%d/setup   (open on this computer)" % port)
    print("   Folder       %s" % folder)
    print("")
    print("   To stop it: /pchat stop in game, or close this window.")
    print("   It also closes by itself a little while after the game closes.")
    print(rule)
    print("")
    sys.stdout.flush()


class GameWatch:
    """Reads game.heartbeat, which the addon rewrites every 2 seconds ("time name").
    Says in the window when the game goes quiet, and decides when to close.
    It only acts once it has seen the game since the bridge started, so a bridge started without
    the game (Desktop Mode, the test tools) never closes by itself.
    Time the computer spends asleep isn't counted: after a wake-up the game gets the full wait again."""

    def __init__(self, folder):
        self.path = os.path.join(folder, "game.heartbeat")
        self.seen = False
        self.last_beat = None         # the last heartbeat that could be read
        self.last_step = None         # when step() last ran; it runs about once a second
        self.woke_at = None           # when the computer last woke from sleep
        self.quiet_at = None          # when the game was last heard from, while it's quiet
        self.warned = set()           # countdown lines already printed

    def read(self):
        try:
            with open(self.path, "r", encoding="utf-8", errors="replace") as f:
                parts = f.read().split()
            return int(parts[0]), (parts[1] if len(parts) > 1 else "")
        except (OSError, ValueError, IndexError):
            return None, ""

    def step(self, now):
        """Returns "close" when it's time to close, else None. Prints what's happening."""
        beat, name = self.read()
        if beat is None:
            beat = self.last_beat     # caught while the addon was rewriting the file: go by the one before
        else:
            self.last_beat = beat
        if self.last_step is not None and now - self.last_step > GAME_QUIET_SECONDS:
            # This check was held up far longer than a second: the computer was asleep.
            self.woke_at = now
            if self.quiet_at is not None:
                self.quiet_at = now   # already counting down: start the wait over
                self.warned = set()
        self.last_step = now
        alive = beat is not None and now - beat < GAME_QUIET_SECONDS
        if alive:
            if not self.seen:
                self.seen = True
                say("Game connected%s." % ((" (" + name + ")") if name else ""))
            if self.quiet_at is not None:
                self.quiet_at = None
                self.warned = set()
                say("The game is back. Carrying on.")
                game_state("ok")
            return None
        if not self.seen:
            return None
        if self.quiet_at is None:
            if self.woke_at is not None and now - self.woke_at < GAME_QUIET_SECONDS:
                return None           # just woke up: give the game a moment to say it's there
            self.quiet_at = now - GAME_QUIET_SECONDS
            say("No response from the game for %d seconds." % GAME_QUIET_SECONDS,
                "The game may have closed or frozen, or the addon was unloaded. You can:",
                "  - close this window now,",
                "  - wait: it carries on by itself if the game comes back,",
                "  - or leave it: it closes by itself in %d seconds." % AUTO_CLOSE_SECONDS)
            game_state("quiet", self.quiet_at + GAME_QUIET_SECONDS + AUTO_CLOSE_SECONDS)
        left = int(self.quiet_at + GAME_QUIET_SECONDS + AUTO_CLOSE_SECONDS - now)
        for mark in (60, 30, 10):
            if left <= mark and mark not in self.warned and left > 0:
                self.warned.add(mark)
                say("Closing in %d seconds." % mark)
        if left <= 0:
            say("Closing now: no response from the game for %d seconds." % (GAME_QUIET_SECONDS + AUTO_CLOSE_SECONDS),
                "Start it again from the game with /pchat start.")
            return "close"
        return None


def new_link():
    """Replace the phone link token. Old links stop working right away."""
    cfg = LINK["cfg"]
    cfg["token"] = secrets.token_urlsafe(12)
    save_config(cfg)
    Handler.token = cfg["token"]
    Handler.url = "http://%s:%d/?t=%s" % (lan_ip(), LINK["port"], cfg["token"])
    Handler.gen += 1
    with store.cond:
        store.cond.notify_all()
    write_status(LINK["folder"], Handler.url, True)
    say("New phone link made. The old one no longer works.", "Phone link   " + shown_link(Handler.url))


class AddressWatch:
    """Keeps the phone link on this computer's current network address, so the QR code is never out of date.
    A new address counts once it's been seen twice in a row; no network at all changes nothing. The token
    stays the same, so a phone that's connected stays connected."""

    def __init__(self, ip):
        self.ip = ip
        self.maybe = None

    def step(self, ip):
        """True when the link was updated."""
        if ip == self.ip or ip.startswith("127."):
            self.maybe = None
            return False
        if ip != self.maybe:
            self.maybe = ip
            return False
        self.ip, self.maybe = ip, None
        Handler.url = "http://%s:%d/?t=%s" % (ip, LINK["port"], Handler.token)
        say("This computer has a new network address. Scan the QR code again (/pchat in game).",
            "Phone link   " + shown_link(Handler.url))
        return True


PREFS_MAX = 64 * 1024
# Phone settings that stay on the phone: mention names, tell history, last tell target.
PHONE_ONLY = ("watch", "read", "readCh", "target", "hidden")


def strip_private(prefs):
    return {k: v for k, v in prefs.items() if k not in PHONE_ONLY}


def load_prefs(folder, name="phone-settings.json"):
    try:
        with open(os.path.join(folder, name), "r", encoding="utf-8") as f:
            data = json.load(f)
        return strip_private(data) if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def save_prefs(folder, prefs):
    path = os.path.join(folder, "phone-settings.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(strip_private(prefs), f)
    os.replace(tmp, path)


PREFS_PREVIOUS = "phone-settings.previous.json"


def keep_previous_prefs(folder, build):
    """The first time a new build starts, keep a copy of the phone settings as they were before the update.

    Settings carry over on their own; this copy is only for "Restore settings from before the update" on the
    phone. A small marker file remembers which build last ran, so the copy is made once per update and
    not on every start. Both files live in the phonechat folder, like the settings themselves.
    """
    if not build or build == "unknown":
        return False
    mark = os.path.join(folder, "phone-settings.build")
    try:
        with open(mark, "r", encoding="utf-8") as f:
            seen = f.read().strip()
    except OSError:
        seen = ""
    if seen == build:
        return False
    copied = False
    try:
        src = os.path.join(folder, "phone-settings.json")
        if os.path.isfile(src):
            # Copy to a temp file, check it reads back as settings, then swap it in. A copy that fails
            # halfway can't leave the only earlier backup cut short.
            dst = os.path.join(folder, PREFS_PREVIOUS)
            tmp = dst + ".tmp"
            shutil.copyfile(src, tmp)
            with open(tmp, "r", encoding="utf-8") as f:
                json.load(f)
            os.replace(tmp, dst)
            copied = True
        with open(mark, "w", encoding="utf-8") as f:
            f.write(build)
    except (OSError, ValueError):
        pass
    return copied


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))     # no packet is actually sent
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def write_status(folder, url, running=True):
    path = os.path.join(folder, "status.json")
    tmp = path + ".tmp"
    data = {"ts": int(time.time()), "running": running, "url": url, "version": VERSION}
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except OSError:
        pass


def clear_status(folder):
    try:
        os.remove(os.path.join(folder, "status.json"))
    except OSError:
        pass


def start_fresh(folder):
    """Privacy: empty the feed and outbox files when the bridge starts."""
    for pattern in ("feed-*.log", "feed-*.log.old", "outbox-*.log"):
        for p in glob.glob(os.path.join(folder, pattern)):
            try:
                os.truncate(p, 0)
            except OSError:
                pass
    for name in ("stop.request", "game.heartbeat"):
        try:
            os.remove(os.path.join(folder, name))
        except OSError:
            pass


# --------------------------------------------------------------------------------------------
# Web server
# --------------------------------------------------------------------------------------------

def host_ok(host):
    h = (host or "").strip().lower()
    if h.startswith("["):
        h = h[1:h.find("]")] if "]" in h else h
    else:
        h = h.rsplit(":", 1)[0] if h.count(":") == 1 else h
    if h in ("localhost", socket.gethostname().lower()) or h.endswith(".local"):
        return True
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


# Icons are public (iOS fetches the home-screen icon without the token). Nothing private in them.
ICONS = ("apple-touch-icon.png", "icon-512.png", "favicon-32.png", "pearl-48.png", "pearl-96.png", "wordmark.png",
         "mode-ace.png", "mode-cw.png", "mode-wew.png")   # CatsEye game mode icons, from the BG-Wiki commands page
# Fonts ship with the bridge so the phone page never calls out to Google Fonts. Also public.
FONTS = ("cinzel-latin-600-normal.woff2", "cinzel-latin-700-normal.woff2",
         "atkinson-hyperlegible-latin-400-normal.woff2", "atkinson-hyperlegible-latin-700-normal.woff2",
         "atkinson-hyperlegible-latin-400-italic.woff2",
         "jetbrains-mono-latin-400-normal.woff2", "jetbrains-mono-latin-700-normal.woff2",
         "texgyreadventor-regular.woff2", "texgyreadventor-bold.woff2")

SETUP_PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>phonechatXI setup</title><script src="/qr.js"></script><link rel="icon" href="/icons/favicon-32.png">
<style>html,body{touch-action:manipulation}body{margin:0;background:#0b1020;color:#e8ecf6;font:16px system-ui,sans-serif;display:flex;justify-content:center}
main{max-width:420px;padding:32px 20px;text-align:center}h1{color:#d9b45a;font-weight:700;letter-spacing:.5px}
#qr{background:#fff;border-radius:12px;padding:10px;width:240px;margin:20px auto}a{color:#7fb2ff;word-break:break-all}
p{color:#c9d2ec;line-height:1.5}</style></head><body><main><h1><img src="/icons/wordmark.png" alt="phonechatXI" style="width:100%%;max-width:380px"></h1>
<p>Scan with your phone's camera. Your phone has to be on the same Wi-Fi.</p><div id="qr"></div>
<p><a href="%(url)s">%(url)s</a></p><p>Bridge %(version)s is running. Watching %(folder)s</p>
<form method="post" action="/setup/newlink" onsubmit="return confirm('Make a new phone link? The old link stops working and you will need to scan the new QR.')">
<button style="font:inherit;color:#e8ecf6;background:#1d2850;border:1px solid #3a4a80;border-radius:10px;padding:10px 16px">Make a new link</button></form>
<p style="font-size:13px;color:#8e9ac0">Use this if someone else saw your link or QR. Scan the new QR and check that chat connects. If you use a Home Screen shortcut, remove the old shortcut and add the new link from your phone browser.</p></main>
<script>var q=qrcode(0,"M");q.addData("%(url)s");q.make();document.getElementById("qr").innerHTML=q.createSvgTag({cellSize:5,margin:2,scalable:true});</script>
</body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "phonechatXI/" + VERSION
    protocol_version = "HTTP/1.1"
    token = ""
    url = ""
    gen = 0          # bumps when the link changes; open streams on the old link close
    folder = ""
    sender = None
    tells = None
    commands = None

    def log_message(self, *args):
        pass

    def refuse(self, code, body):
        """Turn a POST away without acting on it, and close the connection. Its body was never read; on a
        connection left open, that body would be taken for the next request."""
        self.close_connection = True
        self.send_body(code, body)
        try:
            self.connection.settimeout(1)      # read off what was sent, so the answer isn't lost to a reset
            self.rfile.read(min(max(int(self.headers.get("Content-Length") or 0), 0), PREFS_MAX))
        except (OSError, ValueError):
            pass

    def send_body(self, code, body, ctype="text/plain; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, code, obj):
        self.send_body(code, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8")

    def token_ok(self, given):
        # Compared as bytes: compare_digest raises on non-ASCII str.
        return bool(given) and secrets.compare_digest(given.encode("utf-8"), self.token.encode("utf-8"))

    def authed(self, q):
        return self.token_ok(self.headers.get("X-Token") or (q.get("t") or [""])[0])

    def static(self, name, ctype):
        try:
            with open(os.path.join(HERE, name), "rb") as f:
                self.send_body(200, f.read(), ctype)
        except OSError:
            self.send_body(404, "missing " + name)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        # Same Host check as POST, on every page: stops a web page that points its own name at
        # this machine (DNS rebinding) from reading /setup, the link or the chat stream.
        if not host_ok(self.headers.get("Host")):
            self.send_body(403, "bad host")
            return
        if u.path == "/favicon.ico":
            self.static("icons/favicon-32.png", "image/png")
            return
        if u.path.startswith("/icons/") and u.path[7:] in ICONS:
            self.static("icons/" + u.path[7:], "image/png")
            return
        if u.path.startswith("/fonts/") and u.path[7:] in FONTS:
            self.static("fonts/" + u.path[7:], "font/woff2")
            return
        if u.path == "/qr.js":
            self.static("qrcode.js", "application/javascript; charset=utf-8")
            return
        if u.path == "/setup":
            if self.client_address[0] not in ("127.0.0.1", "::1"):
                self.send_body(403, "Open /setup on the computer running the bridge.")
                return
            self.send_body(200, SETUP_PAGE % {"url": html.escape(self.url, quote=True), "version": VERSION, "folder": html.escape(self.folder, quote=True)},
                           "text/html; charset=utf-8")
            return
        if not self.authed(q):
            self.send_body(403, "forbidden")
            return
        if u.path == "/":
            self.static("index.html", "text/html; charset=utf-8")
        elif u.path == "/events":
            self.stream()
        elif u.path == "/api/status":
            self.send_json(200, {"version": VERSION, "build": build_id(), "url": self.url, "boot": store.boot,
                                 "char": self.sender.char, "save_tells": self.tells.enabled,
                                 "scrollback": store.mult, "server": self.commands.server,
                                 "prev_settings": os.path.isfile(os.path.join(self.folder, PREFS_PREVIOUS))})
        elif u.path == "/api/prefs":
            self.send_json(200, {"prefs": load_prefs(self.folder)})
        elif u.path == "/api/prefs/previous":
            # The copy kept when this build first started. Read only: the phone decides whether to use it.
            self.send_json(200, {"prefs": load_prefs(self.folder, PREFS_PREVIOUS)})
        elif u.path == "/api/commands":
            self.send_json(200, self.commands.public())
        else:
            self.send_body(404, "not found")

    def do_POST(self):
        u = urlparse(self.path)
        if not host_ok(self.headers.get("Host")):
            self.refuse(403, "bad host")
            return
        if u.path == "/setup/newlink":
            # Only from the computer running the bridge, and only from its own /setup page.
            origin = self.headers.get("Origin") or ""
            local = ("http://localhost:%d" % self.server.server_port, "http://127.0.0.1:%d" % self.server.server_port)
            if self.client_address[0] not in ("127.0.0.1", "::1") or (origin and origin not in local):
                self.refuse(403, "forbidden")
                return
            new_link()
            self.close_connection = True
            self.send_response(303)
            self.send_header("Location", "/setup")
            self.send_header("Connection", "close")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if not self.token_ok(self.headers.get("X-Token") or ""):
            self.refuse(403, "forbidden")
            return
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            self.refuse(415, "json only")
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n < 0 or n > (PREFS_MAX if u.path == "/api/prefs" else 4096):
                raise ValueError
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            self.refuse(400, "bad request")
            return

        try:
            if u.path == "/api/send":
                parts = self.sender.chat(body.get("target"), body.get("peer") or "", body.get("text") or "")
                self.send_json(200, {"ok": True, "parts": parts})
            elif u.path == "/api/command":
                line, _ = self.commands.check(body.get("text") or "", bool(body.get("confirm")))
                pid = self.sender.command(line)
                self.send_json(200, {"ok": True, "pid": pid, "line": line})
            elif u.path == "/api/settings":
                if "save_tells" in body:
                    self.tells.set_enabled(bool(body["save_tells"]))
                if body.get("scrollback") in SCROLLBACK:
                    store.mult = int(body["scrollback"])
                    self.tells.cfg["scrollback"] = store.mult
                    self.tells.save_cfg()
                self.send_json(200, {"ok": True, "save_tells": self.tells.enabled, "scrollback": store.mult})
            elif u.path == "/api/tells/clear":
                self.tells.clear()
                self.send_json(200, {"ok": True})
            elif u.path == "/api/prefs":
                # Phone page settings (views, colors, favorites...), kept so a new Home Screen
                # shortcut or a second phone picks them up. Never holds the link token.
                prefs = body.get("prefs")
                if not isinstance(prefs, dict):
                    raise SendError("Settings must be an object.")
                save_prefs(self.folder, prefs)
                self.send_json(200, {"ok": True})
            else:
                self.send_body(404, "not found")
        except SendError as exc:
            msg = str(exc)
            if msg == "needs_confirm":
                self.send_json(409, {"ok": False, "needs_confirm": True})
            else:
                self.send_json(400, {"ok": False, "error": msg})

    phones = set()
    phones_lock = threading.Lock()

    def stream(self):
        ip = self.client_address[0]
        with Handler.phones_lock:
            new_phone = ip not in Handler.phones
            Handler.phones.add(ip)
        if new_phone:
            say("Phone connected from %s." % ip)
        # Where this page left off: "<boot>-<message number>". Numbers start over with each boot, so a place
        # from another boot means nothing here and the page gets everything there is.
        m = re.fullmatch(r"(\d{1,20})-(\d{1,20})", self.headers.get("Last-Event-ID") or "")
        last_boot, last = (int(m.group(1)), int(m.group(2))) if m else (None, 0)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.close_connection = True
        my_boot = None
        my_gen = Handler.gen
        try:
            while True:
                if Handler.gen != my_gen:
                    return                       # the link was replaced
                with store.cond:
                    if my_boot == store.boot:
                        items = store._since(last)
                        if not items:
                            store.cond.wait(15)
                            items = store._since(last) if my_boot == store.boot else []
                    else:
                        items = []
                    boot_now = store.boot
                out = []
                if boot_now != my_boot:
                    if last_boot != boot_now:
                        last = 0                 # another boot, or history was reset: send everything
                    my_boot = last_boot = boot_now
                    out.append("event: hello\ndata: %s\n\n" % json.dumps({"boot": boot_now}))
                    with store.cond:
                        items = store._since(last)
                for m in items:
                    out.append("id: %d-%d\ndata: %s\n\n" % (my_boot, m["id"], json.dumps(m, ensure_ascii=False)))
                    last = m["id"]
                if not out:
                    out.append(": ping\n\n")
                self.wfile.write("".join(out).encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows "reuse" lets two bridges sit on the same port at once. Without it the second one is told no.
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address):
        # A phone that locks or switches apps drops its connection: normal, not worth a traceback in the window.
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, TimeoutError)):
            return
        print("request from %s failed: %r" % (client_address[0], exc), file=sys.stderr)


def dir_from_txt(addon_dir):
    """When run from inside the addon folder: use the addon's dir.txt (a Z:\\ path on Linux)."""
    try:
        with open(os.path.join(addon_dir, "dir.txt"), "r", encoding="utf-8-sig") as f:
            txt = f.read().strip()
    except OSError:
        return ""
    if re.match(r"^[Zz]:\\", txt):
        txt = txt[2:].replace("\\", "/")
    return txt.rstrip("/\\") if txt else ""


def main():
    ap = argparse.ArgumentParser(description="phonechatXI bridge")
    ap.add_argument("--dir", default="", help="shared folder with the addon's feed files (remembered)")
    ap.add_argument("--port", type=int, default=0, help="web port (remembered, default 8765)")
    ap.add_argument("--host", default="0.0.0.0", help="address to listen on")
    ap.add_argument("--open", action="store_true", help="open the setup page (QR) in a browser")
    args = ap.parse_args()

    cfg = load_config()
    if args.dir:
        cfg["dir"] = os.path.abspath(os.path.expanduser(args.dir))
    if args.port:
        cfg["port"] = args.port
    if "dir" not in cfg and os.path.exists(os.path.join(os.path.dirname(HERE), "phonechat.lua")):
        guess = dir_from_txt(os.path.dirname(HERE))       # running from the addon folder
        if guess:
            cfg["dir"] = guess
    cfg.setdefault("dir", os.path.dirname(HERE))
    cfg.setdefault("port", 8765)
    cfg.setdefault("save_tells", False)
    # Claim the port before touching any file: if a bridge is already running, this one stops here and leaves
    # its chat, settings and status alone. Nothing is answered until serve_forever() at the end.
    port = int(cfg["port"])
    try:
        httpd = Server((args.host, port), Handler)
    except OSError as exc:
        say("Can't start: port %d is already in use (%s)." % (port, exc),
            "Another phonechatXI bridge may already be running. Close it and try again,",
            "or start this one on another port: start.sh --port 8780 (start-bridge.bat --port 8780).")
        sys.exit(1)
    httpd.daemon_threads = True
    if cfg.get("scrollback") in SCROLLBACK:
        store.mult = int(cfg["scrollback"])
    if not cfg.get("token"):
        cfg["token"] = secrets.token_urlsafe(12)
    save_config(cfg)

    folder = cfg["dir"]
    os.makedirs(folder, exist_ok=True)
    newlink_file = os.path.join(folder, "newlink.request")
    if os.path.exists(newlink_file):            # asked for a new link while the bridge was off
        cfg["token"] = secrets.token_urlsafe(12)
        save_config(cfg)
        try:
            os.remove(newlink_file)
        except OSError:
            pass
    start_fresh(folder)
    old_prefs = load_prefs(folder)
    if old_prefs is not None:
        try:
            save_prefs(folder, old_prefs)      # rewrites an older file without names in it
        except OSError:
            pass
    keep_previous_prefs(folder, build_id())
    ip = lan_ip()
    url = "http://%s:%d/?t=%s" % (ip, port, cfg["token"])

    sender = Sender(folder)
    tells = Tells(folder, cfg, lambda: save_config(cfg))
    tells.load()

    Handler.token = cfg["token"]
    Handler.url = url
    LINK.update(cfg=cfg, port=port, folder=folder)
    Handler.folder = folder
    Handler.sender = sender
    Handler.tells = tells
    Handler.commands = Commands(os.path.join(HERE, "commands.json"))
    Handler.commands.server = read_server(folder)

    sender.start()
    Tailer(folder, sender, tells).start()

    def close(*lines):
        # Exit with code 0. os.kill(SIGTERM) on Windows ends the process with code 15, which made
        # start-bridge.bat think Python had failed and leave its window open on "Press any key".
        if lines:
            say(*lines)
        clear_status(folder)
        sys.stdout.flush()
        os._exit(0)

    def status_loop():
        stop_file = os.path.join(folder, "stop.request")
        watch = GameWatch(folder)
        address = AddressWatch(ip)
        next_status = 0
        while True:
            if os.path.exists(stop_file):          # /pchat stop from inside the game
                try:
                    os.remove(stop_file)
                except OSError:
                    pass
                close("Stopped from the game (/pchat stop). Closing.")
            if os.path.exists(newlink_file):      # "New phone link" from the in-game window
                try:
                    os.remove(newlink_file)
                except OSError:
                    pass
                new_link()
            if watch.step(time.time()) == "close":
                close()
            if time.time() >= next_status:
                server = read_server(folder)            # /pchat server takes effect within a few seconds
                if server != Handler.commands.server:
                    Handler.commands.server = server
                    say("Server: %s." % ("CatsEyeXI" if server == "catseye" else "Other server (no ! commands)"))
                address.step(lan_ip())
                write_status(folder, Handler.url, True)
                next_status = time.time() + STATUS_SECONDS
            time.sleep(1)

    atexit.register(clear_status, folder)
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))

    threading.Thread(target=status_loop, daemon=True).start()
    banner(url, port, folder)
    say("Bridge started. Waiting for the game...")
    if args.open:
        def open_setup():
            try:
                import webbrowser
                webbrowser.open("http://localhost:%d/setup" % port)
            except Exception:
                pass
        threading.Timer(1.0, open_setup).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
