"""Static slot, priority-to-mod-group, and concrete mod extraction rules for .build gear."""

from __future__ import annotations

import re

CLASS_TO_POB_SLOTS: dict[str, tuple[str, ...]] = {
    "Two Hand Sword": ("Weapon 1", "Weapon 1 Swap"),
    "One Hand Sword": ("Weapon 1", "Weapon 2", "Weapon 1 Swap", "Weapon 2 Swap"),
    "Bow": ("Weapon 1", "Weapon 1 Swap"),
    "Crossbow": ("Weapon 1", "Weapon 1 Swap"),
    "Two Hand Mace": ("Weapon 1", "Weapon 1 Swap"),
    "One Hand Mace": ("Weapon 1", "Weapon 2", "Weapon 1 Swap", "Weapon 2 Swap"),
    "Quarterstaff": ("Weapon 1", "Weapon 1 Swap"),
    "Spear": ("Weapon 1", "Weapon 1 Swap"),
    "Staff": ("Weapon 1", "Weapon 1 Swap"),
    "Wand": ("Weapon 1", "Weapon 1 Swap"),
    "Sceptre": ("Weapon 1", "Weapon 2", "Weapon 1 Swap", "Weapon 2 Swap"),
    "Dagger": ("Weapon 1", "Weapon 2", "Weapon 1 Swap", "Weapon 2 Swap"),
    "Talisman": ("Weapon 1", "Weapon 1 Swap"),
    "Quiver": ("Weapon 2", "Weapon 2 Swap"),
    "Shield": ("Weapon 2", "Weapon 2 Swap"),
    "TowerShield": ("Weapon 2", "Weapon 2 Swap"),
    "Targe": ("Weapon 2", "Weapon 2 Swap"),
    "CrestShield": ("Weapon 2", "Weapon 2 Swap"),
    "Buckler": ("Weapon 2", "Weapon 2 Swap"),
    "Focus": ("Weapon 2", "Weapon 2 Swap"),
    "Helmet": ("Helmet",),
    "Body Armour": ("Body Armour",),
    "Gloves": ("Gloves",),
    "Boots": ("Boots",),
    "Amulet": ("Amulet",),
    "Ring": ("Ring 1", "Ring 2"),
    "Belt": ("Belt",),
}

CASTER_ITEM_CLASSES: frozenset[str] = frozenset({"Wand", "Staff", "Focus", "Sceptre"})

WEAPON_ARMOUR_SLOTS: frozenset[str] = frozenset({
    "Weapon 1",
    "Weapon 2",
    "Weapon 1 Swap",
    "Weapon 2 Swap",
    "Helmet",
    "Body Armour",
    "Gloves",
    "Boots",
})

# Each rule: (regex_on_priority_line, [(mod_group_or_%text_like%, generation_type), ...])
# Specific multi-word rules appear before generic fallbacks with lookarounds to avoid double-matching.
MOD_PRIORITY_RULES: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (r"hybrid\s*%?\s*phys", (("LocalIncreasedPhysicalDamagePercentAndAccuracyRating", "prefix"),)),
    (r"%\s*(?:increased\s*)?phys|increased\s*physical", (("LocalPhysicalDamagePercent", "prefix"),)),
    (r"flat\s*phys|adds.*physical", (("LocalPhysicalDamage", "prefix"), ("PhysicalDamage", "prefix"))),
    (r"gain.*extra\s*chaos", (("DamageGainedAsChaos", "prefix"),)),
    (r"gain.*extra\s*lightning", (("DamageGainedAsLightning", "prefix"),)),
    (r"gain.*extra\s*cold", (("DamageGainedAsCold", "prefix"),)),
    (r"gain.*extra\s*fire", (("DamageGainedAsFire", "prefix"),)),
    (r"flat\s*lightning|adds.*lightning", (("LocalAddedLightningDamage", "prefix"), ("AddedLightningDamage", "prefix"))),
    (r"flat\s*cold|adds.*cold", (("LocalAddedColdDamage", "prefix"), ("AddedColdDamage", "prefix"))),
    (r"flat\s*fire|adds.*fire", (("LocalAddedFireDamage", "prefix"), ("AddedFireDamage", "prefix"))),
    (r"spell\s*damage", (("WandMoreSpellDamage", "prefix"), ("FocusMoreSpellDamage", "prefix"), ("WeaponSpellDamage", "prefix"), ("SpellDamage", "prefix"))),
    (r"chaos\s*damage", (("ChaosDamageWeaponPrefix", "prefix"), ("IncreasedChaosDamage", "prefix"), ("IncreasedChaosDamage", "suffix"))),
    (r"increased\s*fire\s*damage", (("FireDamageWeaponPrefix", "prefix"), ("FireDamagePercentage", "prefix"))),
    (r"increased\s*cold\s*damage", (("ColdDamageWeaponPrefix", "prefix"), ("ColdDamagePercentage", "prefix"))),
    (r"increased\s*lightning\s*damage", (("LightningDamageWeaponPrefix", "prefix"), ("LightningDamagePercentage", "prefix"))),
    (r"minions?\s*deal.*damage|minion\s*damage", (("MinionDamage", "prefix"),)),
    (r"attack\s*speed", (("LocalIncreasedAttackSpeed", "suffix"), ("IncreasedAttackSpeed", "suffix"))),
    (r"cast\s*speed", (("IncreasedCastSpeed", "suffix"),)),
    (r"melee\s*skills", (("GlobalIncreaseMeleeSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseMeleeSkillGemLevel", "suffix"))),
    (r"chaos\s*spell\s*skills", (("GlobalIncreaseChaosSpellSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseChaosSpellSkillGemLevelWeapon", "prefix"), ("GlobalIncreaseChaosSpellSkillGemLevel", "suffix"))),
    (r"fire\s*spell\s*skills", (("GlobalIncreaseFireSpellSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseFireSpellSkillGemLevelWeapon", "prefix"), ("GlobalIncreaseFireSpellSkillGemLevel", "suffix"))),
    (r"cold\s*spell\s*skills", (("GlobalIncreaseColdSpellSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseColdSpellSkillGemLevelWeapon", "prefix"), ("GlobalIncreaseColdSpellSkillGemLevel", "suffix"))),
    (r"lightning\s*spell\s*skills", (("GlobalIncreaseLightningSpellSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseLightningSpellSkillGemLevelWeapon", "prefix"), ("GlobalIncreaseLightningSpellSkillGemLevel", "suffix"))),
    (r"minion\s*skills", (("GlobalIncreaseMinionSpellSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseMinionSpellSkillGemLevelWeapon", "prefix"), ("GlobalIncreaseMinionSpellSkillGemLevel", "suffix"))),
    (r"attack\s*skills", (("EssenceAttackSkillLevel", "suffix"),)),
    (r"projectile\s*skills", (("GlobalIncreaseProjectileSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseProjectileSkillGemLevel", "suffix"))),
    (r"(?<!chaos\s)(?<!fire\s)(?<!cold\s)(?<!lightning\s)spell\s*skills", (("GlobalIncreaseSpellSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseSpellSkillGemLevelWeapon", "prefix"), ("GlobalIncreaseSpellSkillGemLevel", "suffix"))),
    (r"movement\s*speed", (("MovementVelocity", "prefix"),)),
    (r"block\s*chance", (("LocalIncreasedBlockPercentage", "prefix"), ("IncreasedShieldBlockPercentage", "prefix"))),
    (r"%\s*increased\s*spirit", (("LocalIncreasedSpiritPercent", "prefix"),)),
    (r"(?<!increased\s)\bspirit\b", (("BaseSpirit", "prefix"), ("BaseSpirit", "suffix"))),
    (r"life\s*regen", (("LifeRegeneration", "suffix"),)),
    (r"maximum\s*life|(?<!to\s)(?<!as\s)\blife\b(?!\s*(?:leech|per\s*enemy|on\s*kill|regen))", (("IncreasedLife", "prefix"),)),
    (r"maximum\s*energy\s*shield|flat\s*es\b", (("LocalEnergyShield", "prefix"), ("EnergyShield", "prefix"))),
    (r"increased\s*energy\s*shield|%\s*es\b", (("LocalEnergyShieldPercent", "prefix"), ("LocalIncreasedEnergyShieldAndBase", "prefix"))),
    (r"(?<!maximum\s)(?<!increased\s)\benergy\s*shield\b", (("LocalEnergyShieldPercent", "prefix"), ("LocalEnergyShield", "prefix"), ("EnergyShield", "prefix"))),
    (
        r"armour\s*(?:&|/|and)\s*evasion|evasion\s*(?:&|/|and)\s*armour",
        (("LocalArmourAndEvasion", "prefix"), ("LocalIncreasedArmourAndEvasionAndBase", "prefix")),
    ),
    (
        r"armour\s*(?:&|/|and)\s*energy\s*shield",
        (("LocalArmourAndEnergyShield", "prefix"), ("LocalIncreasedArmourAndEnergyShieldAndBase", "prefix")),
    ),
    (
        r"evasion\s*(?:&|/|and)\s*energy\s*shield",
        (("LocalBaseEvasionRatingAndEnergyShield", "prefix"), ("LocalIncreasedEvasionAndEnergyShieldAndBase", "prefix")),
    ),
    (r"(?<!&\s)(?<!/\s)(?<!and\s)\bevasion\b", (("LocalEvasionRatingIncreasePercent", "prefix"), ("LocalEvasionRating", "prefix"), ("EvasionRating", "prefix"))),
    (r"(?<!&\s)(?<!/\s)(?<!and\s)\barmour\b", (("LocalPhysicalDamageReductionRatingPercent", "prefix"), ("LocalPhysicalDamageReductionRating", "prefix"), ("PhysicalDamageReductionRating", "prefix"))),
    (r"mana\s*regen", (("ManaRegeneration", "suffix"),)),
    (r"mana\s*leech|leeched?\s*as\s*mana", (("ManaLeechPermyriad", "suffix"), ("ManaLeechLocalPermyriad", "suffix"))),
    (r"life\s*leech|leeched?\s*as\s*life", (("LifeLeechPermyriad", "suffix"), ("LifeLeechLocalPermyriad", "suffix"))),
    (r"maximum\s*mana|(?<!to\s)(?<!as\s)\bmana\b(?!\s*(?:leech|regen|per\s*enemy|on\s*kill|cost))", (("IncreasedMana", "prefix"),)),
    (r"critical.*spell|spell.*crit", (("SpellCriticalStrikeChance", "suffix"), ("SpellCriticalStrikeMultiplier", "suffix"))),
    (r"critical\s*(?:damage|strike\s*multiplier)", (("LocalCriticalStrikeMultiplier", "suffix"), ("SpellCriticalStrikeMultiplier", "suffix"))),
    (r"critical\s*(?:hit|strike)\s*chance", (("LocalCriticalStrikeChance", "suffix"), ("CriticalStrikeChance", "suffix"), ("SpellCriticalStrikeChance", "suffix"))),
    (r"deflection", (("EvasionAppliesToDeflection", "suffix"),)),
    (r"rarity\s*of\s*items", (("ItemFoundRarityIncrease", "suffix"), ("ItemFoundRarityIncreasePrefix", "prefix"))),
    (r"all\s*elemental\s*res", (("AllResistances", "suffix"),)),
    (r"chaos\s*res", (("ChaosResistance", "suffix"),)),
    (
        r"pseudo.*res|total\s*resistance|elemental\s*res|dual/tri|\bresist(?:ances?)?\b|\bres\b",
        (("FireResistance", "suffix"), ("ColdResistance", "suffix"), ("LightningResistance", "suffix")),
    ),
    (r"\bstrength\b", (("Strength", "suffix"),)),
    (r"\bdexterity\b", (("Dexterity", "suffix"),)),
    (r"\bintelligence\b", (("Intelligence", "suffix"),)),
    (r"\baccuracy\b", (("IncreasedAccuracy", "suffix"), ("LocalIncreasedAccuracy", "suffix"))),
)

WEAPON_DEFAULTS: tuple[tuple[str, str], ...] = (
    ("LocalPhysicalDamagePercent", "prefix"),
    ("LocalPhysicalDamage", "prefix"),
    ("LocalIncreasedAttackSpeed", "suffix"),
    ("GlobalIncreaseMeleeSkillGemLevelWeapon", "suffix"),
)

CASTER_WEAPON_DEFAULTS: tuple[tuple[str, str], ...] = (
    ("WandMoreSpellDamage", "prefix"),
    ("FocusMoreSpellDamage", "prefix"),
    ("WeaponSpellDamage", "prefix"),
    ("SpellDamage", "prefix"),
    ("IncreasedCastSpeed", "suffix"),
    ("GlobalIncreaseSpellSkillGemLevelWeapon", "suffix"),
    ("IncreasedMana", "prefix"),
)

ARMOUR_DEFAULTS: tuple[tuple[str, str], ...] = (
    ("IncreasedLife", "prefix"),
    ("FireResistance", "suffix"),
    ("ColdResistance", "suffix"),
    ("LightningResistance", "suffix"),
)

ES_ARMOUR_DEFAULTS: tuple[tuple[str, str], ...] = (
    ("LocalEnergyShieldPercent", "prefix"),
    ("LocalEnergyShield", "prefix"),
    ("FireResistance", "suffix"),
    ("ColdResistance", "suffix"),
    ("LightningResistance", "suffix"),
)

HEADER_TAG_HINTS: tuple[tuple[str, str], ...] = (
    ("str+dex", "str_dex_armour"),
    ("str/dex", "str_dex_armour"),
    ("str+int", "str_int_armour"),
    ("str/int", "str_int_armour"),
    ("dex+int", "dex_int_armour"),
    ("dex/int", "dex_int_armour"),
    ("int base", "int_armour"),
    ("str base", "str_armour"),
    ("dex base", "dex_armour"),
)

_NUMBER_PREFIX_RE = re.compile(r"^\s*(?:\d+[.)]\s*|-\s*)")
_CONCRETE_MOD_RE = re.compile(
    r"^(?:"
    r"[+-]?\d+(?:\.\d+)?%?\s+(?:to|increased|reduced|more|less|Life Regeneration|Armour|Evasion|Spirit|Energy Shield|Chance)\b"
    r"|(?:Adds\s+\d+(?:\.\d+)?\s+to\s+\d+(?:\.\d+)?|Gain\s+(?:\d+(?:\.\d+)?%?\s+|Deflection\s+)|Grants\s+\d+|Leeches\s+\d+|Causes\s+\d+|"
    r"Companions\s+deal\s+\d+|Minions\s+(?:deal|have)\s+\d+|Allies\s+in\s+your\s+Presence|Hits\s+with\s+this\s+Weapon|Has\s+\+\d+)\b"
    r")",
    re.I,
)
_DISQUALIFY_CONCRETE_RE = re.compile(r"#|\(local\)|pseudo|allocates|anoint:|->|[():!]|\d+\s*-\s*\d+|\d+\+", re.I)


def extract_concrete_mod_lines(scan_lines: list[str]) -> list[str]:
    """Extract verbatim numeric PoE2 explicit mods (Mobalytics/PoB2 style) when present."""
    if any("#" in ln for ln in scan_lines):
        return []
    mods: list[str] = []
    for raw in scan_lines:
        clean = _NUMBER_PREFIX_RE.sub("", raw).strip()
        if not clean or _DISQUALIFY_CONCRETE_RE.search(clean):
            continue
        if _CONCRETE_MOD_RE.match(clean):
            mods.append(clean)
            if len(mods) >= 6:
                break
    return mods
