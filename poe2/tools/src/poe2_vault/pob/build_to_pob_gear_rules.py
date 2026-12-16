"""Static slot and priority-to-mod-group mapping tables for .build rare gear synthesis."""

from __future__ import annotations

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
MOD_PRIORITY_RULES: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (r"hybrid\s*%?\s*phys", (("LocalIncreasedPhysicalDamagePercentAndAccuracyRating", "prefix"),)),
    (r"%\s*phys|increased\s*physical", (("LocalPhysicalDamagePercent", "prefix"),)),
    (r"flat\s*phys|adds.*physical", (("LocalPhysicalDamage", "prefix"), ("PhysicalDamage", "prefix"))),
    (r"flat\s*lightning|adds.*lightning", (("LocalAddedLightningDamage", "prefix"), ("AddedLightningDamage", "prefix"))),
    (r"flat\s*cold|adds.*cold", (("LocalAddedColdDamage", "prefix"), ("AddedColdDamage", "prefix"))),
    (r"flat\s*fire|adds.*fire", (("LocalAddedFireDamage", "prefix"), ("AddedFireDamage", "prefix"))),
    (r"attack\s*speed", (("LocalIncreasedAttackSpeed", "suffix"), ("IncreasedAttackSpeed", "suffix"))),
    (r"cast\s*speed", (("IncreasedCastSpeed", "suffix"),)),
    (r"melee\s*skills", (("GlobalIncreaseMeleeSkillGemLevelWeapon", "suffix"), ("GlobalIncreaseMeleeSkillGemLevel", "suffix"))),
    (r"projectile\s*skills", (("%level of all projectile skills%", "suffix"),)),
    (r"spell\s*skills", (("%level of all spell skills%", "suffix"),)),
    (r"movement\s*speed", (("MovementVelocity", "prefix"),)),
    (r"\bspirit\b", (("BaseSpirit", "prefix"),)),
    (r"maximum\s*life|\blife\b", (("IncreasedLife", "prefix"),)),
    (
        r"armour\s*(?:&|/|and)\s*evasion|evasion\s*(?:&|/|and)\s*armour",
        (("LocalIncreasedArmourAndEvasionAndBase", "prefix"), ("LocalIncreasedArmourAndEvasion", "prefix")),
    ),
    (r"\bevasion\b", (("LocalIncreasedEvasionRatingPercent", "prefix"),)),
    (r"\barmour\b", (("LocalIncreasedPhysicalDamageReductionRatingPercent", "prefix"),)),
    (r"energy\s*shield", (("LocalIncreasedEnergyShieldPercent", "prefix"),)),
    (r"mana\s*leech|leeched?\s*as\s*mana", (("ManaLeechPermyriad", "suffix"), ("ManaLeechLocalPermyriad", "suffix"))),
    (r"life\s*leech|leeched?\s*as\s*life", (("LifeLeechPermyriad", "suffix"), ("LifeLeechLocalPermyriad", "suffix"))),
    (r"all\s*elemental\s*res", (("AllResistances", "suffix"),)),
    (r"chaos\s*res", (("ChaosResistance", "suffix"),)),
    (
        r"elemental\s*res|dual/tri|fire|cold|lightning|\bresistances?\b",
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

ARMOUR_DEFAULTS: tuple[tuple[str, str], ...] = (
    ("IncreasedLife", "prefix"),
    ("FireResistance", "suffix"),
    ("ColdResistance", "suffix"),
    ("LightningResistance", "suffix"),
)
