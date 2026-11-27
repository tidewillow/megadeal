import pytest

from megadeal.fake import disclosure_check, disclosure_verdict, extract_claimed_discount, extract_list_vs_sale, fraud_score, verdict_for


def test_fraud_formula_and_missing_inputs():
    assert fraud_score(70, 50) == 62
    assert fraud_score(None, 50) == 20
    assert fraud_score(70, None) == 42
    assert fraud_score(None, None) == 0
    assert fraud_score(None, 50).missing_inputs == ["claimed_discount_pct"]
    assert verdict_for({"title": "Ordinary"}, [])["missing_inputs"] == ["claimed_discount_pct", "mrp_inflation_pct"]


@pytest.mark.parametrize("text,value", [("70% off", 70), ("70% OFF", 70), ("-70%", 70), ("7折", 30), ("5折", 50),
                                        ("原价 ¥199 现价 ¥99", (1 - 99/199)*100), ("list $199 now $99", (1 - 99/199)*100)])
def test_discount_extraction(text, value):
    assert extract_claimed_discount(text, "") == pytest.approx(value)


def test_price_pair():
    assert extract_list_vs_sale("list $199 now $99") == (199, 99, "USD")
    assert extract_claimed_discount("Nothing") is None


@pytest.mark.parametrize("label", ["lowest price in the last 30 days", "niedrigster Preis der letzten 30 Tage",
                                    "prix le plus bas des 30 derniers jours", "precio más bajo de los últimos 30 días",
                                    "prezzo più basso degli ultimi 30 giorni", "laagste prijs in de afgelopen 30 dagen",
                                    "najniższa cena z ostatnich 30 dni", "近30天最低价", "30天内最低价"])
def test_disclosures_in_all_listed_languages(label):
    result = disclosure_check(label + ": €9,99")
    assert result["found"] and result["disclosed_price"] == 9.99
    assert result["quote"]


def test_disclosure_verdicts():
    assert disclosure_verdict(70, 10, 9) == "real_discount"
    assert disclosure_verdict(70, 10, 11) == "inflated"
    assert disclosure_verdict(None, 10, 11) == "cheaper_recently"
    assert disclosure_verdict(None, None, 11) == "no_disclosure"
    assert not disclosure_check("No label")["found"]


def test_suspicious_always_has_reasons():
    for deal in ({"title": "90% off", "method": "promo"},
                 {"title": "$15 50% off", "raw": "lowest price in the last 30 days $10", "method": "promo"}):
        verdict = verdict_for(deal, [])
        assert verdict["verdict"] == "suspicious"
        assert verdict["reasons"]


def test_genuinely_free_and_cheapest():
    assert verdict_for({"title": "Free", "method": "free"}, [])["verdict"] == "genuinely_free"
    assert verdict_for({"title": "$5", "method": "paid"}, [{"amount": 10, "currency": "USD", "kind": "price"}])["verdict"] == "cheapest_ever"
