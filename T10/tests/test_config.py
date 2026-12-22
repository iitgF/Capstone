import pathlib
import yaml

CFG = yaml.safe_load((pathlib.Path(__file__).parents[1] / "config" / "commodities.yaml").read_text())


def test_first_ten_plus_partner():
    first = [n for n, s in CFG["series"].items() if s.get("first_ten")]
    assert len(first) == 11  # ten commodities plus lean hogs beside pork belly


def test_one_placebo():
    assert [n for n, s in CFG["series"].items() if s.get("role") == "placebo"] == ["gold"]
