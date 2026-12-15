"""별똥별이 소원을 비는 밤."""

from comic import actor, fx, save, say, word
from direction import close, drift, exchange, wide, tableau, rays, NIGHT, star

TITLE = "별똥별의 소원"
panels = [
    wide(
        "night",
        [("tobi", "excited", "pointingright"), ("rami", "surprised", "wave")],
        text="라미야, 별똥별이야!",
        foreground=[star(339, 144, 0.49, 10, awake=False)],
        shape="wide",
        gap=0,
    ),
    drift("@star", "슈우욱", night=True, h=535),
    exchange(
        (("tobi", "excited", "yuhoo"), "빨리,|소원 빌어!"),
        (("rami", "hmm", "thinking"), "음…"),
        colors=("url(#bg-night)", "dots"),
        stagger=False,
    ),
    tableau(
        NIGHT,
        rays(300, 200, "#403958"),
        star(300, 213, 1.87, -10, awake=False),
        fx("spark", 160, 180, 0.8),
        fx("spark", 439, 244, 0.5),
        h=336,
        over=[say("집에 가고 싶어.", 300, 70, (296, 133), size=32)],
        gap=76,
    ),
    close(
        ("rami", "surprised", "thinking"),
        "…누가 말했어?",
        right=True,
        bg="dots",
        effect="shock",
    ),
    exchange((("tobi", "worried", "shrug"), "난 아닌데."), ("@star", "나."), gap=98),
    tableau(
        "url(#bg-night)",
        rays(299, 224, "#867bbb", radius=135),
        fx("spark", 508, 102, 0.5),
        fx("spark", 90, 277, 0.62),
        actor("chiro", 292, 252, 1.53, "excited", "fly", turn=-22),
        actor("tobi", 68, 425, 0.77, "laugh", "yuhoo"),
        actor("rami", 510, 428, 0.68, "excited", "wave"),
        h=488,
        over=[
            star(305, 130, 1.2, 9),
            word("출발!", 458, 194, 42, 9),
            say("꽉 잡아!", 161, 72, (205, 176), size=32),
        ],
        gap=0,
    ),
    drift("@star", "휘익", night=True, up=True, h=448),
    tableau(
        "night",
        actor("tobi", 137, 402, 1.25, "smile", "stand", "back"),
        actor("rami", 461, 422, 1.04, "smile", "stand", "back"),
        star(280, 162, 1.05, 8),
        fx("spark", 333, 142, 0.45),
        h=497,
        shape="wide",
        over=[word("이뤄졌다.", 279, 264, 32, color="white", rim=NIGHT)],
        gap=0,
    ),
]

if __name__ == "__main__":
    save("wish", TITLE, panels, heading=False)
