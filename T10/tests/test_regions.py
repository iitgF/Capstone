import pathlib
import yaml

ROOT = pathlib.Path(__file__).parents[1]
REG = yaml.safe_load((ROOT / "config" / "regions.yaml").read_text())
SER = yaml.safe_load((ROOT / "config" / "commodities.yaml").read_text())["series"]


def test_every_first_ten_series_has_weather():
    have = set(REG["regions"]) | set(REG["reuse"])
    need = {n for n, s in SER.items() if s.get("first_ten")}
    assert need <= have


def test_points_are_valid():
    for pts in REG["regions"].values():
        for p in pts:
            assert -90 <= p["lat"] <= 90 and -180 <= p["lon"] <= 180 and p["w"] > 0
