from enum import Enum, IntEnum, StrEnum, auto

import emoji


class UtilityItems(StrEnum):
    NULL = "NULL"
    REPEL = "REPEL"
    SUPER_REPEL = "SUPER_REPEL"
    MAX_REPEL = "MAX_REPEL"
    BIKE = "BIKE"
    POKERADAR = "POKERADAR"
    OLD_ROD = "OLD_ROD"
    GOOD_ROD = "GOOD_ROD"
    SUPER_ROD = "SUPER_ROD"


class InGameMenuSlots(IntEnum):
    POKEDEX = 0
    POKEMON = 1
    BAG = 2
    TRAINER_CARD = 3
    SAVE = 4
    OPTIONS = 5
    EXIT = 6


class BagSlots(IntEnum):
    ITEMS = 0
    MEDICINE = 1
    POKE_BALLS = 2
    TM = 3
    BERRIES = 4
    MAIL = 5
    BATTLE_ITEMS = 6
    KEY_ITEMS = 7


class HuntMode(StrEnum):
    REGULAR = "Regular"
    POKERADAR = "Pokeradar"
    SOFT_RESET = "Soft Reset"
    FISHING = "Fishing"
    FOSSIL = "Fossil"
    SAFARI_ZONE = "Safari zone"
    EGG = "Egg"


class HuntMenu(StrEnum):
    CONTINUE = f"{emoji.emojize(':play_button: ')} Continue latest hunt"
    RESUME = f"{emoji.emojize(':play_button: ')} Resume hunt"
    START = f"{emoji.emojize(':bullseye:')} Start new hunt"
    SHOW = f"{emoji.emojize(':scroll:')} Show hunt history"
    DELETE = f"{emoji.emojize(':wastebasket: ')} Delete hunt"
    QUIT = "Quit"
    BACK = "Back"


class WalkTypes(StrEnum):
    RANDOM = "Walk random"
    CIRCLES = "Walk in circles"
    UP_DOWN = "Walk up and down"
    LEFT_RIGHT = "Walk left and right"


class FishingTypes(StrEnum):
    REGULAR = "Regular fishing"
    FEEBAS = "Feebas hunt"


class SoftResetTypes(StrEnum):
    STATIC = "Static soft reset"
    STARTER = "Starter hunt"


class StarterNames(StrEnum):
    TURTWIG = "TURTWIG"
    CHIMCHAR = "CHIMCHAR"
    PIPLUP = "PIPLUP"


class FeebasHuntConfig(Enum):
    START = auto()
    CURRENT_POS = auto()
    START_TO_POS = auto()
    START_TO_FURTHEST = auto()
    POS_TO_NEW = auto()


class LCDLayoutOptions(IntEnum):
    VERTICAL = 0
    HORIZONTAL = 1
    ONE_LCD = 2
