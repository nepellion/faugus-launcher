"""Command line interface for Faugus Launcher.

The CLI deliberately reuses the same game model (``faugus_core.game_model``) and JSON
helpers (``faugus_core.core``) as the GTK UI, so games added here show up in the
launcher and are saved to the exact same ``games.json`` file.
"""

import argparse
import json
import os
import shutil
import sys
from datetime import datetime

from faugus_core.config_manager import ConfigManager
from faugus_core.core import expand_path, load_json_file, load_json_file_or_none, save_json_file
from faugus_core.desktop_shortcut import game_shortcut_icon, write_game_shortcut
from faugus_core.game_model import (
    LAUNCHER_DEFAULT_LAUNCH_ARGUMENTS,
    LAUNCHER_EXE_PATHS,
    Game,
    format_title,
    game_to_save_dict,
    prepare_game_kwargs,
    unique_gameid,
)
from faugus_core.path_manager import (
    BANNERS_DIR,
    BACKUP_DIR,
    CATEGORIES_FILE,
    COVERS_DIR,
    CUSTOM_ORDER,
    DESKTOP_DIR,
    FAUGUS_PNG_RASTER,
    GAMES_JSON,
    ICONS_DIR,
    PREFIXES_DIR,
    appmenu_shortcut_path,
)

GAME_TYPE_ALIASES = {
    "win": "windows",
    "windows": "windows",
    "proton": "windows",
    "linux": "linux",
    "native": "linux",
    "steam": "steam",
    "egs": "egs",
    "epic": "egs",
    "amazon": "amazon",
    "battle": "battle",
    "battlenet": "battle",
    "ea": "ea",
    "origin": "ea",
    "gog": "gog",
    "rockstar": "rockstar",
    "ubisoft": "ubisoft",
    "uplay": "ubisoft",
    "wargaming": "wargaming",
}

RUNTIMES = ["umu-steamrt4", "umu-sniper", "umu-soldier", "umu-scout", "disable-runtime"]

DEFAULT_RUNTIME = "umu-steamrt4"


class CliError(Exception):
    """An error that should be shown to the user without a traceback."""


def _truthy(value):
    if value is True:
        return True
    if value is False or value is None:
        return False
    return str(value).strip('"').lower() in ("true", "1", "yes", "on")


def _flag(value, default):
    return default if value is None else value


def _normalize_type(value):
    game_type = GAME_TYPE_ALIASES.get(value.lower())
    if not game_type:
        raise CliError(f"unknown game type '{value}'")
    return game_type


def _load_games():
    games = load_json_file_or_none(GAMES_JSON)
    if games is None:
        raise CliError(f"refusing to modify {GAMES_JSON}: the file could not be read")
    if not isinstance(games, list):
        raise CliError(f"refusing to modify {GAMES_JSON}: expected a JSON list")
    return games


def _load_categories():
    categories = load_json_file(CATEGORIES_FILE, default=[])
    if not isinstance(categories, list):
        return []
    return [str(category).strip() for category in categories if str(category).strip()]


def _save_categories(categories):
    save_json_file(sorted(dict.fromkeys(categories), key=str.lower), CATEGORIES_FILE)


def _resolve_categories(requested):
    """Add requested categories to categories.json and return their canonical names."""
    requested = [name.strip() for name in requested if name and name.strip()]
    if not requested:
        return [], False

    categories = _load_categories()
    existing = {category.casefold(): category for category in categories}
    assigned = []
    changed = False

    for name in requested:
        key = name.casefold()
        canonical = existing.get(key)
        if canonical is None:
            canonical = name
            existing[key] = canonical
            categories.append(canonical)
            changed = True
        if canonical not in assigned:
            assigned.append(canonical)

    if changed:
        _save_categories(categories)
    return assigned, changed


def _record_categories(record):
    raw = record.get("category")
    if isinstance(raw, str):
        return [raw] if raw.strip() else []
    if isinstance(raw, list):
        return [str(category) for category in raw if str(category).strip()]
    return []


def _game_type(record):
    runner = record.get("runner", "")
    if record.get("epic_app"):
        return "egs"
    if runner == "Steam":
        return "steam"
    if runner == "Linux-Native":
        return "linux"

    path = str(record.get("path", ""))
    for launcher, relative_path in LAUNCHER_EXE_PATHS.items():
        if path.endswith(relative_path):
            return launcher
    return "windows"


def _find_game(games, identifier):
    for game in games:
        if game.get("gameid") == identifier:
            return game

    folded = identifier.casefold()
    for game in games:
        if str(game.get("title", "")).casefold() == folded:
            return game

    matches = [
        game for game in games
        if folded in str(game.get("title", "")).casefold()
        or folded in str(game.get("gameid", "")).casefold()
    ]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise CliError(f"no game matches '{identifier}'")

    options = ", ".join(f"{game.get('title')} ({game.get('gameid')})" for game in matches)
    raise CliError(f"'{identifier}' is ambiguous; matches: {options}")


def _default_settings():
    config = ConfigManager().config
    default_prefix = expand_path(config.get("default-prefix", "").strip('"') or PREFIXES_DIR)
    return {
        "default_prefix": default_prefix,
        "mangohud": _truthy(config.get("mangohud", "False")),
        "gamemode": _truthy(config.get("gamemode", "False")),
        "sdl_enabled": _truthy(config.get("sdl-enabled", "False")),
        "no_sleep": _truthy(config.get("no-sleep-enabled", "False")),
        "discord_rpc": _truthy(config.get("discord-rpc-enabled", "False")),
        "wayland": _truthy(config.get("wayland", "False")),
        "wow64": _truthy(config.get("wow64", "False")),
        "gpu": config.get("gpu", "").strip('"'),
    }


def _resolve_prefix(prefix, settings, title_formatted):
    if prefix:
        return os.path.normpath(expand_path(prefix))
    return os.path.normpath(os.path.join(settings["default_prefix"], title_formatted))


def _validate_image(source, label):
    if source and not os.path.isfile(expand_path(source)):
        raise CliError(f"{label} not found: {expand_path(source)}")


def _install_image(source, destination, size=None):
    source = expand_path(source)
    if not os.path.isfile(source):
        raise CliError(f"image not found: {source}")

    os.makedirs(os.path.dirname(destination), exist_ok=True)

    try:
        from PIL import Image
    except ImportError:
        shutil.copyfile(source, destination)
        return destination

    try:
        with Image.open(source) as image:
            image = image.convert("RGBA")
            if size:
                image = image.resize(size, Image.LANCZOS)
            image.save(destination, "PNG")
    except OSError as error:
        raise CliError(f"could not read image '{source}': {error}") from error
    return destination


def _install_icon(gameid, icon):
    destination = os.path.join(ICONS_DIR, f"{gameid}.png")
    if icon:
        return _install_image(icon, destination)
    if os.path.isfile(FAUGUS_PNG_RASTER):
        os.makedirs(ICONS_DIR, exist_ok=True)
        shutil.copyfile(FAUGUS_PNG_RASTER, destination)
        return destination
    return ""


def _install_cover(gameid, cover):
    if not cover:
        return ""
    return _install_image(cover, os.path.join(COVERS_DIR, f"{gameid}.png"), (460, 690))


def _install_banner(gameid, banner):
    if not banner:
        return
    _install_image(banner, os.path.join(BANNERS_DIR, f"{gameid}.png"), (1920, 620))


def _backup_games():
    if not os.path.isfile(GAMES_JSON):
        return

    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_file = os.path.join(BACKUP_DIR, f"games-data-{timestamp}.json")
    shutil.copy2(GAMES_JSON, backup_file)

    backups = sorted(
        name for name in os.listdir(BACKUP_DIR)
        if name.startswith("games-data-") and name.endswith(".json")
    )
    while len(backups) > 20:
        os.remove(os.path.join(BACKUP_DIR, backups.pop(0)))


def _write_games(games):
    _backup_games()
    save_json_file(games, GAMES_JSON)


def _confirm(question):
    if not sys.stdin.isatty():
        raise CliError("this command needs confirmation; pass --yes to run it non-interactively")
    answer = input(f"{question} [y/N] ").strip().lower()
    return answer in ("y", "yes")


def _print_json(data):
    print(json.dumps(data, indent=4, ensure_ascii=False))


def _build_add_game(args, game_type):
    settings = _default_settings()
    title = args.title.strip()
    if not title:
        raise CliError("the game title cannot be empty")

    games = _load_games()
    if any(str(game.get("title", "")).casefold() == title.casefold() for game in games):
        raise CliError(f"'{title}' already exists; choose another title or remove the old game")

    title_formatted = format_title(title)
    if not title_formatted:
        raise CliError("the game title does not produce a valid game ID")

    existing_ids = {game.get("gameid") for game in games if game.get("gameid")}
    gameid = unique_gameid(title_formatted, existing_ids)
    prefix = _resolve_prefix(args.prefix, settings, title_formatted)

    if args.path:
        path = os.path.normpath(expand_path(args.path))
    elif game_type in LAUNCHER_EXE_PATHS:
        path = f"{prefix}/{LAUNCHER_EXE_PATHS[game_type]}"
    else:
        raise CliError(f"--path is required for {game_type} games")

    if game_type == "linux":
        runner = "Linux-Native"
    elif game_type == "steam":
        runner = "Steam"
    else:
        runner = args.runner or "Default"

    launch_arguments = args.launch_arguments
    if launch_arguments is None:
        launch_arguments = LAUNCHER_DEFAULT_LAUNCH_ARGUMENTS.get(game_type, "")

    runtime = args.runtime or DEFAULT_RUNTIME
    disable_umu = True if game_type == "linux" and runtime == "disable-runtime" else ""

    mangohud = _flag(args.mangohud, settings["mangohud"])
    gamemode = _flag(args.gamemode, settings["gamemode"])
    sdl_enabled = _flag(args.sdl, settings["sdl_enabled"])
    no_sleep = True if _flag(args.no_sleep, settings["no_sleep"]) else ""
    discord_rpc = _flag(args.discord_rpc, settings["discord_rpc"])
    wayland = _flag(args.wayland, settings["wayland"]) and game_type != "linux"
    wow64 = _flag(args.wow64, settings["wow64"]) and game_type != "linux"
    gpu = args.gpu if args.gpu is not None else settings["gpu"]

    if game_type == "steam":
        mangohud = gamemode = sdl_enabled = no_sleep = discord_rpc = ""
        wayland = wow64 = gpu = ""

    _validate_image(args.icon, "icon")
    _validate_image(args.cover, "cover")
    _validate_image(args.banner, "banner")

    categories, _ = _resolve_categories(args.category or [])
    icon = _install_icon(gameid, args.icon)
    cover = _install_cover(gameid, args.cover)
    _install_banner(gameid, args.banner)

    game = Game(
        gameid,
        title,
        path,
        prefix,
        launch_arguments,
        args.game_arguments or "",
        mangohud,
        gamemode,
        sdl_enabled,
        runner,
        "",
        "",
        f"{os.path.dirname(expand_path(path))}/faugus-{gameid}.bat",
        "",
        "",
        cover,
        "",
        "",
        "",
        "",
        "",
        "",
        0,
        bool(args.hidden),
        no_sleep,
        categories or False,
        icon,
        pre_launch=args.pre_launch or "",
        post_launch=args.post_launch or "",
        steam_user=(args.steam_user or "") if game_type == "steam" else "",
        disable_umu=disable_umu,
        runtime=runtime,
        discord_rpc=discord_rpc,
        epic_app=path if game_type == "egs" else "",
        epic_library=(args.epic_library or "") if game_type == "egs" else "",
        wayland=wayland,
        wow64=wow64,
        gpu=gpu,
    )

    record = game_to_save_dict(game)
    games.append(record)
    _write_games(games)

    if args.desktop_shortcut or args.appmenu_shortcut:
        icon_path = game_shortcut_icon(gameid)
        if args.desktop_shortcut:
            write_game_shortcut(game, "desktop", icon_path)
        if args.appmenu_shortcut:
            write_game_shortcut(game, "appmenu", icon_path)

    return record


def cmd_game_add(args):
    game_type = _normalize_type(args.type)
    record = _build_add_game(args, game_type)

    if args.json:
        _print_json(record)
    else:
        print(f"Added '{record['title']}' ({record['gameid']}) to {GAMES_JSON}")


def cmd_game_list(args):
    games = _load_games()
    if not args.all:
        games = [game for game in games if not game.get("hidden")]

    if args.category:
        wanted = args.category.casefold()
        games = [
            game for game in games
            if wanted in (category.casefold() for category in _record_categories(game))
        ]

    if args.json:
        _print_json(games)
        return

    if not games:
        print("No games found.")
        return

    rows = [
        (
            str(game.get("gameid", "")),
            str(game.get("title", "")),
            _game_type(game),
            str(game.get("runner", "")),
            ", ".join(_record_categories(game)),
            str(game.get("path", "")),
        )
        for game in games
    ]
    headers = ("ID", "TITLE", "TYPE", "RUNNER", "CATEGORIES", "PATH")
    widths = [
        max(len(headers[index]), *(len(row[index]) for row in rows))
        for index in range(len(headers))
    ]

    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(value.ljust(widths[index]) for index, value in enumerate(row)))


def cmd_game_show(args):
    games = _load_games()
    _print_json(_find_game(games, args.game))


def cmd_game_run(args):
    games = _load_games()
    game = _find_game(games, args.game)
    command = [sys.executable, "-m", "faugus.runner", f"--game={game.get('gameid', '')}"]
    if args.logs:
        command.append("--logs")
    os.execv(sys.executable, command)


def cmd_game_remove(args):
    games = _load_games()
    game = _find_game(games, args.game)
    gameid = str(game.get("gameid", ""))
    title = str(game.get("title", ""))

    if not args.yes and not _confirm(f"Remove '{title}' ({gameid})?"):
        print("Cancelled.")
        return

    prefix = expand_path(str(game.get("prefix", "")))
    others = [
        other for other in games
        if other is not game and prefix and expand_path(str(other.get("prefix", ""))) == prefix
    ]
    if args.remove_prefix and others and not args.force:
        raise CliError(
            f"prefix '{prefix}' is used by {len(others)} other game(s); "
            "pass --force to remove it anyway"
        )

    remaining = [other for other in games if other is not game]
    _write_games(remaining)

    for path in (
        os.path.join(ICONS_DIR, f"{gameid}.png"),
        os.path.join(ICONS_DIR, f"{gameid}.ico"),
        os.path.join(COVERS_DIR, f"{gameid}.png"),
        os.path.join(BANNERS_DIR, f"{gameid}.png"),
        expand_path(str(game.get("addapp_bat", ""))),
    ):
        if path and os.path.isfile(path):
            os.remove(path)

    for path in (f"{DESKTOP_DIR}/{gameid}.desktop", appmenu_shortcut_path(gameid)):
        if os.path.isfile(path):
            os.remove(path)

    from faugus.steam_setup import remove_steam_shortcut_by_title
    remove_steam_shortcut_by_title(title)

    custom_order = load_json_file(CUSTOM_ORDER, default={})
    if isinstance(custom_order, dict) and gameid in custom_order:
        del custom_order[gameid]
        save_json_file(custom_order, CUSTOM_ORDER)

    if args.remove_prefix and prefix and os.path.isdir(prefix):
        try:
            shutil.rmtree(prefix)
        except OSError as error:
            print(f"Warning: could not remove prefix '{prefix}': {error}", file=sys.stderr)

    print(f"Removed '{title}' ({gameid})")


def cmd_game_edit(args):
    games = _load_games()
    game_record = _find_game(games, args.game)
    game = Game(**prepare_game_kwargs(game_record))

    if args.title is not None:
        title = args.title.strip()
        if not title or not format_title(title):
            raise CliError("the game title cannot be empty or contain only punctuation")
        if any(
            other is not game_record
            and str(other.get("title", "")).casefold() == title.casefold()
            for other in games
        ):
            raise CliError(f"'{title}' already exists")
        game.title = title

    if args.path is not None:
        game.path = os.path.normpath(expand_path(args.path))
        game.addapp_bat = f"{os.path.dirname(expand_path(game.path))}/faugus-{game.gameid}.bat"

    if args.prefix is not None:
        game.prefix = os.path.normpath(expand_path(args.prefix))

    if args.runner is not None:
        game.runner = args.runner

    if args.runtime is not None:
        game.runtime = args.runtime

    if game.runner == "Linux-Native":
        game.disable_umu = True if game.runtime == "disable-runtime" else ""
    else:
        game.disable_umu = ""

    for attribute, value in (
        ("launch_arguments", args.launch_arguments),
        ("game_arguments", args.game_arguments),
        ("pre_launch", args.pre_launch),
        ("post_launch", args.post_launch),
        ("steam_user", args.steam_user),
        ("epic_library", args.epic_library),
        ("gpu", args.gpu),
    ):
        if value is not None:
            setattr(game, attribute, value)

    for attribute in ("mangohud", "gamemode", "sdl_enabled", "no_sleep", "discord_rpc", "wayland", "wow64"):
        value = getattr(args, attribute)
        if value is not None:
            setattr(game, attribute, value)

    if args.hidden is not None:
        game.hidden = args.hidden

    if args.clear_categories:
        game.category = False
    elif args.category is not None or args.add_category:
        requested = list(args.category or [])
        if args.add_category:
            requested = _record_categories(game_record) + args.add_category
        categories, _ = _resolve_categories(requested)
        game.category = categories or False

    _validate_image(args.icon, "icon")
    _validate_image(args.cover, "cover")
    _validate_image(args.banner, "banner")

    if args.icon:
        game.icon = _install_icon(game.gameid, args.icon)
    if args.cover:
        game.cover = _install_cover(game.gameid, args.cover)
    if args.banner:
        _install_banner(game.gameid, args.banner)

    index = next(index for index, record in enumerate(games) if record is game_record)
    games[index] = game_to_save_dict(game)
    _write_games(games)

    if os.path.isfile(f"{DESKTOP_DIR}/{game.gameid}.desktop"):
        write_game_shortcut(game, "desktop", game_shortcut_icon(game.gameid))
    if os.path.isfile(appmenu_shortcut_path(game.gameid)):
        write_game_shortcut(game, "appmenu", game_shortcut_icon(game.gameid))

    if args.json:
        _print_json(games[index])
    else:
        print(f"Updated '{games[index].get('title')}' ({games[index].get('gameid')})")


def cmd_category_list(args):
    categories = _load_categories()
    if args.json:
        _print_json(categories)
        return
    if not categories:
        print("No categories found.")
        return
    for category in categories:
        print(category)


def cmd_category_add(args):
    categories, _ = _resolve_categories(args.name)
    for name in categories:
        print(f"Added category '{name}'")


def cmd_category_remove(args):
    name = args.name.strip()
    if not name:
        raise CliError("the category name cannot be empty")

    categories = _load_categories()
    remaining = [category for category in categories if category.casefold() != name.casefold()]
    if len(remaining) == len(categories):
        raise CliError(f"no category named '{name}'")

    if not args.yes and not _confirm(f"Remove category '{name}'?"):
        print("Cancelled.")
        return

    _save_categories(remaining)

    games = _load_games()
    changed = False
    for game in games:
        raw = game.get("category")
        if isinstance(raw, str) and raw.casefold() == name.casefold():
            game.pop("category", None)
            changed = True
        elif isinstance(raw, list):
            filtered = [category for category in raw if str(category).casefold() != name.casefold()]
            if filtered != raw:
                if filtered:
                    game["category"] = filtered
                else:
                    game.pop("category", None)
                changed = True

    if changed:
        _write_games(games)

    print(f"Removed category '{name}'")


def _add_tristate(parser, dest, positive, negative, help_text):
    group = parser.add_mutually_exclusive_group()
    group.add_argument(positive, dest=dest, action="store_true", default=None, help=help_text)
    group.add_argument(negative, dest=dest, action="store_false", help=argparse.SUPPRESS)


def _add_common_add_options(parser):
    parser.add_argument(
        "-p", "--path", "--app-id", "--epic-app", dest="path",
        help="game executable (or app ID for Steam/Epic)",
    )
    parser.add_argument("--prefix", help="Wine prefix directory")
    parser.add_argument("--runner", help="Proton runner (default: Default)")
    parser.add_argument("--runtime", choices=RUNTIMES, help="Linux runtime (default: umu-steamrt4)")
    parser.add_argument("--launch-arguments", help="arguments placed before the executable")
    parser.add_argument("--game-arguments", help="arguments passed to the game")
    parser.add_argument("--pre-launch", help="command to run before the game")
    parser.add_argument("--post-launch", help="command to run after the game")
    parser.add_argument("-c", "--category", action="append", default=[], help="category (repeatable)")
    parser.add_argument("--icon", help="icon image to use")
    parser.add_argument("--cover", help="cover image to use")
    parser.add_argument("--banner", help="banner image to use")
    parser.add_argument("--gpu", help="GPU PCI slot to use")
    parser.add_argument("--steam-user", help="Steam account ID (Steam games only)")
    parser.add_argument("--epic-library", help="Epic library location (Epic games only)")
    parser.add_argument("--desktop-shortcut", action="store_true", help="create a desktop shortcut")
    parser.add_argument("--appmenu-shortcut", action="store_true", help="create an application menu shortcut")
    parser.add_argument("--json", action="store_true", help="print the saved JSON record")

    _add_tristate(parser, "mangohud", "--mangohud", "--no-mangohud", "enable MangoHud")
    _add_tristate(parser, "gamemode", "--gamemode", "--no-gamemode", "enable GameMode")
    _add_tristate(parser, "sdl", "--sdl", "--no-sdl", "enable SDL input")
    _add_tristate(parser, "no_sleep", "--no-sleep", "--sleep", "inhibit system sleep")
    _add_tristate(parser, "discord_rpc", "--discord-rpc", "--no-discord-rpc", "enable Discord RPC")
    _add_tristate(parser, "wayland", "--wayland", "--no-wayland", "enable Wayland")
    _add_tristate(parser, "wow64", "--wow64", "--no-wow64", "enable WoW64")
    _add_tristate(parser, "hidden", "--hidden", "--visible", "hide the game from the launcher")


def _add_common_edit_options(parser):
    parser.add_argument("--title", help="new title")
    parser.add_argument("-p", "--path", "--app-id", "--epic-app", dest="path",
                        help="new executable path or app ID")
    parser.add_argument("--prefix", help="new Wine prefix directory")
    parser.add_argument("--runner", help="new Proton runner")
    parser.add_argument("--runtime", choices=RUNTIMES, help="new Linux runtime")
    parser.add_argument("--launch-arguments", help="new launch arguments")
    parser.add_argument("--game-arguments", help="new game arguments")
    parser.add_argument("--pre-launch", help="new pre-launch command")
    parser.add_argument("--post-launch", help="new post-launch command")
    parser.add_argument("-c", "--category", action="append", default=None,
                        help="replace categories (repeatable)")
    parser.add_argument("--add-category", action="append", default=None,
                        help="add a category without replacing existing ones")
    parser.add_argument("--clear-categories", action="store_true", help="remove all categories")
    parser.add_argument("--icon", help="replace the icon")
    parser.add_argument("--cover", help="replace the cover")
    parser.add_argument("--banner", help="replace the banner")
    parser.add_argument("--gpu", help="new GPU PCI slot")
    parser.add_argument("--steam-user", help="new Steam account ID")
    parser.add_argument("--epic-library", help="new Epic library location")
    parser.add_argument("--json", action="store_true", help="print the updated JSON record")

    _add_tristate(parser, "mangohud", "--mangohud", "--no-mangohud", "enable MangoHud")
    _add_tristate(parser, "gamemode", "--gamemode", "--no-gamemode", "enable GameMode")
    _add_tristate(parser, "sdl_enabled", "--sdl", "--no-sdl", "enable SDL input")
    _add_tristate(parser, "no_sleep", "--no-sleep", "--sleep", "inhibit system sleep")
    _add_tristate(parser, "discord_rpc", "--discord-rpc", "--no-discord-rpc", "enable Discord RPC")
    _add_tristate(parser, "wayland", "--wayland", "--no-wayland", "enable Wayland")
    _add_tristate(parser, "wow64", "--wow64", "--no-wow64", "enable WoW64")
    _add_tristate(parser, "hidden", "--hidden", "--visible", "hide the game from the launcher")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="faugus-launcher-cli",
        description="Manage Faugus Launcher games from the command line.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    game = commands.add_parser("game", aliases=["games"], help="add, list, edit, run or remove games")
    game_commands = game.add_subparsers(dest="game_command", required=True)

    add = game_commands.add_parser(
        "add",
        help="add a game",
        description=(
            "Add a game to games.json. Windows and Linux games require --path; "
            "Steam and Epic games take their app ID as --path. Launcher types such "
            "as amazon, battle, ea, gog, rockstar, ubisoft and wargaming derive "
            "their executable from the prefix when --path is omitted."
        ),
        epilog=(
            "examples:\n"
            "  faugus-launcher-cli game add win 'My Game' --path ~/Games/MyGame/game.exe -c Action\n"
            "  faugus-launcher-cli game add linux 'Native Game' --path /usr/bin/native-game -c Indie\n"
            "  faugus-launcher-cli game add steam 'Steam Game' --path 123456 --steam-user 12345678"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    add.add_argument("type", choices=sorted(GAME_TYPE_ALIASES), help="game type (win, linux, steam, ...)")
    add.add_argument("title", help="game title")
    _add_common_add_options(add)
    add.set_defaults(func=cmd_game_add)

    list_parser = game_commands.add_parser("list", aliases=["ls"], help="list games")
    list_parser.add_argument("-c", "--category", help="only show games in this category")
    list_parser.add_argument("--all", action="store_true", help="include hidden games")
    list_parser.add_argument("--json", action="store_true", help="print raw JSON records")
    list_parser.set_defaults(func=cmd_game_list)

    show = game_commands.add_parser("show", help="show a game's JSON record")
    show.add_argument("game", help="game ID or title")
    show.set_defaults(func=cmd_game_show)

    run = game_commands.add_parser("run", help="run a game")
    run.add_argument("game", help="game ID or title")
    run.add_argument("--logs", action="store_true", help="enable Proton/UMU logs")
    run.set_defaults(func=cmd_game_run)

    edit = game_commands.add_parser("edit", help="edit an existing game")
    edit.add_argument("game", help="game ID or title")
    _add_common_edit_options(edit)
    edit.set_defaults(func=cmd_game_edit)

    remove = game_commands.add_parser("remove", aliases=["rm"], help="remove a game")
    remove.add_argument("game", help="game ID or title")
    remove.add_argument("--remove-prefix", action="store_true", help="also delete the game's prefix")
    remove.add_argument("--force", action="store_true", help="allow removing a shared prefix")
    remove.add_argument("-y", "--yes", action="store_true", help="do not ask for confirmation")
    remove.set_defaults(func=cmd_game_remove)

    category = commands.add_parser("category", aliases=["categories"], help="manage categories")
    category_commands = category.add_subparsers(dest="category_command", required=True)

    category_list = category_commands.add_parser("list", aliases=["ls"], help="list categories")
    category_list.add_argument("--json", action="store_true", help="print raw JSON")
    category_list.set_defaults(func=cmd_category_list)

    category_add = category_commands.add_parser("add", help="add categories")
    category_add.add_argument("name", nargs="+", help="category name(s)")
    category_add.set_defaults(func=cmd_category_add)

    category_remove = category_commands.add_parser("remove", aliases=["rm"], help="remove a category")
    category_remove.add_argument("name", help="category name")
    category_remove.add_argument("-y", "--yes", action="store_true", help="do not ask for confirmation")
    category_remove.set_defaults(func=cmd_category_remove)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args) or 0
    except CliError as error:
        print(f"faugus-launcher-cli: error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
