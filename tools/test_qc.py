import sys, tempfile, pathlib, importlib.util, json, ast
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('replay',ROOT/'tools/replay.py'); replay=importlib.util.module_from_spec(spec);spec.loader.exec_module(replay)
from lupa.lua51 import LuaRuntime
with tempfile.TemporaryDirectory(prefix='phonechat-qc-') as tmp:
    path=pathlib.Path(tmp); (path/'dir.txt').write_text(tmp+'/')
    lua=LuaRuntime(unpack_returned_tuples=True); g=lua.globals()
    g.SAY=lambda s:None;g.MKDIR=lambda p:pathlib.Path(p.replace('\\','/')).mkdir(parents=True,exist_ok=True)
    g.EXISTS=lambda p:pathlib.Path(p.replace('\\','/')).exists();g.ADDON_DIR=tmp+'/';g.CHAR_NAME='Tester'
    lua.execute(replay.FAKE_ASHITA)
    # Lua 5.1 fallback in the supplied replay lacks LuaJIT's bit global; emulate this one operation.
    g.BAND=lambda a,b:int(a)&int(b);lua.execute('bit={band=BAND}')
    lua.execute((ROOT/'addon/phonechat/phonechat.lua').read_bytes());g.EVENTS['load']()
    def line(mode,text):g.EVENTS['text_in'](lua.table_from(dict(mode=mode,message=text,injected=False,blocked=False)))
    line(205,'[1]< TestShell: set by Tester >')
    line(205,'An unrelated server announcement')
    line(205,'Raid tonight (2026, Nov. 9 12:00:00)')
    feed=(path/'feed-Tester.log').read_text();assert '\tls1\tRaid tonight' in feed
    assert '\tserver\tin\t\tRaid tonight' not in feed
    print('PASS: interleaved server notice preserves pending MOTD')
    line(205,'[1]< TestShell: set by Tester >')
    line(205,'Raid tonight (2026, Nov. 9 12:00:00)')
    assert '\tls1\tRaid tonight' in (path/'feed-Tester.log').read_text()
    print('PASS: consecutive MOTD header/body parsed')
    line(123,'You can only place a single item or a set of 12 such items on auction.')
    line(123,'There are no party members.')
    feed=(path/'feed-Tester.log').read_text();assert 'single item' not in feed and 'no party members' in feed
    print('PASS: system failure allowlist')
    line(121,"Your 'Bird feather' has sold to Charta for 7000 gil!")   # the real line, captured Nov 22
    line(121,'You buy the 12 bird feathers for 7,000 gil.')            # your own purchase: not a sale
    line(121,'Some other notice from the server.')
    line(205,'The event has sold out.')                                 # "has sold" alone isn't a sale
    feed=(path/'feed-Tester.log').read_text()
    assert "\tsale\tin\t\tYour 'Bird feather' has sold to Charta for 7000 gil!" in feed
    assert 'You buy the 12' not in feed and 'Some other notice' not in feed
    assert '\tsale\tin\t\tThe event has sold out.' not in feed and '\tserver\tin\t\tThe event has sold out.' in feed   # stays a server notice
    line(14,'[1]<Marlow> my bow has sold out lol')
    assert '\tsale\t' not in (path/'feed-Tester.log').read_text().split('my bow')[0].split('\n')[-1]
    assert '\tls1\tin\tMarlow\tmy bow has sold out lol' in (path/'feed-Tester.log').read_text() or 'my bow has sold out lol' in (path/'feed-Tester.log').read_text()
    print('PASS: AH sales from notice modes go to sale; other notices and chat are untouched')
    line(121,'\u2192 A new Summit of the Stars perk is now active: Reraise')
    feed=(path/'feed-Tester.log').read_text(encoding='utf-8',errors='replace')
    assert '\tserver\tin\t\t' in feed and 'Summit of the Stars perk is now active: Reraise' in feed.split('\tserver\tin\t\t')[-1]
    line(121,'Quixy of Fun has selected a new universal bonus.')
    line(121,'Active Bonus: Synth. H.Q. Rate\u2191')
    feed=(path/'feed-Tester.log').read_text(encoding='utf-8',errors='replace')
    assert '\tserver\tin\t\tQuixy of Fun has selected a new universal bonus.' in feed
    assert '\tserver\tin\t\tActive Bonus: Synth. H.Q. Rate' in feed
    print('PASS: Summit of the Stars perks go to server notices')
    # Auto-translate: each block keeps its own type even when a block before it can't be parsed.
    lua.execute(r'''
      local q = AshitaCore:GetChatManager().QueueCommand
      AshitaCore.GetChatManager = function() return {
        ParseAutoTranslate = function(self, s, b)
          local n = ({['\7RID'] = 'Ridill', ['\2HEL'] = 'Hello!'})[s:sub(2, -2)]
          if n then return '\239\39' .. n .. '\239(' end
          return s
        end, QueueCommand = q } end''')
    line(14, b'[1]<Marlow> \xfd\x02BAD\xfd then \xfd\x07RID\xfd')
    line(14, b'[1]<Quenby> \xfd\x02HEL\xfd and \xfd\x07RID\xfd')
    feed=(path/'feed-Tester.log').read_bytes()
    assert b'[auto-translate] then {{Ridill}}' in feed, feed[-200:]
    assert b'{Hello!} and {{Ridill}}' in feed, feed[-200:]
    print('PASS: auto-translate items stay items after an unparsed block')
    # The addon's own ! command list must match the bridge's commands.json exactly.
    cj=json.loads((ROOT/'bridge/commands.json').read_text())
    bridge_cmds=set(cj['info'])|set(cj['action'])
    import re as _re
    src=(ROOT/'addon/phonechat/phonechat.lua').read_text(encoding='latin-1')
    blk=_re.search(r"local SERVER = \{\}\s*for c in \(\[\[(.*?)\]\]\)", src, _re.S)
    assert blk, 'SERVER list not found in phonechat.lua'
    lua_cmds=set(blk.group(1).split())
    assert lua_cmds==bridge_cmds, (sorted(bridge_cmds-lua_cmds), sorted(lua_cmds-bridge_cmds))
    print('PASS: addon and bridge allow exactly the same ! commands')
    # Every ! command needs the phone's confirmation, info commands included; emotes don't.
    bspec=importlib.util.spec_from_file_location('bridge_mod',ROOT/'bridge/bridge.py'); bm=importlib.util.module_from_spec(bspec); bspec.loader.exec_module(bm)
    cmds=bm.Commands(str(ROOT/'bridge/commands.json'))
    for name in ('!bond','!moolix'):
        try: cmds.check(name, False); raise AssertionError(name+' sent without confirmation')
        except bm.SendError as e: assert str(e)=='needs_confirm', e
        assert cmds.check(name, True)[0]=='/say '+name
    assert cmds.check('/wave', False)[0]=='/wave'
    print('PASS: every ! command asks first, typed or tapped; emotes send directly')
    before = (path/'feed-Tester.log').read_bytes()
    for mode in (20, 21, 22, 23, 30, 999):
        line(mode, 'Tester hits the Goblin for 50 points of damage.')
    line(123, 'You cannot perform that action.')
    line(9, 'Unrelated game status')
    g.EVENTS['text_in'](lua.table_from(dict(mode=14, message='[1]<Tester> injected test', injected=True, blocked=False)))
    assert (path/'feed-Tester.log').read_bytes() == before
    print('PASS: combat, unknown modes, unrelated system status and injected chat stay excluded')
    # Server profiles: /pchat server other only takes CatsEye extras away. Chat, emotes and bazaar stay.
    import time as _t
    typed=[]
    g.SAY=lambda s:typed.append(str(s))
    out=path/'outbox-Tester.log'; out.write_text('')
    def tick(n=1):
        for _ in range(n):
            lua.execute('FAKE_CLOCK = FAKE_CLOCK + 1.5'); g.EVENTS['d3d_present']()
    def send(cmd):
        tick()
        with open(out,'a') as f: f.write('x%d\t%d\t%s\n'%(len(typed)+len(open(out).read()),int(_t.time()),cmd))
        tick(3)
    def pchat(sub): g.EVENTS['command'](lua.table_from(dict(command='/pchat '+sub,blocked=False)))
    send('/say !points')
    assert 'would type (not sent): /say !points' in typed, typed
    line(212,'{Populox} Hmm... something is stirring.')
    assert '\tventure\tin\tPopulox\t' in (path/'feed-Tester.log').read_text()
    pchat('server other')
    assert 'server=other' in (path/'addon-settings.txt').read_text()
    typed.clear()
    send('/say !points'); send('/wave'); send('/l hi all')
    assert not any('!points' in t and 'would type' in t for t in typed), typed
    assert 'would type (not sent): /wave' in typed and 'would type (not sent): /l hi all' in typed, typed
    before=(path/'feed-Tester.log').read_text()
    line(212,'{Populox} Hmm... something is stirring.')
    line(121,'[PartyFinder] Tester is looking for members: test')
    line(121,"Your 'Bird feather' has sold to Charta for 7000 gil!")
    line(121,'A new Summit of the Stars perk is now active: Reraise')
    line(121,'Marlow is browsing your bazaar.')
    new=(path/'feed-Tester.log').read_text()[len(before):]
    assert '\tunity\tin\tPopulox\t' in new and '\tventure\t' not in new, new
    assert '\tfinder\t' not in new and '\tsale\t' not in new and 'Summit' not in new, new
    assert '\tbazaar\tin\t\tMarlow is browsing your bazaar.' in new, new
    assert bm.read_server(str(path))=='other'
    cmds.server='other'
    try: cmds.check('!points', True); raise AssertionError('! command allowed on other server')
    except bm.SendError as e: assert 'Other server' in str(e), e
    assert cmds.check('/wave', False)[0]=='/wave'
    pub=cmds.public(); assert pub['server']=='other' and not pub['info'] and not pub['action'] and not pub['modes'] and pub['emotes']
    pchat('server catseye')
    assert bm.read_server(str(path))=='catseye'
    cmds.server='catseye'; assert cmds.public()['info'] and cmds.check('!points', True)[0]=='/say !points'
    typed.clear(); send('/say !points')
    assert 'would type (not sent): /say !points' in typed, typed
    (path/'addon-settings.txt').write_text('server=whatever\n'); assert bm.read_server(str(path))=='catseye'
    assert bm.read_server(str(path/'nowhere'))=='catseye'
    g.SAY=lambda s:None
    print('PASS: /pchat server other: no ! commands (addon and bridge), no CatsEye alerts; chat, emotes, bazaar unchanged; default and bad values are CatsEyeXI')
for file in ROOT.rglob('*.py'):ast.parse(file.read_text())
print('PASS: Python syntax')
spec=importlib.util.spec_from_file_location('bridge',ROOT/'bridge/bridge.py');bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)
with tempfile.TemporaryDirectory(prefix='phonechat-bridge-qc-') as folder:
    sender=bridge.Sender(folder);sender.char='Tester'
    parts=sender.chat('party','','hello');item=sender.queue.popleft();sender.write(item)
    assert (pathlib.Path(folder)/'outbox-Tester.log').read_text().endswith('/p hello\n')
    assert sender.match_echo('party','Tester','hello')==parts[0]['pid']
    assert sender.match_failure('There are no party members.') is True
    assert sender.pending[parts[0]['pid']]['state']=='failed'
    assert sender.match_failure('Unrelated message') is False
    print('PASS: bridge queues a single send, matches echo, and changes sent to failed on party error')

with tempfile.TemporaryDirectory(prefix='phonechat-prefs-qc-') as folder:
    f=pathlib.Path(folder)
    assert bridge.keep_previous_prefs(folder,'b1') is False and (f/'phone-settings.build').read_text()=='b1'   # nothing saved yet: no copy
    bridge.save_prefs(folder,{'skin':'onyx','watch':'Name','views':[]})
    assert bridge.keep_previous_prefs(folder,'b1') is False and not (f/bridge.PREFS_PREVIOUS).exists()          # same build: no copy
    assert bridge.keep_previous_prefs(folder,'b2') is True
    bridge.save_prefs(folder,{'skin':'yuna','views':[]})
    assert bridge.keep_previous_prefs(folder,'b2') is False                                                    # once per update
    prev=bridge.load_prefs(folder,bridge.PREFS_PREVIOUS)
    assert prev['skin']=='onyx' and 'watch' not in prev and bridge.load_prefs(folder)['skin']=='yuna'
    assert bridge.keep_previous_prefs(folder,'unknown') is False
    print('PASS: bridge keeps one copy of the phone settings per update, without names, and leaves the current ones alone')

# The same file loaded as a native VanaCore addon: no AshitaCore, no ashita, only vana.*.
FAKE_VANA = r'''
FAKE_CLOCK = 0
os.clock = function() return FAKE_CLOCK end
os.execute = function(c) return false end
io.popen = nil
addon = {}
print = function(s) SAY(tostring(s)) end
EVENTS, RUN, PARSED, EXECUTED = {}, {}, {}, {}
vana = {
  paths = { addon = ADDON_DIR, install = ADDON_DIR },
  fs = { exists = function(p) return EXISTS(p) end, create_dir = function(p) MKDIR(p) return true end },
  events = { on = function(name, fn, key) EVENTS[name] = fn end },
  chat = { run = function(line, mode) RUN[#RUN + 1] = tostring(mode) .. ' ' .. line end },
  game = { party = function() return { members = { { name = CHAR_NAME } } } end },
  ashita = { execute = function(file, params) EXECUTED[#EXECUTED + 1] = file .. ' ' .. params return true end,
    parse_auto_translate = function(s, brackets)
    PARSED[#PARSED + 1] = tostring(brackets)
    if s:sub(2, -2) == '\7RID' then return '\239\39Ridill\239(' end
    return s end },
}
PUSHED, POPPED, BEGUN = 0, 0, 0
vana.imgui = setmetatable({
  Begin = function() BEGUN = BEGUN + 1 return true end,
  PushStyleColor = function(i, c) assert(type(i) == 'number' and #c == 4) PUSHED = PUSHED + 1 end,
  PushStyleVar = function(i, v) assert(type(i) == 'number') PUSHED = PUSHED + 1 end,
  PopStyleColor = function(n) POPPED = POPPED + (n or 1) end,
  PopStyleVar = function(n) POPPED = POPPED + (n or 1) end,
  GetCursorScreenPos = function() return { 0, 0 } end,
  GetWindowDrawList = function() return { AddRectFilled = function() end } end,
  Button = function() return false end, Checkbox = function() return false end,
}, { __index = function() return function() end end })
local real_open = io.open
io.open = function(p, m) return real_open((p:gsub('\\', '/')), m) end
'''
with tempfile.TemporaryDirectory(prefix='phonechat-vana-qc-') as tmp:
    path=pathlib.Path(tmp); (path/'dir.txt').write_text(tmp+'/')
    said=[]
    lua=LuaRuntime(unpack_returned_tuples=True); g=lua.globals()
    g.SAY=said.append;g.MKDIR=lambda p:pathlib.Path(p.replace('\\','/')).mkdir(parents=True,exist_ok=True)
    g.EXISTS=lambda p:pathlib.Path(p.replace('\\','/')).exists();g.ADDON_DIR=tmp+'/';g.CHAR_NAME='Tester'
    g.BAND=lambda a,b:int(a)&int(b);lua.execute('bit={band=BAND}')
    lua.execute(FAKE_VANA)
    lua.execute((ROOT/'addon/phonechat/phonechat.lua').read_bytes())
    ev=set(g.EVENTS.keys())
    assert ev=={'load','text_in','packet_in','present','command'}, sorted(ev)   # d3d_present is VanaCore's present
    g.EVENTS['load']()
    g.EVENTS['text_in'](lua.table_from(dict(mode=14,message=b'[1]<Marlow> got \xfd\x07RID\xfd',injected=False,blocked=False)))
    feed=(path/'feed-Tester.log').read_bytes()
    assert b'\tls1\tin\tMarlow\tgot {{Ridill}}' in feed, feed[-200:]
    assert list(g.PARSED.values())==['true'], list(g.PARSED.values())          # brackets on, as under Ashita
    e=lua.table_from(dict(command='/pchat url',blocked=False))
    assert g.EVENTS['command'](e) is True and e['blocked'] is True               # handled either way VanaCore reads it
    e=lua.table_from(dict(command='/echo hi',blocked=False))
    assert g.EVENTS['command'](e) is None and e['blocked'] is False              # other commands left alone
    assert any('[phonechat]' in s for s in said), said
    # A line from the phone goes out through vana.chat.run as typed (mode 1).
    import time as _t
    lua.execute('FAKE_CLOCK=1'); g.EVENTS['present']()                            # opens the outbox (nothing old is typed)
    (path/'outbox-Tester.log').write_text('id1\t%d\t/l hello\n'%int(_t.time()))
    for i in range(2,40):
        lua.execute('FAKE_CLOCK=%d'%i); g.EVENTS['present']()
    assert '1 /l hello' in list(g.RUN.values()), list(g.RUN.values())
    g.EVENTS['command'](lua.table_from(dict(command='/pchat',blocked=False)))      # opens the window
    lua.execute('FAKE_CLOCK=100'); g.EVENTS['present']()
    assert g.BEGUN>=1 and g.PUSHED>0 and g.PUSHED==g.POPPED, (g.BEGUN,g.PUSHED,g.POPPED)   # VanaCore look pushed and popped evenly
    assert not any('window error' in x for x in said), said
    # /pchat start opens start-bridge.bat with ShellExecute (vana.ashita.execute), not through os.execute's cmd line.
    import shutil
    shutil.copytree(ROOT/'bridge', path/'bridge', dirs_exist_ok=True)
    lua.execute('FAKE_CLOCK=200'); g.EVENTS['command'](lua.table_from(dict(command='/pchat start',blocked=False)))
    ex=list(g.EXECUTED.values())
    assert len(ex)==1 and ex[0].split(' --dir "')[0].endswith('start-bridge.bat') and ' --dir "' in ex[0], ex
    assert ex[0].endswith('"') and not ex[0].endswith('\\"'), ex                     # no trailing backslash inside the quotes
    print('PASS: native VanaCore: same file loads on vana.* only, reads chat, types the phone\'s lines, handles /pchat, styles its window and pops the style evenly, starts the bridge with ShellExecute')

# Starting the bridge on Windows: plain Ashita goes through cmd (start /min, as always); under VanaCore's Ashita
# layer (what the launcher sets up) the addon is not native, but VanaCore's os.execute fails, so it uses ShellExecute.
import shutil
for layer in (False, True):
    with tempfile.TemporaryDirectory(prefix='phonechat-start-qc-') as tmp:
        path=pathlib.Path(tmp); (path/'dir.txt').write_text(tmp+'/')
        said=[]; ran=[]
        lua=LuaRuntime(unpack_returned_tuples=True); g=lua.globals()
        g.SAY=said.append;g.MKDIR=lambda p:pathlib.Path(p.replace('\\','/')).mkdir(parents=True,exist_ok=True)
        g.EXISTS=lambda p:pathlib.Path(p.replace('\\','/')).exists();g.ADDON_DIR=tmp+'/';g.CHAR_NAME='Tester'
        lua.execute(replay.FAKE_ASHITA)
        g.BAND=lambda a,b:int(a)&int(b);lua.execute('bit={band=BAND}')
        g.RAN=ran.append
        if layer: lua.execute("vana = { ashita = { execute = function(f, p) RAN(f .. ' ' .. p) return true end } }")
        shutil.copytree(ROOT/'bridge', path/'bridge', dirs_exist_ok=True)
        lua.execute((ROOT/'addon/phonechat/phonechat.lua').read_bytes());g.EVENTS['load']()
        g.EVENTS['command'](lua.table_from(dict(command='/pchat start',blocked=False)))
        cmds=[s for s in said if 'refused to run a program' in s]
        if layer:
            assert len(ran)==1 and ran[0].split(' --dir "')[0].endswith('start-bridge.bat') and not cmds, (ran, cmds)
        else:
            assert not ran and len(cmds)==1 and 'start "" /min "' in cmds[0] and 'start-bridge.bat" --dir "' in cmds[0], (ran, cmds)
print('PASS: bridge start: plain Ashita through cmd as before; under VanaCore (layer or native) with ShellExecute')
