# Changelog

Versioning: a patch (like 1.1.1) is fixes, looks, phone-side changes and new `!` commands from the server's own command list. It reads nothing new from the game. A minor version (like 1.2.0) changes what phonechatXI reads from the game, or sends something that isn't on the server's command list, and goes to staff for review first; it isn't released until they sign off.

## 1.1.3 (December 2026)

Bug fixes, a cleaner Settings, and an Edit button for lines that didn't go through. On CatsEyeXI the addon reads and sends exactly what 1.1.2 did. One change with `/pchat server other`: Auction House sales now show there too.

### Fixes
- After the bridge restarted (an update, or `/pchat stop` and `/pchat start`), an open phone page could look connected but show no new chat until you reloaded it. It now picks up again by itself.
- The bridge could close as soon as the computer woke from sleep, because it counted the sleep as the game being gone. Sleep no longer counts.
- Starting a second bridge by accident cleared the chat on your phone. The second one now stops before it touches anything. On Windows, two bridges could also share the same port; they no longer can.
- If you tapped Retry on a failed line and no answer came back, the Retry button stayed, and tapping it again could send the line twice. The line now says to check in game first.
- On slow Wi-Fi, a line you sent could show twice, with one copy stuck on "sending...".
- "No response from the game" could flash for a second when nothing was wrong.
- On Windows, a very long session could show old lines again.
- A web page open on the computer running the bridge could make it replace your phone link. It couldn't read chat or send anything. That's closed.
- If the computer got a new network address while the bridge was running, the QR code in `/pchat` still showed the old one until a restart. It now updates within a few seconds. You still need to scan it again and remake the Home Screen shortcut.
- "Waiting for the game" could stay up for half a minute after chat had started coming in. It now goes away with the first line.
- Item names showed raw braces, like {{Ridill}}, in the Tells list and in search results.
- Tapping Retry on a line in Chat could also aim the box at that line, or open the tell. It only retries now.
- Tapping a button in Settings right after typing in a box did nothing the first time.

### Settings, Server and Alerts
- Settings opens as a short menu: Appearance, Alerts, Chat, Connection, Backup and About. Each row shows what's set now. Connection status, the QR code and Copy details (for bug reports) are on the menu itself. Every setting is still there, with shorter wording, and yours carry over.
- Channel colors have their own page, with the preview on top.
- Alerts shows only the sections that have something in them, newest first. A VNM that's up stays at the top.
- The Server tab no longer repeats your favorites above the box. They're still at the top of the list.

### Unsent lines
- A line that failed, or that the game didn't confirm, has an Edit button. It puts the text back in the box so you don't have to retype it. Nothing is sent until you tap Send, and it never replaces something you're already writing.

### Other servers
- Auction House sales show in Alerts on every server now. With Other server on, 1.1.2 left them out. They come from the same server notices the addon already reads.

## 1.1.2 (November 2026)

Mostly phone-side changes and fixes. A few things change in the addon or what it sends: Auction House sales and Summit of the Stars perk announcements now reach the phone (from the same server notice messages it already reads; no new message mode), the Server tab can send one new command from the server's own list (`!bond`), auto-translate is read one block at a time so items keep their links, the bridge starts properly under VanaCore, and a new Other server setting turns the CatsEye-only parts off for players elsewhere (it only removes; nothing new is read or sent). Everything else it reads and sends is the same as 1.1.1.

### VanaCore
- Works with VanaCore, installed through the CatsEye launcher (VanaCore runs it through its Ashita support). Start in game now works there: under VanaCore it opens `start-bridge.bat` directly (VanaCore's ShellExecute call) instead of through a command line, which VanaCore runs differently and which failed. Under plain Ashita it starts the same way as before.
- It can't go through VanaCore's addon installer or the VanaStore (as of December 2026): VanaCore packages don't carry the Python bridge.
- Behind the scenes, the addon's dozen calls into the game (reading chat, typing a line, the auto-translate parser, your name, file checks, the settings window) now sit in one small table at the top of the addon, with an Ashita and a VanaCore version of each. What it reads and sends is the same either way.

### Other servers
- New `/pchat server` setting (also in the `/pchat` window): CatsEyeXI, the default, or Other server. Other server only turns things off: no `!` server commands (the Server tab is hidden, and the addon and the bridge both refuse them), and no CatsEye-only alerts (Populox ventures, Party Finder ads, Summit of the Stars). Chat, tells, emotes and bazaar visits are unchanged. Nothing new is read or sent on either setting, and CatsEyeXI players see no change.
- The setting is kept in `addon-settings.txt`, which the bridge now reads to know which server you picked. Switching takes effect within a few seconds, and the phone page follows without a reload. Settings > Connection shows which one is on.

### Status bar
- The phone's status bar is black on every skin now, and each skin fades from it into its own background just below. It used to follow the skin, but iOS often kept the old color after a switch.
- The bottom of a tab (like "+ New tell") could sit under the tab bar in the Home Screen app, when iOS settled the bottom safe area after the page had measured the bar. The page now re-measures whenever the bar changes size.
- The little gold caret in Classic and Game appeared the moment a finger touched a row, even when you were only starting to scroll. It now shows on a real tap only.
- Double-tapping a button or skin option no longer zooms the page in, on the chat page or the setup page. Pinch to zoom still works.
- Emote lines now follow the Emotes color: with "Color message text" off they take a tint of it, and with it on they use the exact color you picked. The text-color lightening that keeps lines readable was washing every picked color toward pastel; it now only lightens as far as the skin's own background needs, so a deep purple stays purple. Game's emote color is a little deeper to match the game.

### Search
- A magnifier on the Chat and Tells pages opens Search. Type a name or a word (2 letters or more) and every match shows in one list, newest first, across all your channels: which channel, who said it, when, and the line with the match in gold. Channels you've hidden everywhere in Settings are left out. It shows the newest 100 matches.
- Tap a result to go to that moment. A linkshell, party or other channel line opens that channel with the line in view and a brief highlight; a tell opens that person's conversation the same way. The back button returns to your results.
- While you're looking at older chat, the view stays put and new lines don't move it. "Back to live" under the feed returns to the newest line, and counts what came in meanwhile. Sending a line from there also returns to live.
- Above the results, chips show how many matches each channel has (All, LS1, Party, Tells and so on). Tap one to see only that channel, tap it again for all.
- Search only looks through chat this page has already loaded. Nothing is asked of the game or the bridge and nothing is saved. After a reload that's what the bridge keeps: the last 500 lines each for LS1, LS2 and party, 600 tells, and 300 each for say, shout, unity, yell and Party Finder (times 2 or 4 with Scrollback in Settings). The Search page says how far back it goes.

### Catching up
- A "New" line marks where you left off. It shows on a channel's own page and in a tell conversation (since you last opened it), and in Chat when you come back to the page after 30 seconds or more away. If more came in than fits on screen, the page opens at the "New" line instead of the bottom. It goes away once you send a line from that page.
- Long-press a chat line for a small menu: Copy text, Copy name, and Find that person in chat. Copied item links come out as plain names, without the {{ }}.
- New setting, BG-Wiki for all auto-translate (off by default). Turn it on and every auto-translate in a line, not just item links, gets a "Search BG-Wiki for" row when you hold the line: weapon skills, places, NPCs. They're all treated the same, so phrases like Thank you get a search too.
- Auction House sales ("Your 'Item' has sold to Name for 7000 gil!") show in Alerts under Auction House, not in chat. **This is a change in what reaches the phone:** it comes from the same server notice messages the addon already reads for Party Finder and bazaar visits, matched by its text; no new message type is read.
- Summit of the Stars announcements ("A new Summit of the Stars perk is now active: ...", and "... has selected a new universal bonus." with its "Active Bonus: ..." line) show with the server notices in Alerts. Same as AH sales: from the server notice messages the addon already reads, matched by their text; no new message mode.
- Server tab: new `!bond` (your standing with your Adventuring Fellow), from the server's November 2026 patch notes.
- Every `!` command now asks before it sends, including one you type in the Server box. Before, a typed info command (like `!bond`) sent straight away. The bridge enforces this too. The CONFIRM tag on action commands is gone, since every command asks now; they stay listed under Actions.
- Web addresses in chat can be opened. They still show as plain text and do nothing on a tap. Long-press the line: each address (up to 3) gets an "Open <site>" row. It always asks first ("Leaving phonechatXI"), showing the site name in bold and the full address with a Copy button, and a one-line reminder to check the site name and not enter a password on a link from chat. Only http, https and www. addresses are offered, and never ones with a login in the address (a common phishing trick). Look-alike names with accented letters show in their raw "xn--" form.
- Item links (`{{Item}}`) in chat no longer open BG-Wiki on a tap, because a tap on a line means reply and the small link was easy to hit by mistake. Long-press the line instead: each item gets a "Search BG-Wiki for ..." row. On a computer, clicking an item still opens BG-Wiki, and so does tapping one in a message of the day or a notice. A short tap still replies as before. On a computer, select text with the mouse as usual.
- A one-time tip on touch screens: "Hold a line to copy it, look up items or open links." Got it hides it for good.
- Tap a mention in Alerts to go to that moment in chat, the same as a search result. The newest mention is at the top, so it's one tap to your last one. Back returns to Alerts.

### Settings across updates
- Your settings still carry over by themselves. After an update the phone now says so once: "Updated to 1.1.2. Your settings were kept.", with OK and Start fresh.
- The first time a new version starts, the bridge keeps a copy of your phone settings as they were before the update. Settings > Backup shows "Before the last update" with a Restore button when there's a copy. It's one copy, replaced at the next update, kept in the phonechat folder next to the settings.
- "Reset settings" in Settings > Backup goes back to how a new install starts. Your mention names stay, and saved tells and your phone link aren't touched.

### Looks
- A new skin, Game. It looks like the game's own chat log: a black outline on the text, framed windows with a thin light edge and square corners. It prints names the way the game does (<Name> for linkshells, (Name) for party, Name : for the rest) and is always compact (no Density row), shipping with inline times and colored message text.
- Each skin now keeps its own look. Change font, density, times, message text color or channel colors and it's saved to the skin you're on; switch skins and each comes back the way you left it. A dot marks a skin you've changed, and "Reset <skin> to default" puts it back how it shipped. Text size, clock and scrollback stay the same on every skin. Your current settings carry over to the skin you have on now.
- A preview at the top of Appearance shows a few sample lines and redraws as you change things, in place of the old descriptions.
- New Times setting (On / Off in the comfortable layout, where the time sits on the name row): Column (as before), Inline (a small time at the right end of the first line of each minute, so lines use the full width) or Off (the exact time is still in the long-press menu). Game ships with Inline.
- Zone changes are in bold, so they no longer look like a time line.
- When a new line joins a run of lines from the same person, only that line fades in. Before, the whole run flashed again.
- Onyx is now called Night in the skin list. It's the same plain black look, and your saved choice carries over.
- Night is now the lights-off skin, for a dark room next to the game: true black, off-white text, channel colors and gold dimmed so nothing glares, and Classic's colored channel bar on the left of each line. Skin order in Settings: Classic, Night, Game, Yunas.
- Linkshell lines in chat: the compact layout shows the game's own [1] and [2] tags (on Game they read [1]<Name>, as in the game), so the two linkshells can't be confused. The comfortable layout keeps the linkpearl.
- New linkpearl icon everywhere it appears (chat, channel buttons, the send picker, Search, the hold menu, Settings, Alerts), drawn from the game's linkpearl: the linkshell's color with a lit rim, a soft highlight, a faint pink-violet sheen and a thin dark edge. It follows any color you pick. Game keeps its flat pearls; the header logo is unchanged.
- Auto-translate braces now look like the game on every skin: green open brace, red close brace, and the words keep the line's color. Items and phrases match.
- Midnight is no longer in the skin list. Nothing was removed: if you already have it selected it stays, and it shows in the list for you.
- Text size has two more steps, XS and XL (Settings > Appearance). S, M and L are unchanged, so your current size stays as it is.
- Compact layout: the time shows once per minute. Lines in the same minute as the one above keep the column but leave the time out.
- While the keyboard is up in Chat or on a channel's page, the title row, view tabs, filter chips and pinned message of the day hide so more chat fits above the keys. They come back when the keyboard closes. Warnings such as "Bridge offline" stay.
- The two Yunas skin fonts ship as WOFF2, not .otf. They're the same fonts with every character kept, and the phone has about 200 KB less to load the first time you pick Yunas.

### First-time use
- The quick filter row (LS1, LS2, Party and so on) is off on a new install. Turn it on in Edit view if you want it. If you already had it on, it stays on.
- Yell is on in the All view on a new install. If you already had it off, it stays off.
- Settings no longer has a Channels list. Each view picks its own channels in Edit view, so there were two places to do the same thing. If you had switched a channel off in Settings, it's switched off in your views instead, so nothing comes back.
- Alerts: the Mentions and Notices titles line up with Ventures and the cards. They sat a little to the right.
- Search help is three short lines. The line about how far back it covers keeps the time together, so it no longer breaks in the middle of "Today 4:55 PM".

### Fixes
- On iPhone, the Home Screen app's status bar now matches the skin. It stayed in Midnight's color on Onyx, Yunas and Classic. It is also set from your saved skin as the app opens, so it no longer starts in the wrong color.
- A request to the bridge that gets no answer now gives up after 10 seconds (sending, and with this release reading settings too). Before, one hung request could leave sending stuck until you reloaded the page. The message says to check the chat before sending again, because the bridge may have got the line.
- Retry keeps the failed line on screen until the bridge accepts the new send. Before, it removed the line first, so if the retry failed too, the text was gone.
- Changing Save tells or Scrollback, or clearing saved tells, now says so if the bridge doesn't answer.
- An auto-translate item that follows one the addon can't read keeps its BG-Wiki link (each auto-translate is now matched to its own type).
- AH sales are only taken from server notices, never from the reply to a ! command you sent.
- Long item names with an apostrophe or ampersand keep their BG-Wiki link.
- Switching chat views no longer fades in lines as if they were new, and zone or system lines no longer make the line above them fade.
- A watched name that matches an HTML code word (like "amp") no longer garbles messages with & or quotes in them.
- The bridge's local setup page escapes the folder path it shows.
- A card you hid in Alerts (AH sale, bazaar visit, notice) could hide a different, new card after the bridge restarted. Hidden cards are now matched by their time and text, and hidden ones no longer light up the Alerts badge.
- The Links filter shows exactly the lines whose addresses you can open from the hold menu.
- Copy text strips the braces from long item names too.
- Hidden Alerts cards are remembered as a short code made from the message, not its text, so no notice text is kept on the phone.
- Search no longer finds lines from a channel you've switched off in every view.
- "Find <name> in chat" from a tell conversation opens Search on top of it, not behind it.
- Resetting, restoring or importing settings also sets the bridge's Scrollback to match.
- The "New" line still shows when everything on screen is new and older lines are further up.
- A web address ending in a bracket that's part of it (like a Wikipedia page) keeps that bracket.
- The hold menu offers BG-Wiki for long item names too, same as chat.
- Reading settings and restoring a backup give up after 10 seconds too, like sending.
- Importing settings that match a skin's defaults no longer marks the skin as changed.
- The bridge writes its settings backup to a temp file and checks it before replacing the old one, so a failed copy can't leave a broken backup.

## 1.1.1 (November 2026, GitHub only; replaced by 1.1.2)

Fixes, looks and a few phone-side features (your own emoticons, drafts, HVNM cards, the Yunas skin). It reads nothing new and sends the same lines as 1.1.0, plus `!moolix` from the server's command list: one kind of line it now reads less of (the first item under Fixes), and LS1's message of the day is sorted differently.

### Chat and layout
- The message box is full width, with the target, emoticon and send buttons in a small row under it. It grows as you type, up to 4 lines, then scrolls inside itself. Return still sends. A line break you paste in becomes a space.
- Unsent text stays put while you move between pages, switch channels or the connection drops and comes back. Each chat, channel and tell recipient keeps its own draft. Reloading or closing the page clears them. Drafts are never sent on their own and never go in a settings backup. If you keep typing while a send is going through, the new text stays.
- Tells in chat read like the game: `Wren>>` above a tell you got, `>>Wren` above one you sent, and the message on its own line. Before, the arrows were mixed into the message, and who you'd sent a tell to was only inside the text. The compact layout keeps the game's one-line format.
- Every page has the same slim header: Chat, Tells, Emotes and Server, Alerts, Settings.
- The hint in the message box ("Message LS2") is in faded italics, so it doesn't look like typed text.
- "Jump to latest" sits under the feed instead of covering messages.
- The quick filter row (LS1, LS2, Party and so on) can be turned off in Edit view. It's on by default. The separate Filters button is gone.
- View tabs fit their labels.
- Message text is neutral by default. "Color message text" in Settings turns on channel colors for the text too, and dark colors are lightened so they stay readable.
- LS2 is now `#06ED00`. Colors you chose yourself stay as they are. The color picker stays open while new messages arrive.
- A tidier look on every skin: square corners, one window frame, fewer outlines, and gold kept for Send, POP! and the selected tab. Alerts cards lose their inner boxes. CSS only. Yunas keeps its colors, font, glow and gradients.
- A small gold caret, like the game's cursor, marks the current choice in the Send To list, and shows for a moment on a view or setting you've just tapped. The active tab gets a gold line and a lit icon. Sheets open in place instead of sliding up, new lines appear without sliding, and POP! pulses. Tab icons follow the text color.
- After an update, a phone page that was left open shows "phonechatXI was updated" with a Reload button, so it doesn't keep running the old page. It never reloads on its own.
- Running phonechat on two characters still pauses sending, but it now resumes a few seconds after you unload it on one, not about 5 minutes later. Each character's addon writes its own small "still here" file in the phonechat folder (the time and the character name, the same as the shared one), and the bridge pauses only while two of them are fresh. Nothing new is read from the game or sent to it.
- Server tab: new `!moolix` (this week's targets and which ones you've defeated), and `!box store` has its own row, one tap plus the confirm sheet (the bridge already allowed `!box` with a word after it, so nothing new is sendable). The command list is marked as of November 2026. About no longer mentions the 1.1.0 review.
- Home Screen app on iOS 26 and later: the top bar is no longer blurred. iOS blurs the top of a Home Screen web app that draws under the status bar, so the page now starts below a solid status bar in the skin's background color. Remove the Home Screen icon and add it again to get this, because iOS only reads the setting when the icon is added.
- Classic is the skin a new install starts with, and it's first in the Skin list. If you already use phonechatXI, your skin stays as it is.
- Yunas: the glow on a new line is softer and fades out more slowly, and it only shows when chat had been quiet for a few seconds, so busy chat doesn't flicker.
- A tell's conversation keeps your lines on the left with a faint tint, like the main chat, instead of right-aligned.
- Keyboard focus is visible, the message box is labeled for screen readers, and animations stop if your device is set to reduce motion.

### Alerts
- The VNM countdown starts at Populox's first message ("Something is interrupting ventures in these zones...") and runs 10 minutes. The 5 minute warning ("Whatever's stirring... is about to reveal itself...") no longer restarts it. At zero the card shows POP! for a minute, then it's over.
- Each VNM gets its own card, so two or three running at once all show. If only the warning was seen (say you were zoning), the countdown counts back from it, about 4:50 left.
- HVNM announcements get the same cards, with their own timers kept apart from VNM. This only reads text Populox already sends to the phone.

### Message of the day
- LS1's message of the day shows in full. It comes in as a server message, and 1.1.0 pinned only its first line ("LS name: set by"), with the message itself under server notices.
- The pinned message has an × to hide it. A linkshell with no message of the day prints nothing when you switch to it, so the old one used to stay up. A hidden one stays hidden until it changes, even if only its ending changes.
- When a linkshell's message of the day comes in, its old one is cleared first. A server notice arriving in between no longer loses it.

### Settings
- The Classic font is now called "Plain", so it isn't confused with the Classic skin. If you'd picked it, it stays picked.
- The name field shows a made-up example (faded, in italics), so it no longer looks already filled in.
- The :) emoticons are yours to set ("Your emoticons", separated by commas, up to 20). The field starts with the defaults (^^, ^_^, :), ;), :D, :P, XD and <3), so you can add to them, and "Reset to defaults" brings them back. They open as a grid with a red × to close.
- An emoji with no text swap gets a hint above the box ("🤔" not valid, won't appear in game), instead of quietly disappearing from the line.
- A fourth skin, "Yunas": near-black with a violet tint, periwinkle and lavender accents, his pink-to-violet "Yuna" gradient on selected buttons and a pink highlight for mentions, with its own channel colors (colors you picked yourself still win, and Reset colors goes back to the skin's). It uses TeX Gyre Adventor, his AvantGarde-style font, when Font is Readable. It's inspired by Yunas's YunaUI and used with his OK. It's unofficial, so send any issues to Charta, not Yunas. It copies the look only and uses none of YunaUI's code or images, and Settings says so.
- The Party Finder filter is now "PF", with a "looking for members" icon.
- The `/pchat` window has one line under the QR code instead of two paragraphs.
- Shorter help text in Settings. "Your name" is now "Mentions".
- About is shorter and up to date. Settings now shows a Build ID, and Copy debug info includes it.
- Replacing your phone link is explained step by step in the `/pchat` window, on the setup page, in Settings, on the "link was replaced" banner and in the README: scan the new QR, check chat connects, then remove the old Home Screen shortcut and add the new link. Old links stop working. How links are checked is unchanged.
- The QR code in Settings stays black on white even if your browser has a night mode, so it can be scanned.
- A settings change made just before closing the page is no longer lost. The phone's newer copy now wins over an older one on the bridge.

### Fixes
- With a Japanese keyboard, the Enter that confirms a conversion no longer sends the line. You press send (or Enter again) yourself.
- Game messages that aren't chat no longer show up as a line in your chat. The auction house's "You can only place a single item or a set of 12 such items on auction." was one. Only the two failure lines the phone uses (a tell that wasn't received, and "There are no party members.") come through now.
- Bazaar visits in Alerts have an × to clear them. New visits still show.
- A failed tell or party line no longer shows the game's error twice. It's on the failed line only.
- The `/pchat debug` log keeps the previous 2 MB as `debug-<Name>.old.log` when it fills up, instead of starting over.
- The bug report form asks for the Build ID, whether it's a fresh install or an upgrade, and the phone and browser details.

### For testers
- Release checks run automatically on GitHub (`.github/workflows/qc.yml`), and `docs/RELEASE_CHECKLIST.md` lists what to check by hand on a phone before a release. The zip's build ID is a hash of its files. `tools/screenshots.py` retakes the README screenshots from made-up chat.

## 1.1.0 (November 2026)

Reviewed and approved by CatsEyeXI staff. Includes 1.0.1, which was never released on its own.

### Sends

Same list as 1.0.0: `/l`, `/l2`, `/p`, `/t`, `/s`, `/sh`, stock emotes and the CatsEye `!` commands. One tap sends one line, one line per second at most, no automation. A line is at most 130 bytes including the `/l ` or `/t Name ` part (about 127 letters on a linkshell).

Stricter, in both the bridge and the addon:
- Blocked: a `;` followed by a command (`hi ; /wave`), target tokens like `<st>` (`<t>`, `<me>` and calls like `<call14>` still work), and full-width lookalikes are checked like the plain characters, so `！points` is blocked like `!points`.
- Blocked: text the game's chat box can't type, like raw auto-translate bytes.
- The addon checks `!` commands against the same list as the bridge, and refuses a message starting with a space.
- A lone `/` (a wave) and `!`, `!!` or `!?` (reactions) are allowed. Anything else starting with `/` or `!` still isn't.
- A line that shows up twice is typed once.
- Sending pauses while two of your characters are logged in, so a line can't come from the wrong one.

Send status on the phone:
- "Failed" only when the game says so (an offline tell, a party line with no party). If you'd sent tells to two people, it says one of them failed instead of guessing which.
- "Didn't confirm" has no Retry button, so nothing gets sent twice by accident.

### Reads

New:
- "X examines you" (mode 208) and other players' emotes (mode 15), shown with emotes.
- Your own shouts (mode 2, the retail mode; not yet confirmed on CatsEye), so a shout sent from the phone shows as sent. If CatsEye uses another mode, the shout just shows "didn't confirm".
- Replies to a `!` command sent from the phone: the non-chat lines in mode 9 for 10 seconds after it's typed. Shown only in the Server tab.
- Party Finder ads, as their own channel.
- Bazaar visits ("X begins to browse your bazaar"). Shown only if you turn it on.
- The linkshell message of the day, pinned above that linkshell's chat.
- Say lines that are just `!`, `!!` or `!?`. 1.0.0 hid every say line starting with `!` as a server command; now only `!` followed by a letter is hidden.

Ventures: 1.0.0 sent any line mentioning "venture" in mode 9 or the plain system modes to Ventures. 1.1.0 doesn't read those lines. Server messages about ventures show as ordinary server notices, and the Ventures card only shows Populox's VNM alert.

### Addon and setup

- One zip for everyone, installed with the launcher's Add New Addon. The addon copies the bridge into place and starts it (`/pchat start`, `/pchat stop`, or Start with the game). Updates keep your phone link.
- 1.0.0 runs in game on the Steam Deck and on Windows 11 (Ashita, and VanaCore's beta). 1.1.0 was tested offline before review.
- `/pchat` opens a window with the bridge's status, the QR code, New phone link and settings. `/pchat help` lists the commands. `/phonechat` works too.
- The bridge window says what it is (a local relay over your home Wi-Fi), shows your link, and notes when the game or a phone connects.
- The bridge closes itself about 100 seconds after the game is gone. It says so first, in its window and on the phone, and cancels if the game comes back. The addon writes a small local file every 2 seconds for this.
- `/pchat debug` also logs lines other addons print (never sent to the phone). The debug log tops out at 2 MB and never holds your phone link; neither does the Deck's `bridge.log`.
- The bridge ignores requests sent to it under any other web address, so a website you visit can't use your browser to reach it.
- Settings files are checked before use. The addon only puts a folder path made of plain path characters into the command that starts the bridge, and ignores a `dir.txt` that has anything else. The phone checks every value in a saved or imported settings file and falls back to the default for anything unexpected.
- Desktop Mode launcher on the Deck. Test tools and a zip builder in `tools/` (not in the addon zip). GitHub issue templates.
- The Decky plugin is retired; the in-game window replaces it.

### Phone page

- Tabs: Chat, Tells, Emotes, Server and Alerts. Emotes and the `!` commands each get their own tab (they used to share one called Commands).
- Server tab: the full `!` command list with search and stars. Tapping a command asks before it sends, from the list or your starred row. Commands that need more after them, like `!box`, go in the box so you can finish typing. Replies show under the list. The star next to the command box and the separate All commands screen are gone.
- Game modes: icons show which of ACE, CW or WEW a command works in, and an All/ACE/CW/WEW filter tidies the list. It only filters: favorites always show, and any command can still be typed and sent. The mode list lives in `commands.json` and doesn't change what can be sent.
- Ventures shows only Populox's VNM alert (Active with a 10 minute countdown, then Expired). If his line is worded differently, it still shows as plain text. The VNM card and notices can be cleared with ×, which only hides them on the phone.
- Chat scrolling no longer jumps or snaps back. The colored bar always matches the channel, and your own lines have a faint tint.
- Mentions are for your name (up to 3 words) and skip yell and emotes. They save as you type.
- An emoticon row next to the chat box, and emoji turn into text emoticons as you type. Neither sends anything by itself.
- The keyboard no longer capitalizes or autocorrects (both can be turned back on in Settings, Typing). The command box never autocorrects.
- Only real items link out (to a BG-Wiki search). Web addresses in chat are plain text.
- Party Finder ads styled like the game's. 12 or 24-hour clock. Scrollback of 500, 1,000 or 2,000 lines. "Group call bursts" removed.
- Phone settings are also saved on the bridge, with Export and Import. Your mention names, which tells you've read, your last tell target and the notices you cleared stay on the phone: never sent to the bridge or exported, and the bridge removes them from an older settings file when it starts.
- Copy debug info in Settings for bug reports, without the phone link, watch words or any chat.
- Smaller fixes: iPhone keyboard and Home Screen layout, outlined text buttons, a settings gear on every tab, a dismissable Tells banner, a gold cursor in the Classic skin, plainer wording throughout.

### From 1.0.1

- Skins: Midnight (default), Classic (the blue game-window look, with a gold title bar and a ▶ cursor) and Onyx (plain black).
- Fonts: Readable or Classic.
- Tap a name to start a tell, a line to reply on its channel, or a channel icon to open that channel. Nothing sends until you press send.
- Emotes grouped into tiles by mood, plus dances, chair poses and job emotes. Same emotes as before.
- New pearl icon and wordmark.
- Fonts and icons are served by the bridge. Nothing loads from Google Fonts.
- New phone link: making one stops the old link and any open phone pages right away.

## 1.0.0 (October 2026)

First release. Reviewed by CatsEyeXI staff: T1, Sanctioned.
