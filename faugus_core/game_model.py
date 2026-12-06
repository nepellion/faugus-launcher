"""Shared game data model used by both the GTK launcher and the CLI."""

import re

GAME_FIELDS = [
    "gameid", "title", "path", "prefix",
    "launch_arguments", "game_arguments",
    "mangohud", "gamemode", "sdl_enabled",
    "runner",
    "addapp_enabled", "addapp", "addapp_bat", "addapp_delay", "addapp_first",
    "cover",
    "lossless_enabled", "lossless_multiplier", "lossless_flow",
    "lossless_performance", "lossless_hdr", "lossless_present",
    "playtime", "hidden", "no_sleep", "category", "icon",
    "steamgriddb_id", "pre_launch", "post_launch",
    "steam_user", "disable_umu", "runtime", "last_played", "discord_rpc",
    "epic_app", "epic_library", "gog_app", "gog_library",
    "wayland", "wow64", "gpu", "cloud_saves",
]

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


class Game:
    def __init__(
        self,
        gameid,
        title,
        path,
        prefix,
        launch_arguments,
        game_arguments,
        mangohud,
        gamemode,
        sdl_enabled,
        runner,
        addapp_enabled,
        addapp,
        addapp_bat,
        addapp_delay,
        addapp_first,
        cover,
        lossless_enabled,
        lossless_multiplier,
        lossless_flow,
        lossless_performance,
        lossless_hdr,
        lossless_present,
        playtime,
        hidden,
        no_sleep,
        category,
        icon,
        steamgriddb_id="",
        pre_launch="",
        post_launch="",
        steam_user="",
        disable_umu="",
        runtime="",
        last_played="",
        discord_rpc="",
        epic_app="",
        epic_library="",
        gog_app="",
        gog_library="",
        wayland="",
        wow64="",
        gpu="",
        cloud_saves=True,
    ):
        self.gameid = gameid
        self.title = title
        self.path = path
        self.launch_arguments = launch_arguments
        self.game_arguments = game_arguments
        self.mangohud = mangohud
        self.gamemode = gamemode
        self.discord_rpc = discord_rpc
        self.prefix = prefix
        self.sdl_enabled = sdl_enabled
        self.runner = runner
        self.addapp_enabled = addapp_enabled
        self.addapp = addapp
        self.addapp_bat = addapp_bat
        self.addapp_delay = addapp_delay
        self.addapp_first = addapp_first
        self.cover = cover
        self.lossless_enabled = lossless_enabled
        self.lossless_multiplier = lossless_multiplier
        self.lossless_flow = lossless_flow
        self.lossless_performance = lossless_performance
        self.lossless_hdr = lossless_hdr
        self.lossless_present = lossless_present
        self.playtime = playtime
        self.hidden = hidden
        self.no_sleep = no_sleep
        self.category = category
        self.icon = icon
        self.runtime = runtime
        self.steamgriddb_id = steamgriddb_id
        self.pre_launch = pre_launch
        self.post_launch = post_launch
        self.steam_user = steam_user
        self.disable_umu = disable_umu
        self.last_played = last_played
        self.epic_app = epic_app
        self.epic_library = epic_library
        self.gog_app = gog_app
        self.gog_library = gog_library
        self.wayland = wayland
        self.wow64 = wow64
        self.gpu = gpu
        self.cloud_saves = cloud_saves


def game_to_dict(game):
    return {field: getattr(game, field) for field in GAME_FIELDS}


def game_to_save_dict(game):
    return {**game_to_dict(game),
            "mangohud": True if game.mangohud else "",
            "gamemode": True if game.gamemode else "",
            "sdl_enabled": True if game.sdl_enabled else "",
            "discord_rpc": True if game.discord_rpc else "",
            "wayland": True if game.wayland else "",
            "wow64": True if game.wow64 else "",
            "cloud_saves": True if game.cloud_saves else "",
            "addapp_enabled": "addapp_enabled" if game.addapp_enabled else "",
            "disable_umu": True if game.disable_umu else ""}


def prepare_game_kwargs(data):
    defaults = {f: "" for f in GAME_FIELDS}
    defaults.update({"playtime": 0, "hidden": False, "no_sleep": False,
                     "category": False, "cloud_saves": True})
    return {f: data.get(f, defaults[f]) for f in GAME_FIELDS}


def format_title(title):
    title = title.strip().lower()
    title = re.sub(r"[^\w\s-]", "", title)
    title = re.sub(r"\s+", "-", title)
    return title


def unique_gameid(base, existing_ids):
    if not base or base not in existing_ids:
        return base
    n = 2
    while f"{base}-{n}" in existing_ids:
        n += 1
    return f"{base}-{n}"
