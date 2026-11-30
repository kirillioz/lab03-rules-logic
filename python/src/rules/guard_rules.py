"""База знаний стражника. Предикаты: (sees, guard, player), (hears, guard, noise), (at, guard, zone),
(state, guard, s), (alarm,), (light_on, zone), (door_open, zone), etc."""

from .engine import Engine, Rule


def has(facts, *pat):
    return tuple(pat) in facts


def set_state(facts, guard, new):
    for f in [f for f in facts if f[0] == "state" and f[1] == guard]:
        facts.discard(f)
    facts.add(("state", guard, new))


def build(guards=("g1", "g2")) -> Engine:
    e = Engine()
    for g in guards:
        e.assert_fact("state", g, "patrol")
        
        # 1. Видит игрока -> погоня
        e.add(Rule(f"see_player_{g}", lambda f, g=g: has(f, "sees", g, "player") and not has(f, "state", g, "chase"),
                   lambda f, g=g: set_state(f, g, "chase"), priority=10))
        
        # 2. Слышит шум -> исследование
        e.add(Rule(f"hear_noise_{g}", lambda f, g=g: has(f, "hears", g, "noise") and has(f, "state", g, "patrol"),
                   lambda f, g=g: set_state(f, g, "investigate"), priority=5))
        
        # 3. Поднять тревогу при погоне
        e.add(Rule(f"raise_alarm_{g}", lambda f, g=g: has(f, "state", g, "chase") and not has(f, "alarm"),
                   lambda f: f.add(("alarm",)), priority=8))
        
        # 4. При тревоге патрульные переходят в поиск
        e.add(Rule(f"alarm_join_{g}", lambda f, g=g: has(f, "alarm") and has(f, "state", g, "patrol"),
                   lambda f, g=g: set_state(f, g, "search"), priority=7))

        # 5. Потеря цели (если в погоне, но больше не видит игрока) -> поиск
        e.add(Rule(f"lost_target_{g}", lambda f, g=g: has(f, "state", g, "chase") and not has(f, "sees", g, "player"),
                   lambda f, g=g: set_state(f, g, "search"), priority=6))

        # 6. Исследование завершено ничего не найдено -> возврат в патруль
        e.add(Rule(f"return_post_{g}", lambda f, g=g: has(f, "state", g, "investigate") and not has(f, "hears", g, "noise"),
                   lambda f, g=g: set_state(f, g, "patrol"), priority=1))

        # 8. Свет выключен в зоне стражника -> идти проверять
        e.add(Rule(f"light_off_{g}", lambda f, g=g: has(f, "at", g, "Z") and not has(f, "light_on", "Z") and has(f, "state", g, "patrol"),
                   lambda f, g=g: set_state(f, g, "investigate"), priority=4))

        # 9. Таймаут поиска -> возврат в патруль
        e.add(Rule(f"search_timeout_{g}", lambda f, g=g: has(f, "state", g, "search") and has(f, "searched", g),
                   lambda f, g=g: set_state(f, g, "patrol"), priority=3))

    # 6 (общая). Темная зона блокирует видимость
    e.add(Rule("dark_zone", lambda f: any(has(f, "at", "player", Z) and not has(f, "light_on", Z) for Z in ["hall", "room1", "room2"]),
               lambda f: [f.discard(("sees", g, "player")) for g in guards if has(f, "sees", g, "player")], priority=9))

    # 7. Открытие двери создает шум для всех
    e.add(Rule("door_opened", lambda f: any(has(f, "door_open", Z) for Z in ["hall", "room1"]),
               lambda f: [f.add(("hears", g, "noise")) for g in guards], priority=4))

    # 10. Сброс тревоги, если все стражники снова патрулируют
    e.add(Rule("alarm_reset", lambda f: has(f, "alarm") and all(has(f, "state", g, "patrol") for g in guards),
               lambda f: f.discard(("alarm",)), priority=2))

    return e