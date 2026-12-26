"""CLI-only glue around the launcher's shared helpers."""

import os
from types import SimpleNamespace

import vdf

from faugus.core import expand_path, game_wm_class
from faugus.path_manager import (
    APP_DIR,
    DESKTOP_DIR,
    FAUGUS_PNG,
    ICONS_DIR,
    appmenu_shortcut_path,
)
from faugus.steam_setup import (
    get_all_shortcut_paths,
    normalize_shortcuts,
    renumber_shortcuts,
)
from faugus.utils import (
    build_desktop_file_content,
    prepare_game_kwargs,
)


LAUNCHER_EXE_PATHS = {
    "amazon": "drive_c/users/steamuser/AppData/Local/Amazon Games/App/Amazon Games.exe",
    "battle": "drive_c/Program Files (x86)/Battle.net/Battle.net.exe",
    "ea": "drive_c/Program Files/Electronic Arts/EA Desktop/EA Desktop/EALauncher.exe",
    "gog": "drive_c/Program Files/GOG Galaxy/GalaxyClient.exe",
    "rockstar": "drive_c/Program Files/Rockstar Games/Launcher/Launcher.exe",
    "ubisoft": "drive_c/Program Files (x86)/Ubisoft/Ubisoft Game Launcher/UbisoftConnect.exe",
    "wargaming": "drive_c/ProgramData/Wargaming.net/GameCenter/wgc.exe",
}

LAUNCHER_DEFAULT_LAUNCH_ARGUMENTS = {
    "amazon": "PROTON_ENABLE_WAYLAND=0",
    "ea": "PROTON_ENABLE_WAYLAND=0",
    "rockstar": "PROTON_ENABLE_WAYLAND=0",
    "ubisoft": "PROTON_ENABLE_WAYLAND=0",
    "battle": "WINE_SIMULATE_WRITECOPY=1\nPROTON_ENABLE_WAYLAND=0",
}


def make_game(data):
    return SimpleNamespace(**prepare_game_kwargs(data))


def write_game_shortcut(game, shortcut, icon_path):
    game_directory = os.path.dirname(expand_path(game.path))
    wm_class = game_wm_class({
        "gameid": game.gameid,
        "runner": game.runner,
        "launch_arguments": game.launch_arguments,
    })
    content = build_desktop_file_content(
        game.title, f'--game {game.gameid}', icon_path, game_directory, wm_class
    )

    os.makedirs(APP_DIR, exist_ok=True)
    os.makedirs(DESKTOP_DIR, exist_ok=True)

    shortcut_path = (
        f"{DESKTOP_DIR}/{game.gameid}.desktop" if shortcut == "desktop"
        else appmenu_shortcut_path(game.gameid)
    )
    with open(shortcut_path, "w") as shortcut_file:
        shortcut_file.write(content)
    os.chmod(shortcut_path, 0o755)
    return shortcut_path


def game_shortcut_icon(gameid):
    icon_path = f"{ICONS_DIR}/{gameid}.png"
    if os.path.exists(icon_path):
        return icon_path
    return FAUGUS_PNG


def remove_steam_shortcut_by_title(title, account_id=None):
    removed = 0

    for path in get_all_shortcut_paths(account_id):
        if not os.path.exists(path):
            continue

        try:
            with open(path, "rb") as f:
                shortcuts = normalize_shortcuts(vdf.binary_load(f))
        except (OSError, SyntaxError, ValueError):
            continue

        entries = shortcuts.get("shortcuts")
        if not isinstance(entries, dict):
            continue

        to_remove = [
            app_id for app_id, game in entries.items()
            if isinstance(game, dict) and game.get("AppName") == title
        ]
        if not to_remove:
            continue

        for app_id in to_remove:
            del entries[app_id]
        renumber_shortcuts(shortcuts)

        try:
            with open(path, "wb") as f:
                vdf.binary_dump(shortcuts, f)
            removed += len(to_remove)
        except OSError:
            pass

    return removed
