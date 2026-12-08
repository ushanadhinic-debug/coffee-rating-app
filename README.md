# Coffee Rating Application

A voting app where every click adds a vote that is stored in a SQLite database. Python (Flask) backend, one HTML page, `fetch()` for voting.

## Features
- SQLite table `items` (`id`, `name`, `votes`) with 6 coffees added on first run
- `GET /items` lists the coffees, sorted by votes (highest first)
- `POST /items/<id>/vote` adds one vote and returns the updated item
- The vote is counted in SQL (`UPDATE items SET votes = votes + 1 WHERE id = ?`), so fast repeated clicks - even from several users at once - are all counted
- Each coffee has a **Vote** button; the count on the page is updated from the server reply
- The list is sorted by votes and the leader is highlighted
- Voting for an item that does not exist returns **404** with a JSON message
- Votes are kept after a server restart
- The page refreshes every few seconds to show other people's votes
- Share-of-votes bars, total count, dark mode
- Unit tests (including a concurrent-voting test)

## Setup
```bash
git clone <your-repo-url>
cd coffee-rating-app
python -m venv venv
# Windows: venv\Scripts\activate
source venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
python app.py
```
Open http://127.0.0.1:5000 in your browser. `coffee.db` is created automatically on first run.

## Run the tests
```bash
python -m unittest discover tests
```

## Try the API
```bash
curl http://127.0.0.1:5000/items
curl -X POST http://127.0.0.1:5000/items/1/vote      # -> updated item
curl -X POST http://127.0.0.1:5000/items/9999/vote   # -> 404
```

## Screenshot
![Screenshot](Screenshot_20261208_152317.jpg)

## Project structure
```
app.py              Flask app factory, database and routes
requirements.txt
templates/
  base.html         shared layout
  home.html         voting page
static/
  style.css
  app.js            fetch() calls, sorting, leader highlight
tests/
  test_app.py
```
