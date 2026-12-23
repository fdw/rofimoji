from pathlib import Path

import aiofiles
import aiohttp
from bs4 import BeautifulSoup

from .characterfactory import Character
from .extractor import Extractor
from .utils import unwrap


class FileIconsExtractor(Extractor):
    __icons: list[Character]

    def __init__(self):
        self.__icons = []

    async def extract_to(self, target: Path) -> None:
        await self.__fetch_icons()
        await self.__write_to_file(target)
        print("Finished File Icons")

    async def __fetch_icons(self) -> None:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://raw.githubusercontent.com/file-icons/icons/refs/heads/master/charmap.md"
            ) as response:
                for line in (await response.text()).split("\n"):
                    if line and line.strip().startswith("<tbody>"):
                        html = BeautifulSoup(line, "lxml")
                        cells = html.find_all("td")
                        name = unwrap(cells[1].string)
                        code = unwrap(unwrap(cells[2].code).string)
                        self.__icons.append(
                            Character(
                                int(code[1:], 16),
                                name,
                            )
                        )

    async def __write_to_file(self, target: Path) -> None:
        async with aiofiles.open(target / "fileicons.csv", mode="w") as character_file:
            for icon in self.__icons:
                await character_file.write(f"{icon.escaped_char} {icon.lower_case_name}\n")
