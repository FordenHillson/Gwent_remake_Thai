"""Key recovery and categorization for Gwent Remake (.w3strings) localization entries."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from .codec import W3StringsFile, w3_hash

SHEET_TABS: list[str] = [
    "1_Keywords",
    "2_Categories_Factions",
    "3_UI_Settings",
    "4_Status_Effects",
    "5_Card_Names",
    "6_Card_Abilities",
    "7_Card_Lore",
]

SHEET_COLUMNS: list[str] = [
    "String ID",
    "Sub-Type",
    "Context / Card Name",
    "English (Original)",
    "Thai (Translation)",
    "Status",
    "Tags / Placeholders",
    "Notes",
]

CARD_GROUP_LABELS: dict[str, str] = {
    "11": "Base Neutral",
    "12": "Base Northern Realms",
    "13": "Base Monsters",
    "14": "Base Scoia'tael",
    "15": "Base Skellige",
    "16": "Base Nilfgaard",
    "20": "Expansion / Leader / Token",
}

SETTINGS_FALLBACK_KEYS: tuple[str, ...] = (
    "panel_gwr_settings",
    "gwr_settings_sfx_volume",
    "gwr_settings_voice_volume",
    "gwr_settings_opponent_card_show",
    "gwr_settings_revealed_card_time",
    "gwr_settings_opponent_pace",
    "gwr_settings_board_faction",
    "gwr_settings_deck_builder_in_hub",
    "gwr_settings_input_hints",
    "gwr_settings_overcommit_warning",
    "gwr_settings_wrong_row_warning",
    "gwr_settings_mulligan_warning",
    "gwr_settings_value_off",
    "gwr_settings_value_fast",
    "gwr_settings_value_normal",
    "gwr_settings_value_slow",
    "gwr_settings_value_board_opponent",
    "gwr_settings_value_board_player",
    "gwr_settings_replicas",
    "gwr_settings_value_rarely",
    "gwr_settings_value_often",
    "gwr_settings_value_always",
    "gwr_settings_music",
    "gwr_settings_music_volume",
    "gwr_settings_music_custom",
    "gwr_settings_value_music_vanilla",
    "gwr_settings_value_music_remake",
    "gwr_settings_value_music_custom",
    "gwr_settings_value_music_regis_vampire",
    "gwr_settings_value_music_dandelion_love_in_the_air",
    "gwr_settings_board_custom",
    "gwr_settings_value_board_custom",
    "gwr_settings_value_board_winter",
    "gwr_settings_value_board_christmas_tree",
    "gwr_settings_value_board_chinese_christmas",
    "gwr_settings_debug",
)

PLACEHOLDER_RE = re.compile(r"\{[^}]+\}")


@dataclass(slots=True)
class CategorizedRow:
    string_id: int
    key_hash: int | None
    key_name: str | None
    tab: str
    sub_type: str
    context: str
    card_id: int | None
    en_text: str
    th_text: str
    status: str
    tags_placeholders: str
    notes: str

    def to_sheet_row(self) -> list[str]:
        return [
            str(self.string_id),
            self.sub_type,
            self.context,
            self.en_text,
            self.th_text,
            self.status,
            self.tags_placeholders,
            self.notes,
        ]

    def to_dict(self) -> dict[str, object]:
        return {
            "string_id": self.string_id,
            "key_hash": self.key_hash,
            "key_hash_hex": f"0x{self.key_hash:08x}" if self.key_hash is not None else None,
            "key_name": self.key_name,
            "tab": self.tab,
            "sub_type": self.sub_type,
            "context": self.context,
            "card_id": self.card_id,
            "en_text": self.en_text,
            "th_text": self.th_text,
            "status": self.status,
            "tags_placeholders": self.tags_placeholders,
            "notes": self.notes,
        }


def extract_tags_placeholders(text: str) -> str:
    """Summarize placeholders, <keyword> pairs, and <br> line breaks in `text`."""
    placeholders = list(dict.fromkeys(PLACEHOLDER_RE.findall(text)))
    kw_count = text.count("<keyword>")
    br_count = text.count("<br>")
    parts: list[str] = []
    if placeholders:
        parts.append(", ".join(placeholders))
    if kw_count:
        parts.append(f"<keyword> x{kw_count}")
    if br_count:
        parts.append(f"<br> x{br_count}")
    return " | ".join(parts)


def _recover_card_keys(hash_to_id: dict[int, int]) -> dict[int, tuple[int, str, str]]:
    """Recover `gwr_card_<id>_{name,desc,lore}` keys across Gwent card IDs 100000..214999."""
    prefix_h = w3_hash("gwr_card_")
    suf_hashes = (
        (w3_hash("_name"), "name"),
        (w3_hash("_desc"), "desc"),
        (w3_hash("_lore"), "lore"),
    )
    m5 = pow(31, 5, 2**32)
    recovered: dict[int, tuple[int, str, str]] = {}
    for card_id in range(100000, 215000):
        h_base = prefix_h
        for ch in str(card_id):
            h_base = (h_base * 31 + ord(ch)) & 0xFFFFFFFF
        hm = (h_base * m5) & 0xFFFFFFFF
        for suf_h, field in suf_hashes:
            h = (hm + suf_h) & 0xFFFFFFFF
            sid = hash_to_id.get(h)
            if sid is not None:
                recovered[sid] = (card_id, field, f"gwr_card_{card_id}_{field}")
    return recovered


def _recover_xml_keys(hash_to_id: dict[int, int], xml_path: Path | None) -> dict[int, str]:
    """Recover settings keys from gwentRemake.xml plus known fallback keys."""
    candidates = set(SETTINGS_FALLBACK_KEYS)
    if xml_path and xml_path.exists():
        tree = ET.parse(xml_path)
        for elem in tree.getroot().iter():
            dn = elem.attrib.get("displayName")
            if dn:
                candidates.add(dn)
                if dn.startswith("Mods."):
                    candidates.add("panel_" + dn[5:])
    recovered: dict[int, str] = {}
    for key in candidates:
        sid = hash_to_id.get(w3_hash(key))
        if sid is not None:
            recovered[sid] = key
    return recovered


def _slug_variants(text: str) -> list[str]:
    clean = text.strip().lower()
    under = re.sub(r"[^a-z0-9]+", "_", clean).strip("_")
    compact = re.sub(r"[^a-z0-9]+", "", clean)
    return list(dict.fromkeys([under, compact]))


def _recover_named_keys(
    id_to_text: dict[int, str], hash_to_id: dict[int, int]
) -> dict[int, str]:
    """Recover gwr_keyword_*, gwr_category_*, and gwr_faction_* keys from decoded English names."""
    recovered: dict[int, str] = {}
    for sid, text in id_to_text.items():
        if not (10003574 <= sid <= 10003829) or len(text) > 40:
            continue
        for slug in _slug_variants(text):
            for prefix in ("gwr_keyword_", "gwr_category_", "gwr_faction_"):
                for suffix in ("", "_desc"):
                    k = f"{prefix}{slug}{suffix}"
                    matched_sid = hash_to_id.get(w3_hash(k))
                    if matched_sid is not None:
                        recovered[matched_sid] = k
    return recovered


def _ui_subgroup(sid: int) -> str:
    if 10003830 <= sid <= 10003846:
        return "Deck Builder / Navigation"
    if 10003847 <= sid <= 10003871:
        return "Card Filters"
    if 10003872 <= sid <= 10003893:
        return "Match Banners & Round Results"
    if 10003894 <= sid <= 10003902:
        return "Warnings & Confirmations"
    if 10003903 <= sid <= 10003943:
        return "Deck Builder Labels & Tooltips"
    return "UI"


def categorize_entries(
    w3file: W3StringsFile, xml_path: Path | None = None
) -> list[CategorizedRow]:
    """Categorize every entry in `w3file` into the 7 structured translation tabs."""
    id_to_text = {e.string_id: e.text for e in w3file.entries}
    hash_to_id = {e.key_hash: e.string_id for e in w3file.entries if e.key_hash is not None}

    card_keys = _recover_card_keys(hash_to_id)
    xml_keys = _recover_xml_keys(hash_to_id, xml_path)
    named_keys = _recover_named_keys(id_to_text, hash_to_id)

    card_names: dict[int, str] = {}
    for sid, (card_id, field, _) in card_keys.items():
        if field == "name":
            card_names[card_id] = id_to_text[sid]

    rows: list[CategorizedRow] = []
    last_kw_name = ""

    for entry in w3file.entries:
        sid = entry.string_id
        text = entry.text
        tags_summary = extract_tags_placeholders(text)

        if sid in card_keys:
            card_id, field, key_name = card_keys[sid]
            card_name_en = card_names.get(card_id, f"Card #{card_id}")
            group_label = CARD_GROUP_LABELS.get(str(card_id)[:2], "Other")
            if field == "name":
                tab = "5_Card_Names"
                sub_type = "Card Name"
                context = f"Card #{card_id} ({group_label})"
            elif field == "desc":
                tab = "6_Card_Abilities"
                sub_type = "Card Ability"
                context = f"{card_name_en} (#{card_id})"
            else:
                tab = "7_Card_Lore"
                sub_type = "Card Lore"
                context = f"{card_name_en} (#{card_id})"

            rows.append(
                CategorizedRow(
                    string_id=sid,
                    key_hash=entry.key_hash,
                    key_name=key_name,
                    tab=tab,
                    sub_type=sub_type,
                    context=context,
                    card_id=card_id,
                    en_text=text,
                    th_text="",
                    status="Todo",
                    tags_placeholders=tags_summary,
                    notes="",
                )
            )
            continue

        key_name = xml_keys.get(sid) or named_keys.get(sid)
        card_id = None

        if 10003671 <= sid <= 10003829:
            tab = "1_Keywords"
            is_desc = (key_name and key_name.endswith("_desc")) or len(text) > 30 or text.endswith(".")
            if is_desc:
                sub_type = "Keyword Desc"
                context = last_kw_name or (key_name or "Keyword Description")
            else:
                sub_type = "Keyword Name"
                last_kw_name = text
                context = key_name or "Keyword"
        elif 10003574 <= sid <= 10003587:
            tab = "2_Categories_Factions"
            if sid % 2 == 0:
                sub_type = "Row Effect Desc"
                context = id_to_text.get(sid + 1, "Row Effect")
            else:
                sub_type = "Row Effect Name"
                context = key_name or "Row Effect"
        elif 10003588 <= sid <= 10003644:
            tab = "2_Categories_Factions"
            sub_type = "Card Category"
            context = key_name or "Card Tag"
        elif 10003645 <= sid <= 10003654:
            tab = "2_Categories_Factions"
            if sid % 2 == 1:
                sub_type = "Faction Name"
                context = key_name or "Faction"
            else:
                sub_type = "Faction Desc"
                context = id_to_text.get(sid - 1, "Faction")
        elif 10003655 <= sid <= 10003670:
            tab = "4_Status_Effects"
            sub_type = "Status / Infuse Effect"
            context = "Infused / Special status tooltip"
        elif 10003830 <= sid <= 10003982:
            tab = "3_UI_Settings"
            if (10003944 <= sid <= 10003962) or sid == 10003981:
                sub_type = "Mod Settings"
                context = key_name or "gwr_settings"
            elif 10003963 <= sid <= 10003967:
                sub_type = "Starter Deck"
                context = "Starter Deck Name"
            elif 10003968 <= sid <= 10003982:
                sub_type = "Controls / Popup"
                context = "Action Hints & Popups"
            else:
                sub_type = "UI / Deck Builder"
                context = _ui_subgroup(sid)
        elif (10003983 <= sid <= 10003994) or (10004328 <= sid <= 10004332) or (sid in xml_keys and sid > 10003982):
            tab = "3_UI_Settings"
            sub_type = "Mod Settings"
            context = key_name or "gwr_settings"
        elif 10003996 <= sid <= 10004006:
            tab = "3_UI_Settings"
            sub_type = "Balance Council UI"
            context = "Balance Council"
        elif 10004007 <= sid <= 10004327:
            tab = "3_UI_Settings"
            sub_type = "Balance Council Param"
            context = "Card Balance Parameter"
        elif 10004375 <= sid <= 10004388:
            tab = "4_Status_Effects"
            sub_type = "Status / Infuse Effect"
            context = "Infused / Special status tooltip"
        else:
            raise ValueError(f"Unmapped string ID {sid}: {text!r}")

        rows.append(
            CategorizedRow(
                string_id=sid,
                key_hash=entry.key_hash,
                key_name=key_name,
                tab=tab,
                sub_type=sub_type,
                context=context,
                card_id=card_id,
                en_text=text,
                th_text="",
                status="Todo",
                tags_placeholders=tags_summary,
                notes="",
            )
        )

    if len(rows) != len(w3file.entries):
        raise AssertionError(f"Expected {len(w3file.entries)} rows, got {len(rows)}")
    return rows
