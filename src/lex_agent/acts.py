"""Registry of the legal acts in scope (deliberately frozen at three acts).

`name`, `name_genitive` and `abbrev` are the Polish forms used in citations and prompts
("art. 30 § 1 Kodeksu pracy"). `subdivision` is how articles are split: codes use
paragraphs (§), ordinary statutes use sections (ust.).
"""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Act:
    slug: str
    eli: str
    name: str
    name_genitive: str
    abbrev: str
    name_en: str
    subdivision: Literal["paragraph", "section"]


ACTS: tuple[Act, ...] = (
    Act(
        slug="kp",
        eli="DU/1974/141",
        name="Kodeks pracy",
        name_genitive="Kodeksu pracy",
        abbrev="k.p.",
        name_en="Labour Code",
        subdivision="paragraph",
    ),
    Act(
        slug="kc",
        eli="DU/1964/93",
        name="Kodeks cywilny",
        name_genitive="Kodeksu cywilnego",
        abbrev="k.c.",
        name_en="Civil Code",
        subdivision="paragraph",
    ),
    Act(
        slug="upk",
        eli="DU/2014/827",
        name="Ustawa o prawach konsumenta",
        name_genitive="ustawy o prawach konsumenta",
        abbrev="u.p.k.",
        name_en="Consumer Rights Act",
        subdivision="section",
    ),
)

ACTS_BY_SLUG = {act.slug: act for act in ACTS}
