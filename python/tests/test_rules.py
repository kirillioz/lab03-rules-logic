import json
from pathlib import Path
from rules.guard_rules import build


def test_see_player_triggers_chase_and_alarm():
    e = build()
    e.assert_fact("sees", "g1", "player")
    fired = e.run()
    assert ("state", "g1", "chase") in e.facts
    assert ("alarm",) in e.facts
    assert ("state", "g2", "search") in e.facts
    assert "see_player_g1" in fired


def test_all_scenarios():
    scenarios_dir = Path(__file__).parent.parent.parent / "scenarios"
    results_dir = Path(__file__).parent.parent.parent / "results"
    results_dir.mkdir(exist_ok=True)

    for json_path in scenarios_dir.glob("*.json"):
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        e = build()
        for fact in data["facts"]:
            e.assert_fact(*fact)

        fired = e.run()

        # Проверяем ожидания
        for guard, expected_state in data["expect"].items():
            assert ("state", guard, expected_state) in e.facts, \
                f"Scenario '{data['name']}' failed for {guard}: expected {expected_state}"

        # Записываем лог в папку results/
        log_path = results_dir / f"{json_path.stem}.log"
        log_content = f"scenario: {data['name']}\nfacts: {data['facts']}\nfired: {fired}\nresult: {list(e.facts)}\n"
        log_path.write_text(log_content, encoding="utf-8")