"""Vastra: outfit ideas from Indian shops, by occasion, budget and colour.

    python app.py        then open http://127.0.0.1:5000

The server keeps nothing about its visitors. Saved and bought items stay in each person's own browser.
"""

import os

from flask import Flask, jsonify, render_template, request

from recommend import COLOURS, GARMENTS, OCCASIONS, SORTS, load_catalogue, recommend, search

IMAGE_HOSTS = "https://assets.myntassets.com https://images.bewakoof.com https://manyavar.scene7.com https://m.media-amazon.com"
MAX_BUDGET = 1_000_000


class BadRequest(ValueError):
    """The message is shown to the visitor."""


def choice(value, options, what):
    if value not in options:
        raise BadRequest(f"Choose {what} from the list.")
    return value


def choices(values, options, what):
    if not isinstance(values, list) or len(values) > len(options):
        raise BadRequest(f"Choose {what} from the list.")
    return [choice(value, options, what) for value in values]


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    app.json.ensure_ascii = False
    catalogue = load_catalogue()

    @app.after_request
    def headers(response):
        response.headers["Content-Security-Policy"] = (
            f"default-src 'self'; img-src 'self' data: {IMAGE_HOSTS}; style-src 'self' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        # The shops only serve their pictures to pages that do not send a referrer
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.errorhandler(BadRequest)
    def bad_request(problem):
        return jsonify(error=str(problem)), 400

    @app.get("/")
    def home():
        return render_template("index.html", count=len(catalogue), colours=list(COLOURS), garments=list(GARMENTS))

    @app.get("/healthz")
    def health():
        return jsonify(status="ok")

    @app.post("/api/recommend")
    def recommendations():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise BadRequest("Send the occasion and the budget.")
        budget = data.get("budget")
        if isinstance(budget, bool) or not isinstance(budget, int) or not 1 <= budget <= MAX_BUDGET:
            raise BadRequest(f"The budget must be from ₹1 to ₹{MAX_BUDGET:,}.")
        items, within_budget = recommend(
            catalogue,
            wearer=choice(data.get("wearer"), ("women", "men"), "who it is for"),
            occasion=choice(data.get("occasion"), OCCASIONS, "an occasion"),
            budget=budget,
            colours=choices(data.get("colours", []), COLOURS, "colours"),
            garments=choices(data.get("garments", []), GARMENTS, "garments"),
            sort=choice(data.get("sort", "match"), SORTS, "an order"),
        )
        return jsonify(items=items, within_budget=within_budget)

    @app.get("/api/search")
    def find():
        text = request.args.get("q", "")[:80]
        wearer = request.args.get("wearer")
        return jsonify(items=search(catalogue, text, wearer if wearer in ("women", "men") else None))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)))
