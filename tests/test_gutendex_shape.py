from fastapi.testclient import TestClient

from megadeal.verticals_ebooks import books_page, parse_ebook_feed
from megadeal.web import create_app


def books():
    return [{"id": str(index), "kind": "book", "title": "Book " + str(index), "languages": ["en" if index % 2 else "zh"],
             "copyright": False if index % 3 else True, "download_count": index, "formats": {"text/html": "https://example.org/book"},
             "subjects": ["Science"], "authors": [{"name": "Author", "birth_year": 1800}]} for index in range(1, 71)]


def test_gutendex_filters_and_32_result_popularity_pages():
    page = books_page(books())
    assert page["count"] == 70 and len(page["results"]) == 32 and page["results"][0]["id"] == "70"
    assert page["next"] and page["previous"] is None
    assert books_page(books(), page=2)["previous"]
    filtered = books_page(books(), copyright="false", languages="en", search="Book", topic="Science", mime_type="text/html")
    assert all(row["copyright"] is False and row["languages"] == ["en"] for row in filtered["results"])
    assert books_page(books(), ids="1,2")["count"] == 2


def test_ebook_api_filters_feed_and_invalid_filters(config, store, client_backend_options):
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        result = client.get("/api/verticals/free-ebooks?copyright=false&languages=en").json()
        assert result["count"] == 10 and all(row["copyright"] is False for row in result["results"])
        assert {str(row["id"]) for row in result["results"]} == {
            "1342", "84", "11", "1661", "2701", "98", "345", "174", "1232", "5200"}
        assert client.get("/api/verticals/free-ebooks?copyright=maybe").status_code == 422
        assert client.get("/verticals/free-ebooks/opds").status_code == 200
    assert parse_ebook_feed('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Book</title><link href="https://example.org/book"/></entry></feed>')
