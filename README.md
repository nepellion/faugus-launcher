<div align="center">
  <img src="assets/faugus-launcher.svg" width="96" alt="">
  <h1>Faugus</h1>
  <p>A lightweight and minimalist game launcher</p>

  <a href="https://discord.gg/WMYtXdkDy9"><img src="https://img.shields.io/badge/Discord-145374?style=for-the-badge&logo=discord&logoColor=white" height="30" alt="Discord"></a>
  <a href="https://ko-fi.com/K3K210EMDU"><img src="https://img.shields.io/badge/Ko--fi-145374?style=for-the-badge&logo=kofi&logoColor=white" height="30" alt="Ko-fi"></a>
  <a href="https://www.paypal.com/donate/?business=57PP9DVD3VWAN&no_recurring=0&currency_code=USD"><img src="https://img.shields.io/badge/PayPal-145374?style=for-the-badge&logo=paypal&logoColor=white" height="30" alt="PayPal"></a>

  <br>
  <img src="screenshots/main-showcase.png" alt="Showcase">
</div>

## Installation

<details>
<summary><b>Arch (AUR)</b></summary>

```
yay -S --noconfirm faugus-launcher
```

</details>

<details>
<summary><b>Fedora / Nobara (Copr)</b></summary>

```
sudo dnf -y copr enable faugus/faugus-launcher
sudo dnf -y install faugus-launcher
```

</details>

<details>
<summary><b>Ubuntu / Mint / Pop!_OS / Zorin (PPA)</b></summary>

```
sudo dpkg --add-architecture i386
sudo add-apt-repository -y ppa:faugus/faugus-launcher
sudo apt update
sudo apt install -y faugus-launcher
```

</details>

<details>
<summary><b>Debian (.deb)</b></summary>

```
sudo dpkg --add-architecture i386
sudo apt update
sudo apt install -y wget
mkdir -p ~/faugus-launcher
wget -P ~/faugus-launcher https://github.com/Faugus/faugus-launcher/releases/download/2.7.2/faugus-launcher_2.7.2-1_all.deb
sudo apt install -y ~/faugus-launcher/*.deb
sudo rm -r ~/faugus-launcher
```

</details>

<details>
<summary><b>Flatpak</b></summary>

Available on [Flathub](https://flathub.org/apps/io.github.Faugus.faugus-launcher).

```
flatpak install flathub io.github.Faugus.faugus-launcher
flatpak run io.github.Faugus.faugus-launcher
```

</details>

<details>
<summary><b>Build from source</b></summary>

Dependencies:
```
meson ninja pygobject requests pillow vdf psutil icoextract gtk4 libadwaita libmanette webkitgtk-6.0
```

Build:
```
meson setup builddir --prefix=/usr
cd builddir
ninja
sudo ninja install
```

</details>

## Usage

[Watch the video guide](https://www.youtube.com/watch?v=Ay6C2f55Pc8)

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

<details>
<summary><b>Gamepad</b></summary>

| Action        | Playstation | Xbox     |
|---------------|-------------|----------|
| Confirm       | Cross       | A        |
| Cancel        | Circle      | B        |
| Game menu     | Triangle    | Y        |
| Kill          | Square      | X        |
| Add game/app  | L1          | LB       |
| Settings      | R1          | RB       |
| Power options | Options     | Menu     |

</details>

<details>
<summary><b>File locations</b></summary>

| | |
|---|---|
| Prefixes | `~/Faugus/` |
| Protons | `~/.local/share/Steam/compatibilitytools.d/` |
| Themes | `~/.themes` |
| Themes (Flatpak needs permission) | `~/.local/share/themes` |
| Themes (native only) | `/usr/share/themes` |

Flatpak permission for `~/.local/share/themes`:
```
sudo flatpak override io.github.Faugus.faugus-launcher --filesystem=xdg-data/themes:ro
```

</details>

<details>
<summary><b>GitHub API limit</b></summary>

The Proton Manager and the "Latest" runners look up releases through the GitHub API, which allows 60 requests an hour without a token.<br>
Set `GITHUB_TOKEN` in the environment Faugus starts with (not in Global Environment Variables) to a GitHub access token to raise this to 5,000 an hour.<br>
A fine-grained token with no permissions is enough.<br>
https://github.com/settings/personal-access-tokens

</details>

## Screenshots

<table>
  <tr>
    <th>List</th>
    <th>Grid</th>
    <th>Covers</th>
  </tr>
  <tr>
    <td align="center"><img src="screenshots/main-list.png" height="180" alt="List"></td>
    <td align="center"><img src="screenshots/main-grid.png" height="180" alt="Grid"></td>
    <td align="center"><img src="screenshots/main-covers.png" height="180" alt="Covers"></td>
  </tr>
</table>

## Translations

Help translate Faugus on [Weblate](https://hosted.weblate.org/engage/faugus-launcher/).
