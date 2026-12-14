import json
import logging
import os
import re
import tempfile
import time
from types import FrameType
from typing import Any, Final, Union

import pypresence

import config
from config import configRPC_characters, configRPC_configs, configRPC_regions
from game_monitor import GameMonitor
from utils import handle_exit


class DiscordRichPresence(pypresence.Presence):
    start: int = 0

    state: str = "Unknown"
    details: str = "Unknown"

    large_image: str = "genshin"
    small_image: str = "genshin"
    large_text: str = "Genshin Impact"
    small_text: str = "Unknown"

    previous_region: str = "Unknown"
    current_region: str = "Unknown"
    current_character: str = "Unknown"
    current_weapon: str = "Unknown"

    game_name: Final[str] = "Genshin Impact"
    game_image: Final[str] = "genshin"

    last_update: float = time.time() - 10000
    updatable: bool = True

    def __init__(self, game_monitor: GameMonitor) -> None:
        super().__init__(config.APP_ID)
        self._logger: logging.Logger = logging.getLogger(__name__)
        handle_exit.handle_exit_hook(self._teardown, 0, None)

        self.game_monitor: GameMonitor = game_monitor
        self.connected = False

        # Restore the last detected character and region before the first
        # Discord update. The file lives beside the RichPresenceData INI files.
        self._session_file = os.path.join(config.GRP_DATA_DIRECTORY, "LastSession.json")
        self.load_last_session()

        self.rpc_configs: dict[str, list[Any]] = {
            "large_image": [configRPC_configs["large_image"], []],
            "large_text": [configRPC_configs["large_text"], []],
            "small_image": [configRPC_configs["small_image"], []],
            "small_text": [configRPC_configs["small_text"], []],
            "state": [configRPC_configs["state"], []],
            "details": [configRPC_configs["details"], []],
        }
        self.pre_parse_configs()

    def _teardown(self, _signal_number: int, _stack_frame: Union[FrameType, None]) -> None:
        # Save once when the Rich Presence process is shutting down.
        # This avoids writing the session file on every character/region change.
        self.save_last_session()

        if self.connected:
            self._logger.warning("Clearing Rich Presence")

            try:
                self.clear()
            except pypresence.exceptions.PipeClosed:
                pass

            self.connected = False

    def load_last_session(self) -> None:
        """Restore the last known character and region, if a saved session exists."""
        try:
            with open(self._session_file, "r", encoding="utf-8") as session_file:
                data = json.load(session_file)

            character = data.get("character")
            region = data.get("region")
            previous_region = data.get("previous_region")

            if isinstance(character, str) and character.strip():
                self.current_character = character
            if isinstance(region, str) and region.strip():
                self.current_region = region
            if isinstance(previous_region, str) and previous_region.strip():
                self.previous_region = previous_region

            self._logger.info(
                "Restored last session: character=%s, region=%s",
                self.current_character,
                self.current_region,
            )
        except FileNotFoundError:
            self._logger.info("No previous session was saved")
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
            self._logger.warning("Could not restore last session: %s", error)

    def save_last_session(self) -> None:
        """Persist the latest character and region without risking a partial JSON file."""
        data = {
            "character": self.current_character,
            "region": self.current_region,
            "previous_region": self.previous_region,
        }
        temporary_path = None
        try:
            os.makedirs(os.path.dirname(self._session_file), exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=os.path.dirname(self._session_file),
                prefix="LastSession_",
                suffix=".tmp",
                delete=False,
            ) as session_file:
                json.dump(data, session_file, ensure_ascii=False, indent=2)
                temporary_path = session_file.name

            os.replace(temporary_path, self._session_file)
        except OSError as error:
            self._logger.warning("Could not save last session: %s", error)
            if temporary_path and os.path.exists(temporary_path):
                try:
                    os.remove(temporary_path)
                except OSError:
                    pass

    def connect(self) -> None:
        self._logger.info("Connecting Rich Presence")
        self.update_event_loop(pypresence.utils.get_event_loop())
        self.loop.run_until_complete(self.handshake())
        self.connected = True

    def can_update_rpc(self) -> bool:
        if (time.time() - self.last_update) > config.RPC_UPDATE_RATE:
            return self.game_monitor.check_changed_focus() or self.updatable

        return False

    def set_last_update(self) -> None:
        self.last_update = time.time()

    def is_user_active(self) -> str:
        return "in-game" if self.game_monitor.is_user_active() else "inactive"

    def pre_parse_configs(self) -> None:
        variables: dict[str, str] = {
            "character": "current_character",
            "character_image": "character_image",
            "region": "current_region",
            "region_image": "region_image",
            "game_name": "game_name",
            "game_image": "game_image",
            "user_activity": "self.is_user_active",
        }
        compiled_regex: re.Pattern[str] = re.compile(r"%\((.*?)\)")

        for name in configRPC_configs.keys():
            matches: list[str] = re.findall(compiled_regex, configRPC_configs[name])

            for match in matches:
                if match not in variables.keys():
                    raise ValueError(f"{name}: {match} is not a valid variable")

                self.rpc_configs[name][0] = self.rpc_configs[name][0].replace(f"%({match})", "{}")
                self.rpc_configs[name][1].append(variables[match])

    def get_parsed_configs(self, name: str) -> Union[str, Any]:
        all_attrib: list[str] = []

        for attribute in self.rpc_configs[name][1]:
            if attribute == "character_image":
                if self.current_character in configRPC_characters:
                    all_attrib.append(configRPC_characters[self.current_character])
                else:
                    all_attrib.append("_".join(self.current_character.split()).lower())
            elif attribute == "region_image":
                if self.current_region in configRPC_regions:
                    all_attrib.append(configRPC_regions[self.current_region])
                else:
                    all_attrib.append("None")
            elif attribute == "self.is_user_active":
                all_attrib.append(self.is_user_active())
            else:
                all_attrib.append(getattr(self, attribute))

        return self.rpc_configs[name][0].format(*all_attrib)

    def update_rpc(self) -> None:
        self.game_monitor.check_changed_focus()

        # Workaround: Fixes the incorrect displayed region as Liyue when the player is on The Chasm
        # Issue #27: https://github.com/Artprozew/GenshinRichPresence/issues/27
        if self.current_region == "Liyue" and self.previous_region == "The Chasm":
            self._logger.debug("Setting region as the_chasm instead of liyue to workaround #27")
            self.current_region = "The Chasm"

        try:
            self.update(
                start=self.game_monitor.get_process_create_time(),
                state=self.get_parsed_configs("state"),
                details=self.get_parsed_configs("details"),
                large_image=self.get_parsed_configs("large_image"),
                small_image=self.get_parsed_configs("small_image"),
                large_text=self.get_parsed_configs("large_text"),
                small_text=self.get_parsed_configs("small_text"),
            )
        except pypresence.exceptions.PipeClosed:
            self.connect()

        self.set_last_update()
        self.updatable = False
        self._logger.debug("RPC Updated")
