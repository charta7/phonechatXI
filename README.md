<p align="center"><img src="docs/header.png" alt="phonechatXI" width="640"></p>

> [!NOTE]
> **v1.1.3 is the current version, and it's waiting on CatsEyeXI staff approval.** Add-ons are now reviewed through ffxiprivateservers.com, and there's no date yet. Until it's approved, [v1.1.0](https://github.com/charta7/phonechatXI/releases/tag/v1.1.0) is the approved version. CatsEyeXI staff reviewed it in November 2026.
>
> 1.1.3 is bug fixes for 1.1.2, a cleaner Settings, and an Edit button for lines that didn't go through: on CatsEyeXI it reads and sends the same things.
>
> What 1.1.2 changes on the game side: Auction House sales and Summit of the Stars perks now reach the phone (from the same server notices it already reads), there's one new command from the server's own list (`!bond`), and every `!` command asks before it sends. Everything else is on the phone. See the [changelog](CHANGELOG.md). v1.1.1 was a GitHub-only release, and 1.1.2 replaces it.

# phonechatXI

A second chat window for FFXI on CatsEyeXI, on your phone.

Typing with a controller is slow, and the chat log is hard to read on a Steam Deck. phonechatXI shows your chat on your phone and lets you reply with the phone's keyboard while you keep playing.

There are three parts:

- `phonechat`, an Ashita v4 addon. It writes chat to a file and types the lines you send.
- The bridge, a small Python program that serves the phone page from the same machine as the game. It's in the addon zip, and the addon starts it for you.
- The phone page. Add it to your Home Screen and it opens like an app.

**You need:**

- The CatsEye launcher (Ashita v4). Works with VanaCore too (see VanaCore below).
- Python 3.7 or newer. The Steam Deck already has it; on Windows, see Install.
- A phone on the same Wi-Fi as the game.

Tested on a Steam Deck and on Windows 11, with an iPhone.

It's built for a phone screen: play on the handheld or PC, read and type on the phone. Desktop and tablet browsers open it too, but only phones get tested.

<p>
  <img src="docs/screenshots/chat.png" width="220" alt="Chat feed with linkshell, party, tells, say and shout">
  <img src="docs/screenshots/tell-thread.png" width="220" alt="A tell thread">
  <img src="docs/screenshots/emotes.png" width="220" alt="Emote picker">
</p>

## Features

- LS1, LS2, party, tells, say, shout, unity, yell, emotes and Party Finder in one feed, colored like the game.
- Views, like the game's chat windows. All, Linkshells and Party & tells are built in, and you can add your own.
- A Tells tab with a thread per person.
- Tap a name to start a tell, or a line to reply on its channel. Nothing sends until you press send.
- Search: the magnifier on Chat or Tells finds a name or word across channels. Narrow it with the channel chips, tap a result to jump there, then "Back to live". It only searches chat the page has already loaded.
- Catching up: a "New" line marks where you left off. Long-press a line to copy it or search for who said it. Tap a mention in Alerts to go to it.
- Linked items (`{{Suppanomimi}}`): long-press the line and pick "Search BG-Wiki for Suppanomimi", or click the item on a computer. Turn on "Search every {phrase}" in Settings > Chat to get this for any auto-translate phrase, up to 3 per line.
- Web addresses in chat are plain text and never open on a tap. On a touch screen, long-press the line for "Open <site>". It always asks first, showing the site name in bold and the full address, so a look-alike stands out. Only `http://`, `https://` and `www.` addresses are offered, never ones with a login in them.
- Mentions: your name or nicknames (up to 3) are highlighted in chat and collected in Alerts. Emotes and yell don't count.
- The LS message of the day is pinned above chat, with an × to hide it.
- An Emotes tab with the stock emotes, plus dances, chair poses and job emotes.
- A Server tab with a searchable list of every CatsEye `!` command. Filter by game mode (ACE, CW, WEW) and star the ones you use. Every command asks before it sends, whether you tap it (starred ones too) or type it.
- An Alerts tab: a card per VNM or HVNM with a 10 minute countdown from Populox's first message, then POP!, plus your mentions, Auction House sales, server notices (including Summit of the Stars perks) and (if you turn it on) bazaar visits. VNM cards, notices and bazaar visits clear with ×.
- A `:)` button with your own list of text emoticons. Set them in Settings, or keep the eight defaults.
- Autocorrect and auto-capitals are off, so words like Jeuno or Windurst stay as you typed them. You can turn both on in Settings.
- Four skins (Classic, Night, Game and Yunas, an unofficial look inspired by YunaUI). Each skin keeps its own font, layout, times and colors, with a live preview and a reset in Settings. Times can sit in a column, inline at the right of the line, or be off. Text size and 12 or 24-hour time apply on every skin. Settings are saved on the bridge and can be exported (without your mention names).

<p>
  <img src="docs/screenshots/skin-classic.png" width="180" alt="Classic skin">
  <img src="docs/screenshots/skin-onyx.png" width="180" alt="Night skin">
  <img src="docs/screenshots/skin-game.png" width="180" alt="Game skin">
  <img src="docs/screenshots/skin-yuna.png" width="180" alt="Yunas skin">
</p>

<p>
  <img src="docs/screenshots/ventures.png" width="180" alt="Alerts: VNM cards with POP! and a countdown">
  <img src="docs/screenshots/server.png" width="180" alt="Server tab with the searchable ! command list">
  <img src="docs/screenshots/settings.png" width="180" alt="Settings">
</p>

<sub>Screenshots are made with made-up chat by `tools/screenshots.py`.</sub>

## What it won't do

- Automate anything. Every line, emote or command is one tap from you. No auto-replies, repeats or macros, and nothing is sent on a timer or in reaction to chat. Mentions only highlight, and the VNM countdown only shows on your phone.
- Take game actions. `/ma`, `/ja`, `/ws`, `/item`, `/attack`, `/follow`, targeting and movement are blocked, and so are target tokens like `<st>` in a chat line.
- Use `/yell`.
- Split messages. One tap sends one line of 130 bytes at most, counted on the whole typed line (so about 127 letters on a linkshell, fewer for a tell or Japanese text), and no more than one line per second.
- Read the combat log.
- Read other addons. Lines they print are ignored, the ventures addon's included.
- Send your chat anywhere but your phone. There's no cloud or outside server. Outside pages only open when you choose them: a BG-Wiki search (an item, or any auto-translate if you turn that on), or a web address from chat after you pick Open and confirm.

What it can send is a fixed list: `/l`, `/l2`, `/p`, `/t`, `/s`, `/sh`, the stock emotes, and the `!` commands in [`bridge/commands.json`](bridge/commands.json). The bridge checks every line, and the addon checks it again against the same list right before typing it. The addon's check is `allowed()` in [`phonechat.lua`](addon/phonechat/phonechat.lua).

## Install

Download a zip from [Releases](../../releases): v1.1.3 (the current one, waiting on approval) or v1.1.0 (the approved one). It's under Assets; the "Source code" downloads are the whole repo, not the addon.

### Steam Deck

1. In the CatsEye launcher, use Add New Addon, pick the zip and turn it on.
2. Start the game and type `/pchat`. Click **Start** in the phonechatXI window, and tick **Start with the game** to skip this next time.
3. Scan the QR code with your phone's camera and open the link. In Safari, tap Share, then Add to Home Screen.

The bridge runs in the background; the `/pchat` window shows whether it's on. It's copied to `~/phonechat/` (`/home/deck/phonechat/`) the first time it starts. To run it from Desktop Mode, use the phonechatXI Bridge launcher in that folder.

### Windows

1. Install Python 3 from [python.org](https://www.python.org/downloads/) (any version from 3.7 up). Say yes when it offers to add Python to your PATH. Then close and reopen the CatsEye launcher, so the game sees Python.
2. In the CatsEye launcher, use Add New Addon, pick the zip and turn it on.
3. In game, type `/pchat` and click **Start**. A small "phonechatXI bridge" window opens minimized next to the game. That's the bridge; leave it open. If Windows asks about the firewall, allow private networks.
4. Scan the QR code in the phonechatXI window with your phone's camera, then add the page to your Home Screen.

The addon puts the bridge in `<Ashita>\config\addons\phonechat\` (on VanaCore, `<VanaCore>\config\addons\phonechat\`), so you never move files by hand. Ashita and VanaCore each keep their own copy and phone link.

### VanaCore

phonechatXI works with VanaCore. Install it through the CatsEye launcher (Add New Addon, as above), and VanaCore runs it through its Ashita support. Start, the QR, chat and replies all work the same.

You can't install it through VanaCore's own addon installer or the VanaStore (as of December 2026). VanaCore packages only carry the files a game addon is made of, and phonechatXI comes with a small Python program, the bridge, that runs next to the game and serves the page your phone opens.

### Updating

1. Close the game.
2. In the CatsEye launcher, use Add New Addon and pick the new zip. It replaces the old one.
3. Start the game and the bridge as usual. The bridge updates itself.

Updating doesn't lose anything, because your link, settings and saved tells are kept outside the addon folder, in the phonechat folder (`~/phonechat/` on the Deck, `<Ashita>\config\addons\phonechat\` or VanaCore's on Windows). If the phone page was open during the update, it shows "phonechatXI was updated" with a Reload button. From 1.1.2 on, the bridge also keeps one copy of your settings from before each update (Settings > Backup > Restore). For a new Home Screen icon, remove the shortcut and add it again.

If an older bridge is still running (for example, started from Desktop Mode), the addon tells you a newer one came with the update. Run `/pchat stop`, then `/pchat start`.

### Uninstall

1. In game, `/pchat stop`. Then turn the addon off in the launcher.
2. Delete the phonechat folder: `~/phonechat/` on the Deck, `<Ashita>\config\addons\phonechat\` on Windows (`<VanaCore>\config\addons\phonechat\` on VanaCore).
3. Remove the shortcut from your Home Screen.

## In-game commands

| Command | |
|---|---|
| `/pchat` | Opens the phonechatXI window: start and stop, QR code, new phone link, settings. Same as `/pchat config`. |
| `/pchat help` | Prints bridge status, your phone link and these commands. |
| `/pchat start`, `/pchat stop` | Starts or stops the bridge. |
| `/pchat url` | Prints the phone link. |
| `/pchat newlink` | Makes a new phone link, for when someone saw your link or QR. The old one stops working right away. You can also click **New phone link** twice in the `/pchat` window. Then scan the new QR, check that chat connects, and replace your Home Screen shortcut. Updates don't need a new link. |
| `/pchat debug` | Turns the debug log on or off: every line the game shows, with its mode number, in `debug-<Character>.log` in the phonechat folder (2 MB at most, plus one older copy). It includes other players' chat, so share it privately. Your phone link is left out. |
| `/pchat server` | Shows which server phonechatXI is set to. `/pchat server other` for any server that isn't CatsEyeXI, `/pchat server catseye` to go back. Also in the `/pchat` window. |

`/pcxi` and `/phonechat` work too.

## Other servers

phonechatXI is made for CatsEyeXI and set to it by default. If you play somewhere else and your server allows it, set it to Other server with `/pchat server other`. That only turns things off, it never adds anything:

- No `!` server commands. The Server tab is hidden, and the addon and the bridge both refuse to send one.
- No CatsEye-only alerts: Populox ventures, Party Finder ads and Summit of the Stars.

Chat, tells, emotes, mentions, bazaar visits and everything else on the phone work the same. Check your server's rules on addons first. Only CatsEyeXI has reviewed phonechatXI, and other servers aren't tested.

## How it works

```
game  ->  addon  ->  feed file    ->  bridge  ->  phone
phone ->  bridge ->  outbox file  ->  addon   ->  chat (one line per tap)
```

Lines you send go through Ashita's command queue, the same as typing them yourself. No packet injection.

The bridge lives in the phonechat folder. On the Deck it's a Linux program, so it can't run from inside the game's folders. Keeping it separate also means addon updates don't reset your phone link.

On Windows the bridge window shows your phone link and notes when the game or a phone connects. On the Deck it runs in the background and writes to `~/phonechat/bridge.log`. `/pchat stop` turns it off, and on Windows closing its window does too.

If the game closes or freezes, or the addon is unloaded, the bridge window and the phone say so after 10 seconds, and the bridge closes itself 90 seconds later unless the game comes back. Time the computer spends asleep doesn't count. A bridge that has never seen the game, like one started from Desktop Mode, stays open.

## Limits

- No push notifications. A page on your home network can't send them, so your phone won't buzz for tells.
- Safari pauses the page when the phone locks or you switch apps. It catches up when you come back, as long as the bridge kept running.
- The screen sleeps on its normal timer. Raise Auto-Lock in iPhone Settings to keep it on longer.
- If your router gives your Deck or PC a new address, the saved link breaks. You don't need a new link: scan the QR code again and remake the shortcut, or reserve an address for it in your router (a DHCP reservation).
- One character at a time. If you dual-box, run phonechat on one character only. While it's running on two, sending pauses so a line can't come from the wrong one. Unload it on the other character with `/addon unload phonechat` and sending resumes a few seconds later.
- No emoji in game. A few common ones turn into text as you type; any others get a note above the box and are left out.
- Home Wi-Fi only. The link and chat aren't encrypted, so on public Wi-Fi anyone on the network could see them, and anyone with your link could read and send.

## Troubleshooting

| Problem | Fix |
|---|---|
| Phone says "Can't reach the bridge" or "Bridge offline" | Check the phone is on the same Wi-Fi and the bridge is on (`/pchat`). If your Deck or PC got a new address, scan the QR code again. On Windows, allow Python through the firewall on private networks. |
| Bridge won't start on the Deck | The `/pchat` window shows the error. The full log is `~/phonechat/bridge.log`. |
| Bridge won't start on Windows | The bridge window says why. Usually Python isn't installed or isn't on PATH. After installing it, close and reopen the CatsEye launcher so the game sees it. |
| "Port ... is already in use" | Another bridge is already running. `/pchat stop`, then `/pchat start`. On Windows you can also close the old bridge window. |
| Phone says "Waiting for the game" | Log in with the addon on. `/pchat` should open its window; if it doesn't, turn the addon on in the launcher. If you're logged in and it still waits, the bridge is watching a different folder: close the bridge and start it again from the game with `/pchat start`. |
| Phone says "No response from the game" | The game closed or froze, or the addon was unloaded. The bridge closes itself about 90 seconds later unless the game comes back (this is normal after quitting the game). |
| A line says "The game didn't confirm this one" | The game didn't echo it back within a few seconds. Check in game before sending it again. **Edit** puts the text back in the box. |
| A line shows a red error from the game | The game rejected it, usually a tell to someone offline or a party line with no party. The phone shows the game's own message. |
| "Sending is paused" | phonechat is running on two of your characters. Log one out, or unload it there with `/addon unload phonechat`. Sending resumes a few seconds later. |
| "Emotes and ! commands have their own tabs" | Chat lines can't start with `/` or `!` (apart from a lone `/`, `!`, `!!` or `!?`). Use the Emotes or Server tab. |
| Someone saw your link or QR code | Make a new link with `/pchat newlink` (see [In-game commands](#in-game-commands)). Deleting a shortcut alone doesn't stop the old link. |
| Top of the page is blurry in the Home Screen app (iOS 26 or later) | Remove the Home Screen shortcut and add it again from Safari. iOS keeps the old status bar setting until you do. |
| Page says "This link was replaced" | Scan the new QR code, then replace your Home Screen shortcut. |
| Something else | In Settings, tap Copy details and paste it into a [bug report](../../issues/new/choose) or the phonechatXI thread on the CatsEyeXI Discord. |

## Privacy

- The bridge holds chat in memory, which clears when it stops. Chat also passes through a feed file, and lines you send through an outbox file, both in the phonechat folder. Both are emptied the next time the bridge starts, and the addon empties the feed file when it loads.
- Tells are saved only if you turn on Save tells (Settings > Chat): the last 50 lines per person, on the bridge, deleted with Delete next to Saved tells. No other chat is saved.
- Phone settings (views, colors, skins, favorites) are saved on the bridge in `phone-settings.json`, so a new shortcut picks them up. No chat goes in that file.
- Your mention names, read tells, last tell recipient and cleared alerts stay on the phone only. They're never sent to the bridge or exported, so type your name again on a new phone or shortcut.
- `/pchat debug` is for bug reports and is off by default. While it's on, the addon writes every line the game shows to `debug-<Character>.log` in the phonechat folder, including combat, linkshell and tells. That file is never sent anywhere, stops at 2 MB (plus one older copy), and is yours to delete. Turn debug off when you're done.
- Anyone on your Wi-Fi with your link can read and send, so keep it to yourself.
- Unsent text in the message box stays in the open page only. It's never saved or sent on its own.

## About the code

I built this with Claude. I designed it and tested every feature myself, and I've gone through the parts that decide what gets sent, but Claude wrote most of the code and I'm not a programmer by trade. I plan to use it daily and keep it working on CatsEye. If a server or Ashita update breaks it, I'll fix it when I can, but I can't promise how fast. It's all open source, so anyone can read it or pick it up.

### If you change it or fork it

You're welcome to. Please:

- **Test off the live server.** [`tools/`](tools) has a fake chat session and a replay of real `/pchat debug` logs, so you can run the addon and bridge without the game.
- **Get new features reviewed.** If your version reads or sends anything new, or does anything on its own, it's a new addon. Give it its own name and submit it to CatsEyeXI staff through a GM ticket before using it in game.
- **Approval doesn't carry over.** It covers the versions staff reviewed from this repo, not changed copies.

Not sure if a change counts? Ask staff first.

## Bugs and requests

phonechatXI is for chat: reading it on your phone and typing messages without fighting a controller. The emotes and server commands are there because staff reviewed them with 1.0.0. The command list only grows with read-only commands from the server's own list, like `!moolix`. There are no plans for other commands, addon controls or macros unless CatsEyeXI staff ask for them.

- Bugs: open a [bug report](../../issues/new/choose) or post in the phonechatXI thread on the CatsEyeXI Discord, and paste the text from Settings, Copy details. It doesn't include your phone link or any chat.
- Phone bugs come first. Something that only happens in a desktop or tablet browser may wait, so say which device and browser you're on.
- I read requests, but most of my time goes to bugs, so no promises on timing. Anything that changes what it reads from the game or sends to it needs CatsEyeXI staff review first.

## Credits

- Built by Charta with Claude.
- `bridge/qrcode.js` is [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase (MIT).
- The in-game QR code uses [luaqrcode](https://github.com/speedata/luaqrcode) by speedata (BSD-3), in `addon/phonechat/qrencode.lua`.
- Yunas skin: Based on YunaUI by Yunas - https://github.com/YunasXI/yunaui
  Used with his OK. It's unofficial, so send any issues to Charta, not Yunas. It copies the look only and uses none of YunaUI's code or images.
- Fonts: Cinzel, Atkinson Hyperlegible and JetBrains Mono on the phone page, and Cormorant SC in the logo image, all under the SIL Open Font License. TeX Gyre Adventor, used in the Yunas skin, is under the GUST Font License; the two files are the originals repacked as WOFF2 (compressed, nothing removed or redrawn). License files for the bundled fonts are in `bridge/fonts/`.
- The server command list and the game mode icons come from the [CatsEyeXI Commands](https://www.bg-wiki.com/ffxi/CatsEyeXI_Commands) page on BG-Wiki and the server's patch notes (as of November 2026).
