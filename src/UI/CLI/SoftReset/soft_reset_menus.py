import questionary

from src.core.enums import StarterNames


def select_starter():
    starter = questionary.select(
        "Select the starter to hunt:",
        choices=[
            StarterNames.TURTWIG.value,
            StarterNames.CHIMCHAR.value,
            StarterNames.PIPLUP.value,
        ],
    ).ask()
    return starter


def do_save_today():
    ans = questionary.confirm(
        "Save before beginning?",
        default=True,
        auto_enter=False,
    ).ask()
    return ans
