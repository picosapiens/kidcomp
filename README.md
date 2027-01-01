# KidComp software suite #

This is a set of simple software apps meant to minimize friction for very young users not having much computer experience. Introductory mini games ```kidsmouse.py``` and ```kidskeyboard.py``` introduce basic mouse and keyboard usage. Other apps are meant to be useful tools and utilities (speaking calculator, word processor, speaking dictionary, speaking encyclopedia, story writer, paint. It was developed for use on a low-spec, 32-bit AntiX Linux machine but should work on other systems too.

# Installation #

In Linux:
```
sudo apt install python3 python3-tk python3-pil python3-pil.imagetk kiwix-tools espeak-ng fonts-dejavu-core
python build_story_assets.py
```

In Windows:

Install Python if you haven't already, and then run:
```
py -m pip install fcntl
python build_story_assets.py
```

Also download ```.zim``` files for Simple English Wikipedia (with photos) and Wiktionary into the project directory. The dictionary app will be slow to start up the first time while it processes the zim archive.

# Usage #

Note that you can exit the suite using Ctrl+Shift+Q from the launcher (main menu).

# A note on setup in AntiX Linux #

AntiX Linux is used by the author because of its support for older and low-spec systems. If using the icewm-minimal session type, it ignores most startup files. If you want the launcher to start automatically when the user logs in, you have to put it into the configuration for the session itself. The procedure is something like this:

Click on Menu > Control Centre > Session, and go to User Desktop Session. Add this line after the ```if/fi``` block under ```Disable window manager startup by renaming the startup file if a minimal session was chosen.'''

```(sleep 1 && "/home/user/kidcomp/launcher.py" > /tmp/kids-autostart.log 2>&1) &```

You may also wish to run this so moving the cursor to the bottom edge of the screen never reveals the IceWM taskbar:

```bash
mkdir -p ~/.icewm
echo "ShowTaskBar=0" >> ~/.icewm/prefoverride
```
