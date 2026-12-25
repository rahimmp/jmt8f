import os
import requests
from flask import Flask, render_template, request, abort

app = Flask(__name__)

# Site-owned session cookie settings. Configure these through Railway Variables.
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-before-deploy")
app.config.update(
    SESSION_COOKIE_NAME=os.getenv("SITE_SESSION_COOKIE_NAME", "ra7_cinema_session"),
    SESSION_COOKIE_HTTPONLY=os.getenv("SITE_COOKIE_HTTPONLY", "true").lower() == "true",
    SESSION_COOKIE_SECURE=os.getenv("SITE_COOKIE_SECURE", "true").lower() == "true",
    SESSION_COOKIE_SAMESITE=os.getenv("SITE_COOKIE_SAMESITE", "Lax"),
    PERMANENT_SESSION_LIFETIME=int(os.getenv("SITE_SESSION_LIFETIME_SECONDS", "1209600")),
)

TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip()
TMDB_BASE = "https://api.themoviedb.org/3"
IMAGE_BASE = "https://image.tmdb.org/t/p/w500"

DEMO_MOVIES = [
    {"id": 1, "title": "The Last Horizon", "overview": "A crew faces the unknown beyond the edge of mapped space.", "poster": "", "year": "2025", "rating": "8.2", "genre": "Sci-Fi", "youtube_id": ""},
    {"id": 2, "title": "Midnight Run", "overview": "One night. One city. A race against time.", "poster": "", "year": "2024", "rating": "7.8", "genre": "Action", "youtube_id": ""},
    {"id": 3, "title": "Echoes of Yesterday", "overview": "A forgotten secret changes everything.", "poster": "", "year": "2023", "rating": "8.0", "genre": "Drama", "youtube_id": ""},
    {"id": 4, "title": "Deep Blue", "overview": "A mysterious discovery beneath the ocean.", "poster": "", "year": "2025", "rating": "7.6", "genre": "Adventure", "youtube_id": ""},
]

def tmdb_request(path, params=None):
    if not TMDB_API_KEY:
        return None
    query = dict(params or {})
    query["api_key"] = TMDB_API_KEY
    try:
        response = requests.get(f"{TMDB_BASE}{path}", params=query, timeout=12)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None

def normalize_movie(item):
    return {
        "id": item.get("id"),
        "title": item.get("title") or item.get("name") or "Untitled",
        "overview": item.get("overview") or "No description available.",
        "poster": f'{IMAGE_BASE}{item["poster_path"]}' if item.get("poster_path") else "",
        "year": (item.get("release_date") or "")[:4],
        "rating": f'{item.get("vote_average", 0):.1f}',
        "genre": "Movie",
        "youtube_id": ""
    }

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

@app.route("/")
def home():
    data = tmdb_request("/movie/popular", {"language": "en-US", "page": 1})
    movies = [normalize_movie(x) for x in data.get("results", [])] if data else DEMO_MOVIES
    featured = movies[0] if movies else DEMO_MOVIES[0]
    return render_template("index.html", movies=movies, featured=featured, query="")

@app.route("/search")
def search():
    query = request.args.get("q", "").strip()
    if not query:
        return render_template("index.html", movies=DEMO_MOVIES, featured=DEMO_MOVIES[0], query="")
    data = tmdb_request("/search/movie", {"query": query, "include_adult": "false", "language": "en-US", "page": 1})
    movies = [normalize_movie(x) for x in data.get("results", [])] if data else [
        m for m in DEMO_MOVIES if query.lower() in m["title"].lower() or query.lower() in m["genre"].lower()
    ]
    featured = movies[0] if movies else DEMO_MOVIES[0]
    return render_template("index.html", movies=movies, featured=featured, query=query)

@app.route("/movie/<int:movie_id>")
def movie_detail(movie_id):
    movie = None
    if TMDB_API_KEY:
        data = tmdb_request(f"/movie/{movie_id}", {"language": "en-US"})
        if data:
            movie = normalize_movie(data)
    if not movie:
        movie = next((m for m in DEMO_MOVIES if m["id"] == movie_id), None)
    if not movie:
        abort(404)
    return render_template("movie.html", movie=movie)

@app.route("/watch/<int:movie_id>")
def watch(movie_id):
    movie = None
    if TMDB_API_KEY:
        data = tmdb_request(f"/movie/{movie_id}", {"language": "en-US"})
        if data:
            movie = normalize_movie(data)
    if not movie:
        movie = next((m for m in DEMO_MOVIES if m["id"] == movie_id), None)
    if not movie:
        abort(404)
    # Playback is only shown when an authorized YouTube video ID is configured for this title.
    return render_template("player.html", movie=movie)

@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
