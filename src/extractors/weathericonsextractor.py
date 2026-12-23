from pathlib import Path

import aiofiles
import aiohttp
from bs4 import BeautifulSoup

from .characterfactory import Character
from .extractor import Extractor
from .utils import unwrap


class WeatherIconsExtractor(Extractor):
    __icons: list[Character]

    def __init__(self):
        self.__icons = []

    async def extract_to(self, target: Path) -> None:
        await self.__fetch_icons()
        await self.__write_to_file(target)
        print("Finished Weather Icons")

    async def __fetch_icons(self) -> None:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://raw.githubusercontent.com/erikflowers/weather-icons/refs/heads/master/values/weathericons.xml"
            ) as response:
                html_content = BeautifulSoup(await response.text(), "xml")

                for row in unwrap(html_content.find("resources")).find_all("string"):
                    name = row["name"]
                    assert isinstance(name, str)
                    self.__icons.append(Character(unwrap(row.string), name))

    async def __write_to_file(self, target: Path) -> None:
        async with aiofiles.open(target / "weathericons.csv", mode="w") as character_file:
            for icon in self.__icons:
                await character_file.write(f"{icon.escaped_char} {icon.lower_case_name}\n")
