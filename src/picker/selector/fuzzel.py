from subprocess import run

from ..abstractionhelper import is_installed, is_wayland
from ..emoji_data import fitzpatrick_modifiers
from ..models import CANCEL, DEFAULT, Action, CharacterEntry, Shortcut
from .selector import Selector

NTH_DELIMITER = "\x1f"


class Fuzzel(Selector):
    @staticmethod
    def supported() -> bool:
        return is_wayland() and is_installed("fuzzel")

    @staticmethod
    def name() -> str:
        return "fuzzel"

    def show_character_selection(
        self,
        characters: list[CharacterEntry],
        recent_characters: list[CharacterEntry],
        prompt: str,
        show_description: bool,
        use_icons: bool,
        keybindings: dict[Action, str],
        additional_args: list[str],
    ) -> tuple[Action | DEFAULT | CANCEL, list[str] | Shortcut]:
        parameters = [
            "fuzzel",
            "--dmenu",
            "--fuzzy-min-length",
            "1",
            "--index",
            "-p",
            prompt,
            *self.__build_parameters_for_hidden_descriptions(show_description),
            *self.__build_parameters_for_keybindings(keybindings),
            *additional_args,
        ]

        fuzzel = run(
            parameters,
            input="\n".join(self.__format_characters(characters, show_description)),
            capture_output=True,
            encoding="utf-8",
        )

        if fuzzel.returncode in (1, 2):
            return CANCEL(), []
        elif fuzzel.returncode >= 10:
            action = list(keybindings.keys())[fuzzel.returncode - 10]
        else:
            action = DEFAULT()

        return action, [characters[int(fuzzel.stdout.strip())].character]

    def __build_parameters_for_keybindings(self, keybindings: dict[Action, str]) -> list[str]:
        params = []
        for index, shortcut in enumerate(keybindings.values()):
            params.append(f"--override=key-bindings.custom-{1 + index}={self.__translate_shortcut(shortcut)}")
        return params

    def __translate_shortcut(self, shortcut: str) -> str:
        return "+".join("Mod1" if token == "Alt" else token for token in shortcut.split("+"))

    def __build_parameters_for_hidden_descriptions(self, show_description: bool) -> list[str]:
        if show_description:
            return []
        return [f"--nth-delimiter={NTH_DELIMITER}", "--with-nth=1", "--match-nth={1} {2}"]

    def __format_characters(self, characters: list[CharacterEntry], show_description: bool) -> list[str]:
        separator = " " if show_description else NTH_DELIMITER

        return [f"{entry.character}{separator}{entry.description}" for entry in characters]

    def show_skin_tone_selection(
        self,
        selected_emoji: str,
        prompt: str,
        show_description: bool,
        use_icons: bool,
        additional_args: list[str],
    ) -> tuple[int, str]:
        fuzzel = run(
            [
                "fuzzel",
                "--dmenu",
                "--fuzzy-min-length",
                "1",
                "--index",
                "-p",
                prompt,
                *self.__build_parameters_for_hidden_descriptions(show_description),
                *additional_args,
            ],
            input="\n".join(self.__format_skin_tones(selected_emoji, show_description)),
            capture_output=True,
            encoding="utf-8",
        )

        if fuzzel.returncode in (1, 2):
            return 1, ""

        return fuzzel.returncode, (selected_emoji + list(fitzpatrick_modifiers.keys())[int(fuzzel.stdout.strip())])

    def __format_skin_tones(self, selected_emoji: str, show_description: bool) -> list[str]:
        separator = " " if show_description else NTH_DELIMITER

        return [
            f"{selected_emoji}{modifier}{separator}{description}"
            for (modifier, description) in fitzpatrick_modifiers.items()
        ]

    def show_action_menu(self, additional_args: list[str]) -> list[Action]:
        fuzzel = run(
            [
                "fuzzel",
                "--dmenu",
                *additional_args,
            ],
            input="\n".join([it.value for it in Action if it != Action.MENU]),
            capture_output=True,
            encoding="utf-8",
        )

        return [Action(fuzzel.stdout.strip())]
