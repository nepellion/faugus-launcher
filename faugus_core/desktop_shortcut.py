"""Desktop shortcut helpers shared by the GTK launcher and the CLI."""

import os

from faugus_core.core import expand_path, game_wm_class
from faugus_core.path_manager import (
    APP_DIR,
    DESKTOP_DIR,
    ICONS_DIR,
    IS_FLATPAK,
    LAUNCHER_MODULE_ARGS,
    LAUNCHER_PATH,
    appmenu_shortcut_path,
)


def build_desktop_file_content(title, exec_args, icon_path, working_directory, wm_class=None):
    if IS_FLATPAK:
        exec_line = f'Exec=flatpak run --command={LAUNCHER_PATH} io.github.Faugus.faugus-launcher {LAUNCHER_MODULE_ARGS}{exec_args}\n'
    else:
        exec_line = f'Exec={LAUNCHER_PATH} {LAUNCHER_MODULE_ARGS}{exec_args}\n'

    return (
        f'[Desktop Entry]\n'
        f'Name={title}\n'
        f'{exec_line}'
        f'Icon={icon_path}\n'
        f'Type=Application\n'
        f'Categories=Game;\n'
        f'Path={working_directory}\n'
        + (f'StartupWMClass={wm_class}\n' if wm_class else '')
    )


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

    from faugus_core.path_manager import FAUGUS_PNG
    return FAUGUS_PNG
