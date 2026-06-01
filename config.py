import json
from pathlib import Path
from typing import Any, Dict, List


class Config:
    REQUIRED_KEYS = [
        "BOT_TOKEN",
        "APPLICATION_ID",
        "GUILD_ID",
        "MOD_LOG_CHANNEL_ID",
        "TICKET_LOG_CHANNEL_ID",
        "MESSAGE_LOG_CHANNEL_ID",
        "JOIN_LEAVE_CHANNEL_ID",
        "AUTO_MOD_LOG_CHANNEL_ID",
        "ROLE_LOG_CHANNEL_ID",
        "CHANNEL_LOG_CHANNEL_ID",
        "REACTION_LOG_CHANNEL_ID",
        "VOICE_LOG_CHANNEL_ID",
        "TICKET_CATEGORY_ID",
        "TICKET_ARCHIVE_CATEGORY_ID",
        "SUGGESTIONS_CHANNEL_ID",
        "GIVEAWAYS_CHANNEL_ID",
        "POLLS_CHANNEL_ID",
        "ROLES_CHANNEL_ID",
        "VERIFICATION_CHANNEL_ID",
        "LEVEL_LOG_CHANNEL_ID",
        "WARNINGS_LOG_CHANNEL_ID",
        "SERVER_IP",
        "RULES_TEXT",
        "XP_PER_MESSAGE",
        "XP_COOLDOWN_SECONDS",
        "ROLE_OWNER_ID",
        "ROLE_CO_OWNER_ID",
        "ROLE_LEAD_ADMIN_ID",
        "ROLE_ADMIN_ID",
        "ROLE_SR_ADMIN_ID",
        "ROLE_LEAD_MOD_ID",
        "ROLE_MOD_ID",
        "ROLE_SR_MOD_ID",
        "ROLE_JR_MOD_ID",
        "ROLE_TRIAL_MOD_ID",
        "ROLE_HELPER_ID",
        "ROLE_TRIAL_HELPER_ID",
        "ROLE_MEMBER_ID",
        "ROLE_VERIFIED_ID",
        "ROLE_UNVERIFIED_ID",
        "ROLE_JUNIOR_ID",
        "ROLE_SENIOR_ID",
        "ROLE_VETERAN_ID",
        "ROLE_ELITE_ID",
        "ROLE_LEGEND_ID",
        "ROLE_TEMP_MUTE_ID",
        "ROLE_TEMP_BAN_ID",
        "ROLE_PENDING_WARN_ID",
        "ROLE_TICKET_USER_ID",
        "ROLE_ABUSE_REPORT_ID",
        "ROLE_GIVEAWAY_WINNER_ID",
        "ROLE_TOURNEY_WINNER_ID",
        "ROLE_FOUNDER_ID",
        "ROLE_LEGACY_ID",
        "TICKET_PANEL_ROLE_ID",
        "MINECRAFT_SERVER_IP",
        "MINECRAFT_SERVER_PORT",
        "SUPPORT_PANEL_CHANNEL_ID",
    ]

    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.data = self.load_config()
        self.validate_config()

    def load_config(self) -> Dict[str, Any]:
        if not self.file_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.file_path}")
        with self.file_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def validate_config(self) -> None:
        missing = [key for key in self.REQUIRED_KEYS if key not in self.data]
        if missing:
            raise ValueError(f"Missing config keys: {', '.join(missing)}")

    def __getattr__(self, item: str) -> Any:
        if item in self.data:
            return self.data[item]
        raise AttributeError(f"Config has no attribute {item}")

    def save(self) -> None:
        with self.file_path.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def update(self, key: str, value: Any) -> None:
        self.data[key] = value
        self.save()

    @property
    def staff_role_ids(self) -> List[int]:
        return [
            self.ROLE_OWNER_ID,
            self.ROLE_CO_OWNER_ID,
            self.ROLE_LEAD_ADMIN_ID,
            self.ROLE_ADMIN_ID,
            self.ROLE_SR_ADMIN_ID,
            self.ROLE_LEAD_MOD_ID,
            self.ROLE_MOD_ID,
            self.ROLE_SR_MOD_ID,
            self.ROLE_JR_MOD_ID,
            self.ROLE_TRIAL_MOD_ID,
            self.ROLE_HELPER_ID,
            self.ROLE_TRIAL_HELPER_ID,
        ]

    @property
    def level_role_map(self) -> Dict[int, int]:
        return {
            self.data.get("LEVEL_ROLE_THRESHOLDS", {}).get("JUNIOR_LEVEL", 5): self.ROLE_JUNIOR_ID,
            self.data.get("LEVEL_ROLE_THRESHOLDS", {}).get("SENIOR_LEVEL", 10): self.ROLE_SENIOR_ID,
            self.data.get("LEVEL_ROLE_THRESHOLDS", {}).get("VETERAN_LEVEL", 15): self.ROLE_VETERAN_ID,
            self.data.get("LEVEL_ROLE_THRESHOLDS", {}).get("ELITE_LEVEL", 20): self.ROLE_ELITE_ID,
            self.data.get("LEVEL_ROLE_THRESHOLDS", {}).get("LEGEND_LEVEL", 25): self.ROLE_LEGEND_ID,
        }

    def get_level_roles(self) -> List[int]:
        return [self.ROLE_JUNIOR_ID, self.ROLE_SENIOR_ID, self.ROLE_VETERAN_ID, self.ROLE_ELITE_ID, self.ROLE_LEGEND_ID]

    def get_staff_role_names(self) -> List[str]:
        return [
            "Owner",
            "Co-Owner",
            "Lead Admin",
            "Admin",
            "Sr Admin",
            "Lead Mod",
            "Mod",
            "Sr Mod",
            "Jr Mod",
            "Trial Mod",
            "Helper",
            "Trial Helper",
        ]
