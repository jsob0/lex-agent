"""Registry of the legal acts in scope (deliberately frozen at three acts).

`name` and `abbrev` are the Polish forms used in citations and in prompts.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Act:
    slug: str
    eli: str
    name: str
    abbrev: str
    name_en: str


ACTS: tuple[Act, ...] = (
    Act(slug="kp", eli="DU/1974/141", name="Kodeks pracy", abbrev="k.p.", name_en="Labour Code"),
    Act(slug="kc", eli="DU/1964/93", name="Kodeks cywilny", abbrev="k.c.", name_en="Civil Code"),
    Act(
        slug="upk",
        eli="DU/2014/827",
        name="Ustawa o prawach konsumenta",
        abbrev="u.p.k.",
        name_en="Consumer Rights Act",
    ),
)

ACTS_BY_SLUG = {act.slug: act for act in ACTS}
