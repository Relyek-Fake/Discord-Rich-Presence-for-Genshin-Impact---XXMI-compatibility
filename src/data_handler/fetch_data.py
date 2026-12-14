import json
import logging
import os
import re
from configparser import ConfigParser
from typing import Any, Optional

import requests

import config
from data_handler import update_data
from utils.data_tools import separate_with

logger: logging.Logger = logging.getLogger(__name__)


def request_characters_update() -> Optional[requests.Response]:
    response_error: bool = False
    logger.info("Checking for the latest added characters")

    try:
        # Get the latest characters from the GI-Model-Importer-Assets repository as they add new characters early
        request = requests.get(
            "https://api.github.com/repos/SilentNightSound/GI-Model-Importer-Assets/contents/PlayerCharacterData"
        )
    except requests.exceptions.RequestException:
        response_error = True

    if response_error or not request or (request.status_code < 200 or request.status_code > 299):
        logger.warning("Could not request data from the repository")
        return None

    return request


def check_characters_updates() -> None:
    request: Optional[requests.Response] = request_characters_update()
    character_file: str = os.path.join(config.GRP_DATA_DIRECTORY, "PlayableCharacterData.ini")

    if not request or not os.path.exists(character_file):
        return None

    data: list[dict[str, Any]] = json.loads(request.content)
    config_parser: ConfigParser = ConfigParser(interpolation=None)
    config_parser.optionxform = str
    config_parser.read(character_file, encoding="utf-8-sig")

    for obj in data:
        name: str = separate_with(obj["name"], "_")

        if not config_parser.has_section(f"TextureOverride__{name}__VertexLimitRaise"):
            update_data.update_character(obj["name"], character_file)

    logger.info("Done updating characters")


def apply_custom_character_data() -> None:
    """Merge user-maintained hashes into GIMI's active character INI.

    Custom sections are applied last, so a custom hash takes precedence over
    an official entry with the same section. The separate custom file is never
    rewritten by the automatic updater.
    """
    custom_file = os.path.join(config.GRP_DATA_DIRECTORY, "CustomCharacterData.ini")
    character_file = os.path.join(config.GRP_DATA_DIRECTORY, "PlayableCharacterData.ini")

    if not os.path.isfile(custom_file) or not os.path.isfile(character_file):
        logger.info("No custom character data file found; skipping custom hash merge")
        return

    custom_parser = ConfigParser(interpolation=None, strict=False)
    custom_parser.optionxform = str
    custom_parser.read(custom_file, encoding="utf-8-sig")

    if not custom_parser.sections():
        return

    character_parser = ConfigParser(interpolation=None, strict=False)
    character_parser.optionxform = str
    character_parser.read(character_file, encoding="utf-8-sig")

    merged = 0
    for section in custom_parser.sections():
        # Accept any unique suffix after the character name:
        # [TextureOverride__Character_Name__AnyLabel]
        # This allows multiple hashes/forms for one character while the log
        # monitor continues to identify the character from the middle field.
        parts = section.split("__", 2)
        if (
            len(parts) != 3
            or parts[0] != "TextureOverride"
            or not parts[1]
            or not parts[2]
        ):
            logger.warning("Ignoring invalid custom character section: %s", section)
            continue
        if not custom_parser.has_option(section, "hash"):
            logger.warning("Ignoring custom section without a hash: %s", section)
            continue
        if not character_parser.has_section(section):
            character_parser.add_section(section)
        character_parser[section]["hash"] = custom_parser[section]["hash"].strip()
        merged += 1

    if merged:
        with open(character_file, "w", encoding="utf-8-sig") as file:
            character_parser.write(file)
        logger.info("Merged %s custom character hash(es)", merged)



REGION_INI_URL = (
    "https://raw.githubusercontent.com/SilentNightSound/GIMI-Package/main/"
    "GIMI/Core/GIMI/Libraries/Region.ini"
)

# Names used by RichPresence's WorldData.ini format. The section marker in
# Region.ini determines which region each hash belongs to.
REGION_SECTION_NAMES = {
    "mondstadt": "Mondstadt",
    "liyue": "Liyue",
    "dragonspine": "Dragonspine",
    "inazuma": "Inazuma",
    "enkanomiya": "Enkanomiya",
    "chasm": "The_Chasm",
    "sumeru forest": "Sumeru_Forest",
    "sumeru desert": "Sumeru_Desert",
    "fontaine": "Fontaine",
    "domain": "Domain",
    "teapot": "Teapot",
    "chenyu": "Chenyu",
    "natlan": "Natlan",
    "natlan resort": "Natlan_Resort",
    "nod-krai": "Nod_Krai",
    "temple of space": "Temple_of_Space",
    "frost moon (nod-krai)": "Frost_Moon",
    "snezhnaya": "Snezhnaya",
}


def check_world_updates() -> None:
    """Download GIMI's Region.ini and convert its hashes to WorldData.ini format.

    The currently installed WorldData.ini is left untouched if the request
    fails or the source cannot be parsed. CustomWorldData.ini is merged later.
    """
    logger.info("Checking for the latest region hashes from GIMI Region.ini")
    try:
        response = requests.get(REGION_INI_URL, timeout=20)
        response.raise_for_status()
        source_text = response.content.decode("utf-8-sig")
    except (requests.exceptions.RequestException, UnicodeDecodeError) as error:
        logger.warning("Could not download GIMI Region.ini; keeping existing WorldData.ini: %s", error)
        return

    generated: list[tuple[str, str, str]] = []
    current_region: Optional[str] = None
    current_section: Optional[str] = None
    current_hash: Optional[str] = None

    def flush_section() -> None:
        if current_region and current_section and current_hash:
            generated.append((current_region, current_section, current_hash))

    # The file groups TextureOverride blocks under comments such as
    # ";Detect mondstadt" and ";Detect Frost Moon (Nod-Krai)".
    for raw_line in source_text.splitlines():
        line = raw_line.strip()

        if line.startswith(";"):
            marker = line.lstrip(";").strip()
            if marker.lower().startswith("detect "):
                # Finish the previous section before switching its region.
                flush_section()
                current_section = None
                current_hash = None
                label = marker[7:].strip().lower()
                current_region = REGION_SECTION_NAMES.get(label)
            continue

        if line.startswith("[") and line.endswith("]"):
            flush_section()
            current_section = line[1:-1].strip()
            current_hash = None
            continue

        if current_section and line.lower().startswith("hash"):
            _, _, value = line.partition("=")
            candidate = value.strip().split()[0] if value.strip() else ""
            if re.fullmatch(r"[0-9a-fA-F]{8}", candidate):
                current_hash = candidate.lower()

    flush_section()

    if not generated:
        logger.warning("No region hashes were parsed from Region.ini; keeping existing WorldData.ini")
        return

    # Capitalize the first letter of each underscore-separated region word
    # before writing it to WorldData.ini (e.g. frost_moon -> Frost_Moon).
    def capitalize_region_name(name: str) -> str:
        return re.sub(
            r"(^|_)([a-z])",
            lambda match: match.group(1) + match.group(2).upper(),
            name.strip().lstrip("$").replace("-", "_"),
            flags=re.IGNORECASE,
        )

    # Deduplicate exact section names while retaining the latest occurrence.
    converted: dict[str, str] = {}
    for region, source_section, hash_value in generated:
        if not source_section.startswith("TextureOverride"):
            continue
        suffix = source_section[len("TextureOverride"):].strip("_")
        if not suffix:
            continue
        region = capitalize_region_name(region)
        converted[f"TextureOverride__{region}__{suffix}"] = hash_value

    if not converted:
        logger.warning("Region.ini did not contain convertible TextureOverride hashes")
        return

    world_file = os.path.join(config.GRP_DATA_DIRECTORY, "WorldData.ini")
    temporary_file = world_file + ".tmp"
    try:
        os.makedirs(os.path.dirname(world_file), exist_ok=True)
        with open(temporary_file, "w", encoding="utf-8-sig", newline="\n") as file:
            file.write("; Automatically generated from GIMI Region.ini\n")
            file.write(f"; Source: {REGION_INI_URL}\n\n")
            for section, hash_value in converted.items():
                file.write(f"[{section}]\n")
                file.write(f"hash = {hash_value}\n\n")
        os.replace(temporary_file, world_file)
        logger.info("Updated WorldData.ini with %s region hash(es) from GIMI Region.ini", len(converted))
    except OSError as error:
        logger.warning("Could not write updated WorldData.ini: %s", error)
        try:
            if os.path.exists(temporary_file):
                os.remove(temporary_file)
        except OSError:
            pass

def apply_custom_world_data() -> None:
    """Merge user-maintained region hashes into GIMI's active WorldData.ini.

    Custom sections are added after official data. A custom section with the
    same full name replaces that official section's hash; differently named
    sections can provide additional hashes for the same region.
    """
    custom_file = os.path.join(config.GRP_DATA_DIRECTORY, "CustomWorldData.ini")
    world_file = os.path.join(config.GRP_DATA_DIRECTORY, "WorldData.ini")

    if not os.path.isfile(custom_file) or not os.path.isfile(world_file):
        logger.info("No custom world data file found; skipping custom hash merge")
        return

    custom_parser = ConfigParser(interpolation=None, strict=False)
    custom_parser.optionxform = str
    custom_parser.read(custom_file, encoding="utf-8-sig")

    if not custom_parser.sections():
        return

    world_parser = ConfigParser(interpolation=None, strict=False)
    world_parser.optionxform = str
    world_parser.read(world_file, encoding="utf-8-sig")

    merged = 0
    for section in custom_parser.sections():
        parts = section.split("__")
        # Expected structure: TextureOverride__REGION__OBJECT_LABEL
        if (
            len(parts) < 3
            or parts[0] != "TextureOverride"
            or not parts[1]
            or not parts[2]
        ):
            logger.warning("Ignoring invalid custom world section: %s", section)
            continue
        if not custom_parser.has_option(section, "hash"):
            logger.warning("Ignoring custom world section without a hash: %s", section)
            continue

        if not world_parser.has_section(section):
            world_parser.add_section(section)
        world_parser[section]["hash"] = custom_parser[section]["hash"].strip()
        merged += 1

    if merged:
        with open(world_file, "w", encoding="utf-8-sig") as file:
            world_parser.write(file)
        logger.info("Merged %s custom world hash(es)", merged)
