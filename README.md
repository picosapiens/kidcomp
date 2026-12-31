# KidComp software suite #

This is a set of simple software apps meant to minimize friction for very young users not having much computer experience. Introductory mini games ```kidsmouse.py``` and ```kidskeyboard.py``` introduce basic mouse and keyboard usage. Other apps are meant to be useful tools and utilities (speaking calculator, word processor, speaking dictionary, speaking encyclopedia, story writer, paint. It was developed for use on a low-spec, 32-bit AntiX Linux machine but should work with other Linux distros (and even other operating systems, with a little tweaking).

# Installation #

```
sudo apt install python3 python3-tk python3-pil python3-pil.imagetk kiwix-tools espeak-ng fonts-dejavu-core
python build_story_assets.py
```

# A note on setup in AntiX Linux #

If using the icewm-minimal session type, it ignores most startup files. If you want the launcher to start automatically when the user logs in, you have to put it into the configuration for the session itself. The procedure is something like this:

## 1. Create the Session Wrapper (`/usr/local/bin/start-kids-session`)

Create the startup script (replace `user` with your target username if different):

```bash
sudo nano /usr/local/bin/start-kids-session
```

Add the following contents:

```bash
#!/bin/bash
(sleep 2 && /home/user/kids-launcher.sh >/tmp/kids-autostart.log 2>&1) & exec /usr/bin/icewm-session
```

Make both the session wrapper and launcher script executable:

```bash
sudo chmod +x /usr/local/bin/start-kids-session
chmod +x /home/user/kids-launcher.sh
```

> **Note:** Startup output and any launch errors are logged to `/tmp/kids-autostart.log`.

---

## 2. Create the Xsession Entry (`/usr/share/xsessions/kids.desktop`)

Register the session with the display manager (Slim / Slimski):

```bash
sudo nano /usr/share/xsessions/kids.desktop
```

Add the following `[Desktop Entry]`:

```ini
[Desktop Entry]
Encoding=UTF-8
Name=Kids
Comment=Kid-safe IceWM session
Exec=/usr/local/bin/start-kids-session
Type=Application
```

---

## 3. Register `Kids` in Slim / Slimski (If Needed)

If pressing **`F1`** on the login screen does not automatically list **Kids**, add it to `/etc/slim.conf` (or `/etc/slimski.conf`):

```bash
sudo nano /etc/slim.conf
```

Update the `sessions` line (placing `Kids` first makes it the default session):

```ini
sessions            Kids,minimal-icewm,icewm,fluxbox,jwm
```

*(Optional)* To auto-login directly into the kid account on boot:

```ini
default_user        user
auto_login          yes
```

---

## 4. Hide the IceWM Taskbar (`~/.icewm/prefoverride`)

Run this while logged in as the kid user so moving the cursor to the bottom edge of the screen never reveals the IceWM taskbar:

```bash
mkdir -p ~/.icewm
echo "ShowTaskBar=0" >> ~/.icewm/prefoverride
```

---

## Verification

1. Log out of the current session (`Ctrl+Alt+Backspace` or via the logout menu).
2. At the login prompt, press **`F1`** until **`Kids`** is selected as the session type.
3. Log in — `icewm-session` will start without the taskbar and launch `kids-launcher.sh` after 2 seconds.

