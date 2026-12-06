# Faugus
A simple and lightweight app for running Windows games using [UMU-Launcher](https://github.com/Open-Wine-Components/umu-launcher)

### Support the project
<a href='https://ko-fi.com/K3K210EMDU' target='_blank'><img src="https://github.com/Faugus/faugus-launcher/blob/main/assets/ko-fi.png" width="155" height="35"/></a>&nbsp;&nbsp;
<a href='https://www.paypal.com/donate/?business=57PP9DVD3VWAN&no_recurring=0&currency_code=USD' target='_blank'><img src="https://github.com/Faugus/faugus-launcher/blob/main/assets/paypal.png" width="155" height="35"/></a>

# Installation
## Arch-based distributions (AUR)
```
yay -S --noconfirm faugus-launcher
```

## Fedora / Nobara (Copr)
```
sudo dnf -y copr enable faugus/faugus-launcher
sudo dnf -y install faugus-launcher
```

## Debian-based distributions
### PPA (Ubuntu, Mint, KDE Neon...)
```
sudo dpkg --add-architecture i386
sudo add-apt-repository -y ppa:faugus/faugus-launcher
sudo apt update
sudo apt install -y faugus-launcher
```
### .deb package
```
sudo dpkg --add-architecture i386
sudo apt update
sudo apt install -y wget
mkdir -p ~/faugus-launcher
wget -P ~/faugus-launcher https://github.com/Faugus/faugus-launcher/releases/download/2.6.3/faugus-launcher_2.6.3-1_all.deb
sudo apt install -y ~/faugus-launcher/*.deb
sudo rm -r ~/faugus-launcher
```

## [Flatpak](https://flathub.org/apps/io.github.Faugus.faugus-launcher)
### Installation:
```
flatpak install flathub io.github.Faugus.faugus-launcher
```
### Running:
```
flatpak run io.github.Faugus.faugus-launcher
```
### MangoHud installation:
```
flatpak install org.freedesktop.Platform.VulkanLayer.MangoHud/x86_64/26.08
```
### Important permissions:
```
# Allow Faugus Launcher to detect Steam users and games
sudo flatpak override io.github.Faugus.faugus-launcher --filesystem=~/.var/app/com.valvesoftware.Steam/
sudo flatpak override io.github.Faugus.faugus-launcher --talk-name=org.freedesktop.Flatpak

# Allow Steam to run Faugus Launcher shortcuts
sudo flatpak override com.valvesoftware.Steam --talk-name=org.freedesktop.Flatpak

# Allow Steam to see Faugus Launcher games icons
sudo flatpak override com.valvesoftware.Steam --filesystem=~/.var/app/io.github.Faugus.faugus-launcher/config/faugus-launcher/
sudo flatpak override com.valvesoftware.Steam --filesystem=~/.config/faugus-launcher/
```

## Build from source
```
meson setup builddir --prefix=/usr
cd builddir
ninja
sudo ninja install
```
### Dependencies:
```
meson ninja pygobject requests pillow vdf psutil icoextract gtk4 libadwaita libmanette webkitgtk-6.0
```

# Usage
[![YouTube](http://i.ytimg.com/vi/Ay6C2f55Pc8/hqdefault.jpg)](https://www.youtube.com/watch?v=Ay6C2f55Pc8)

## Command line

`faugus-launcher-cli` manages the same games as the launcher window. Games are
written to the same `games.json` file, and categories are shared with the UI.

```sh
# Windows game (Proton)
faugus-launcher-cli game add win "My Game" \
    --path "$HOME/Games/My Game/game.exe" \
    -c Action -c "Action RPG"

# Native Linux game
faugus-launcher-cli game add linux "Native Game" \
    --path /usr/bin/native-game \
    --runtime umu-steamrt4 -c Indie

# Steam game (the path is the Steam App ID)
faugus-launcher-cli game add steam "Steam Game" --path 123456

# Store launchers (the executable is derived from the prefix automatically)
faugus-launcher-cli game add gog "GOG Galaxy"

# Manage entries
faugus-launcher-cli game list
faugus-launcher-cli game show "My Game"
faugus-launcher-cli game edit "My Game" --runner "Proton-GE Latest" --gamemode
faugus-launcher-cli game run "My Game"
faugus-launcher-cli game remove "My Game" --remove-prefix --yes
```

Supported types: `win`/`windows`, `linux`/`native`, `steam`, `egs`/`epic`,
`amazon`, `battle`, `ea`, `gog`, `rockstar`, `ubisoft` and `wargaming`.
Windows, Linux, Steam and Epic games require `--path`. Steam and Epic use their
App ID. The remaining launcher types can derive it from `--prefix`; the CLI only
creates the entry, so use the UI once to install the launcher itself if the
prefix is still empty.

When `--prefix` is omitted, the default prefix location from the settings is
used (`<default-prefix>/<game-id>`, matching the UI). MangoHud, GameMode, SDL,
sleep inhibition, Discord RPC, Wayland, WoW64 and the selected GPU default to the
global settings unless overridden with `--mangohud`, `--no-mangohud` and the
corresponding flags.

Add `--desktop-shortcut` and/or `--appmenu-shortcut` to `game add` to create
launcher shortcuts at the same time. Use `faugus-launcher-cli game add --help`
for all available options. The AppImage and `faugus-launcher` wrapper also accept
the same commands after `--cli`.

# Information
### Default prefixes location
```
~/Faugus/
```

### Protons location
```
~/.local/share/Steam/compatibilitytools.d/
```

### Themes location
Native and Flatpak.
```
~/.themes
```
Native. Flatpak needs permission.
```
~/.local/share/themes
```
```
sudo flatpak override io.github.Faugus.faugus-launcher --filesystem=xdg-data/themes:ro
```

Native only.
```
/usr/share/themes
```

### GitHub API limit
The Proton Manager and the "Latest" runners look up releases through the GitHub API, which allows 60 requests an hour without a token. Set `GITHUB_TOKEN` in the environment Faugus starts with (not in Global Environment Variables) to a GitHub access token to raise this to 5,000 an hour. A fine-grained token with no permissions is enough.

### Gamepad mapping
| Action        | Playstation | Xbox     |
|---------------|-------------|----------|
| Confirm       | Cross       | A        |
| Cancel        | Circle      | B        |
| Game menu     | Triangle    | Y        |
| Kill          | Square      | X        |
| Add game/app  | L1          | LB       |
| Settings      | R1          | RB       |
| Power options | Options     | Menu     |

# Translations
[![Translation status](https://hosted.weblate.org/widget/faugus-launcher/faugus-launcher/svg-badge.svg)](https://hosted.weblate.org/engage/faugus-launcher/)

Translations are managed on [Weblate](https://hosted.weblate.org/projects/faugus-launcher/faugus-launcher/) — Sign in, pick your language, and translate directly in the browser.

# Screenshots

<details>
<summary><b>Main window</b></summary>
<br>

**List**
<br><img src="screenshots/main-list.png">

**Grid**
<br><img src="screenshots/main-grid.png">

**Covers**
<br><img src="screenshots/main-covers.png">

**Carrousel**
<br><img src="screenshots/main-carrousel.png">

</details>

<details>
<summary><b>Add/Edit game</b></summary>
<br>
<img src="screenshots/add-main.png">&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<img src="screenshots/add-tool.png">
</details>

<details>
<summary><b>Settings</b></summary>
<br>
<img src="screenshots/settings-general.png">
<br>
<img src="screenshots/settings-interface.png">
</details>

<details>
<summary><b>Proton Manager</b></summary>
<br>
<img src="screenshots/proton-manager.png">
</details>
