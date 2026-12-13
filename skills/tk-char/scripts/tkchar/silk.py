"""Double-breasted dress coat. No head or species-specific parts."""

from .cast import INK, IVORY, duo, p, e


def royal(back):
    gold = "#ffc866"
    s = p("M-42 46L-57 112Q-29 120 0 109Q29 120 57 112L42 46Z", "#294763", 3.5)
    s += duo(p("M3 102Q24 111 51 106", "none", 3).replace(INK, gold))
    if back:
        return s + p("M-34 54Q0 88 34 54L28 62Q0 82 -28 62Z", IVORY, 2.2)
    return (
        s
        + duo(
            p("M0 85L0 61L32 49L25 64L36 67Z", IVORY, 2.4)
            + e(15, 86, 3.4, 3.4, gold, 1.4)
            + e(15, 96, 3.4, 3.4, gold, 1.4)
        )
        + p("M-8 60H8L0 79Z", "#bc5046", 2)
    )
