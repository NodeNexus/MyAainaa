from urllib.parse import urlparse

import pytest

from app import IMAGE_HOSTS, create_app
from recommend import COLOURS, GARMENTS, OCCASIONS, load_catalogue, recommend, search

CATALOGUE = load_catalogue()


@pytest.fixture
def client():
    return create_app().test_client()


def test_every_item_is_complete():
    assert len({item["id"] for item in CATALOGUE}) == len(CATALOGUE) > 100
    for item in CATALOGUE:
        assert item["for"] in ("women", "men") and item["price"] > 0 and 1 <= item["rating"] <= 5
        assert urlparse(item["link"]).scheme == "https"
        assert f"https://{urlparse(item['image']).netloc}" in IMAGE_HOSTS.split(), "the page would block this picture"
        assert item["garment"] in GARMENTS, item["name"]


def test_every_occasion_has_something_for_everyone():
    for occasion in OCCASIONS:
        for wearer in ("women", "men"):
            assert recommend(CATALOGUE, wearer, occasion, 1_000_000)[0], (occasion, wearer)


@pytest.mark.parametrize("name, colours, garment", [
    ("Klotthe Men Navy Blue Gold Woven Kurta", ["gold", "blue"], "kurta"),
    ("Classic Wine Bel Buti Patterned Bridal Saree", ["maroon"], "saree"),
    ("Men's White Oversized T-Shirt", ["white"], "t-shirt"),
    ("Raymond Slim Fit Pure Cotton Checked Formal Shirt", [], "shirt"),
    ("Jaey Women Solid Sleeveless Waistcoat Formal Top", [], "top"),
    ("Pepe Jeans Men Straight Fit Jeans", [], "trousers"),
])
def test_colour_and_garment_come_from_the_name(tmp_path, name, colours, garment):
    import json
    path = tmp_path / "catalogue.json"
    path.write_text(json.dumps([{"name": name}]), encoding="utf-8")
    item = load_catalogue(path)[0]
    assert (item["colours"], item["garment"]) == (colours, garment)


def test_stays_within_the_budget_and_the_wearer():
    items, within = recommend(CATALOGUE, "women", "wedding", 2000)
    assert within and items
    assert all(item["price"] <= 2000 and item["for"] == "women" and item["occasion"] == "wedding" for item in items)


def test_likes_come_first():
    items, _ = recommend(CATALOGUE, "women", "wedding", 60_000, colours=["maroon"], garments=["saree"])
    assert "maroon" in items[0]["colours"] and items[0]["garment"] == "saree"
    assert items[0]["reasons"] == ["Within your budget", "Comes in maroon", "A saree"]
    assert [item["score"] for item in items] == sorted((item["score"] for item in items), reverse=True)


def test_nothing_affordable_shows_the_closest():
    items, within = recommend(CATALOGUE, "men", "wedding", 5000)
    assert not within and 1 <= len(items) <= 4
    assert items[0]["reasons"] == ["₹11,999 over your budget"]


@pytest.mark.parametrize("sort, key", [("price", lambda i: i["price"]), ("rating", lambda i: -i["rating"]), ("delivery", lambda i: i["days"])])
def test_sorting(sort, key):
    items, _ = recommend(CATALOGUE, "women", "everyday", 5000, sort=sort)
    assert [key(item) for item in items] == sorted(key(item) for item in items)


def test_search_needs_every_word():
    assert all("maroon" in item["colours"] and item["garment"] == "saree" for item in search(CATALOGUE, "Maroon SAREE"))
    assert search(CATALOGUE, "maroon saree") and not search(CATALOGUE, "maroon spaceship") and not search(CATALOGUE, "  ")
    assert {item["for"] for item in search(CATALOGUE, "kurta", "men")} == {"men"}


def test_page_and_api(client):
    page = client.get("/")
    assert page.status_code == 200 and "img-src" in page.headers["Content-Security-Policy"]
    answer = client.post("/api/recommend", json={"wearer": "women", "occasion": "pooja", "budget": 2500, "colours": ["blue"]}).get_json()
    assert answer["within_budget"] and "blue" in answer["items"][0]["colours"]
    assert client.get("/api/search?q=kurta").get_json()["items"]


@pytest.mark.parametrize("change, message", [
    ({"budget": 0}, "budget"), ({"budget": "2000"}, "budget"), ({"occasion": "funeral"}, "occasion"), ({"wearer": ""}, "who it is for"),
    ({"colours": ["plaid"]}, "colours"), ({"colours": "red"}, "colours"), ({"garments": list("abcdefghijk")}, "garments"), ({"sort": "id"}, "order"),
])
def test_problems_are_explained(client, change, message):
    response = client.post("/api/recommend", json={"wearer": "women", "occasion": "wedding", "budget": 2000, **change})
    assert response.status_code == 400 and message in response.get_json()["error"]


def test_old_doors_are_closed(client):
    assert client.get("/api/image-proxy?url=http://127.0.0.1/").status_code == 404
    assert client.get("/api/profile").status_code == 404
    assert client.post("/api/recommend", data="x").status_code == 400
    assert len(COLOURS) == 13
