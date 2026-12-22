from __future__ import annotations

from typing import Any

from .arbeitnow import ArbeitnowSource
from .ats_boards import ATSBoardsSource
from .base import BaseSource
from .google_news_rss import GoogleNewsHiringSource
from .himalayas import HimalayasSource
from .jobicy import JobicySource
from .linkedin import LinkedInGuestSource
from .optional_apis import OptionalAPIsSource
from .remoteok import RemoteOKSource
from .remotive import RemotiveSource
from .wwr import WeWorkRemotelySource


def build_sources(cfg: dict[str, Any]) -> list[BaseSource]:
    return [
        LinkedInGuestSource(cfg),
        RemotiveSource(cfg),
        RemoteOKSource(cfg),
        JobicySource(cfg),
        HimalayasSource(cfg),
        WeWorkRemotelySource(cfg),
        ArbeitnowSource(cfg),
        GoogleNewsHiringSource(cfg),
        ATSBoardsSource(cfg),
        OptionalAPIsSource(cfg),
    ]
