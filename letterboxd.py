# from flask import Flask, render_template, redirect, url_for, request, jsonify
# import requests
# from bs4 import BeautifulSoup
# import re
# import os
# from concurrent.futures import ThreadPoolExecutor, as_completed
# import concurrent.futures
# from datetime import datetime
# from oauth2client.service_account import ServiceAccountCredentials
# from dotenv import load_dotenv
# import time
# import random
# from collections import defaultdict

# from config import load_config
# from cache import is_cache_valid, load_cache, save_cache, CACHE_FILE, flush_cache
# from scraper import get_all_user_logs, did_user_watch_movie, user_watched_last_film
# from utils import expand_short_url, build_stats, slugify
# from db import get_watchlist_sheet, get_users_sheet, get_nominations_sheet, get_selected_sheet, get_meetings_sheet, get_selected_records, get_meetings_records

# app = Flask(__name__)

# # -------------- Config ------------------
# CONFIG = load_config()
# USERNAMES = CONFIG['usernames']
# MOVIES = CONFIG['movies']
# load_dotenv()

# def parse_time(t):
#     try:
#         return datetime.strptime(t, "%H:%M")
#     except Exception:
#         return None

# def get_poster(movie_title, release_year):
#     # Your TMDb API key
#     #API_KEY = os.getenv('API_KEY')
#     API_KEY = os.environ.get('API_KEY', os.getenv('API_KEY'))

#     # Movie title and release year
#     #movie_title = 'The Count of Monte Cristo'
#     #release_year = 2024
#     print(movie_title, release_year)
#     # Search for the movie on TMDb
#     search_url = f'https://api.themoviedb.org/3/search/movie?api_key={API_KEY}&query={movie_title}&year={release_year}'
#     search_response = requests.get(search_url).json()

#     # Check if the movie was found
#     if search_response['results']:
#         # Assuming the first result is the correct one
#         movie = search_response['results'][0]
#         print(search_response)
#         movie_id = movie['id']
#         movie_title = movie['title']
#         movie_release_date = movie['release_date']
        
#         # Get movie details using the movie ID
#         details_url = f'https://api.themoviedb.org/3/movie/{movie_id}?api_key={API_KEY}'
#         details_response = requests.get(details_url).json()
        
#         # Construct the full poster URL
#         poster_path = details_response['poster_path']
#         poster_url = f'https://image.tmdb.org/t/p/w500{poster_path}'
        
#         print(f"Movie: {movie_title} ({movie_release_date})")
#         print(f"Poster URL: {poster_url}")
#     else:
#         print("Movie not found.")
#     return poster_url

# def get_poster(movie_id):
#     # Your TMDb API key
#     #API_KEY = os.getenv('API_KEY')
#     API_KEY = os.environ.get('API_KEY', os.getenv('API_KEY'))
        
#     # Get movie details using the movie ID
#     details_url = f'https://api.themoviedb.org/3/movie/{movie_id}?api_key={API_KEY}'
#     details_response = requests.get(details_url).json()
    
#     # Construct the full poster URL
#     poster_path = details_response['poster_path']
#     poster_url = f'https://image.tmdb.org/t/p/w500{poster_path}'
    
#     if poster_url:
#         print(f"Poster URL: {poster_url}")
#     else:
#         print("Movie not found.")
#     return poster_url

# # -------------- Routes ------------------
# @app.route('/')
# def index():
#     start_time = time.time()  # Start timer for the entire function

#     logs_by_user = {}

#     # 🔧 Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     if is_cache_valid() and "logs" in cache and "rotw_counts" in cache:
#         print("✅ Using cached data")
#         logs_by_user = cache["logs"]
#         rotw_counts = cache["rotw_counts"]
#     else:
#         print("♻️ Recomputing cache")
#         cache = {}

#         # 🔧 Initialize review word count cache
#         review_word_counts_cache = cache.get("review_word_counts", {})

#         def fetch_or_load_logs(username):
#             print(f"⏳ Fetching diary for {username}")
#             selected_sheet = get_selected_sheet()
#             selected_records = selected_sheet.get_all_records()
#             selected_slugs = [row["SLUG"] for row in selected_records if "SLUG" in row]
#             logs = get_all_user_logs(username, selected_slugs, review_word_counts_cache)
#             return username, logs

#         user_sheet = get_users_sheet()
#         usernames = [row[0] for row in user_sheet.get_all_values()[1:]]

#         for username in usernames:
#             username, logs = fetch_or_load_logs(username)
#             logs_by_user[username] = logs

#         # ✅ Recalculate ROTW counts
#         selected_sheet = get_selected_sheet()
#         selected_records = selected_sheet.get_all_records()
#         rotw_counts = defaultdict(int)

#         for record in selected_records:
#             rotw_value = record.get("ROTW", "")
#             if rotw_value:
#                 for username in map(str.strip, rotw_value.split(",")):
#                     rotw_counts[username] += 1

#         # 🔧 Update cache with logs, ROTW counts, and review word counts
#         cache["logs"] = logs_by_user
#         cache["rotw_counts"] = rotw_counts
#         cache["review_word_counts"] = review_word_counts_cache
#         save_cache(cache)

#     end_time = time.time()
#     print(f"✅ Total index() execution time: {end_time - start_time:.2f} seconds")

#     selected_sheet = get_selected_sheet()
#     selected_records = selected_sheet.get_all_records()

#     return render_template('index.html', **build_stats(logs_by_user, selected_records, rotw_counts))

# @app.route('/refresh/<username>', methods=['POST'])
# def refresh_user(username):
#     """
#     Refresh the logs for a specific user and update the cache.
#     """
#     # Fetch the list of SLUGs from the Selected sheet
#     selected_sheet = get_selected_sheet()
#     selected_records = selected_sheet.get_all_records()
#     selected_slugs = [row["SLUG"] for row in selected_records if "SLUG" in row]

#     # Fetch logs for the user for all selected movies
#     logs = []
#     for movie_slug in selected_slugs:
#         user_logs = get_all_user_logs(username, movie_slug)
#         logs.extend(user_logs)  # Combine logs for all movies

#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Update the logs for the user in the cache
#     if "logs" not in cache:
#         cache["logs"] = {}
#     cache["logs"][username] = logs

#     # Save the updated cache
#     save_cache(cache)

#     return redirect(url_for('index'))

# @app.route('/parse-movie', methods=['POST'])
# def parse_movie():
#     link = request.form.get('url')
#     if not link:
#         return jsonify({"error": "Missing URL"}), 400

#     full_url = expand_short_url(link)
#     match = re.search(r'/film/([^/]+)/', full_url)
#     if not match:
#         return jsonify({"error": "Invalid Letterboxd link"}), 400

#     slug = match.group(1)
#     resp = requests.get(full_url)
#     soup = BeautifulSoup(resp.text, 'html.parser')
#     title_tag = soup.find('meta', property='og:title')
#     title = title_tag['content'] if title_tag else slug.replace('-', ' ').title()

#     return jsonify({"title": title, "slug": slug, "url": full_url})

# @app.route('/watchlist')
# def watchlist():
#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Check if the Watchlist and Selected records are already cached
#     cached_watchlist_records = cache.get("watchlist_records")
#     cached_selected_records = cache.get("selected_records")

#     if cached_watchlist_records and cached_selected_records:
#         print("✅ Using cached data for Watchlist and Selected records")
#         watchlist_records = cached_watchlist_records
#         selected_records = cached_selected_records
#     else:
#         print("♻️ Fetching data and updating cache for Watchlist and Selected records")
#         # Fetch data from the sheets
#         watchlist_sheet = get_watchlist_sheet()
#         selected_sheet = get_selected_sheet()

#         watchlist_records = watchlist_sheet.get_all_records()
#         selected_records = selected_sheet.get_all_records()

#         # Update the cache
#         cache["watchlist_records"] = watchlist_records
#         cache["selected_records"] = selected_records
#         save_cache(cache)

#     # Normalize boolean fields in the Watchlist
#     for row in watchlist_records:
#         row["IS_WATCHED"] = str(row.get("IS_WATCHED", "")).upper() == "TRUE"
#         row["IS_NOMINATED"] = str(row.get("IS_NOMINATED", "")).upper() == "TRUE"
#         row["IS_SELECTED"] = str(row.get("IS_SELECTED", "")).upper() == "TRUE"
#         row["VOTED_BY"] = row.get("VOTED_BY", "").split(",") if row.get("VOTED_BY") else []

#     # Normalize fields in the Selected sheet
#     for row in selected_records:
#         row["IS_WATCHED"] = True  # All movies in the Selected tab are considered watched
#         row["WATCH_DATE"] = datetime.strptime(row.get("WATCHED_DATE", ""), '%m/%d/%Y') if row.get("WATCHED_DATE") else None

#     # Find the movie in the Watchlist where IS_SELECTED = TRUE
#     selected_movie = next((row for row in watchlist_records if row["IS_SELECTED"]), None)

#     # Remove duplicates: Exclude movies from Watchlist that are already in Selected
#     selected_slugs = {row["SLUG"] for row in selected_records}
#     filtered_watchlist_records = [row for row in watchlist_records if row["SLUG"] not in selected_slugs]

#     # Sort the Nominated records from the Watchlist
#     sorted_nominated_records = sorted(
#         [row for row in filtered_watchlist_records if row["IS_NOMINATED"]],
#         key=lambda x: x["DATE_ADDED"]  # Sort by date added (optional)
#     )

#     # Sort the remaining records (not nominated and not watched)
#     sorted_remaining_records = sorted(
#         [row for row in filtered_watchlist_records if not row["IS_NOMINATED"] and not row["IS_WATCHED"] and not row["IS_SELECTED"]],
#         key=lambda x: x["DATE_ADDED"]  # Sort by date added (optional)
#     )

#     # Sort the Watched records from the Selected table (oldest to most recent)
#     sorted_watched_records = sorted(
#         [row for row in selected_records if row["WATCH_DATE"]],
#         key=lambda x: x["WATCH_DATE"]  # Sort by ascending order
#     )

#     # Combine all sorted records
#     combined_records = []
#     if selected_movie:
#         combined_records.append(selected_movie)  # Add the selected movie first
#     combined_records += sorted_nominated_records + sorted_remaining_records + sorted_watched_records

#     # Load logs for ratings (from cache if available)
#     logs_by_user = {}
#     cache_logs = cache.get("logs")
#     if cache_logs:
#         logs_by_user = cache_logs

#     # Build a mapping from SLUG to selected record for quick lookup
#     selected_by_slug = {row["SLUG"]: row for row in selected_records}

#     # Build a mapping from SLUG to all ratings from logs
#     ratings_by_slug = defaultdict(list)
#     for user_logs in logs_by_user.values():
#         for log in user_logs:
#             slug = log.get("url", "").rstrip("/").split("/")[-1]
#             if log.get("rating") is not None:
#                 ratings_by_slug[slug].append(log["rating"])

#     # Annotate each movie with WATCHED_DATE and AVG_RATING if watched
#     for row in combined_records:
#         slug = row.get("SLUG")
#         selected_row = selected_by_slug.get(slug)
#         if selected_row and selected_row.get("WATCHED_DATE"):
#             row["WATCHED_DATE"] = selected_row["WATCHED_DATE"]
#             ratings = ratings_by_slug.get(slug, [])
#             row["AVG_RATING"] = round(sum(ratings) / len(ratings), 2) if ratings else None
#         else:
#             row["WATCHED_DATE"] = None
#             row["AVG_RATING"] = None

#     # Load usernames from the Users sheet
#     user_sheet = get_users_sheet()
#     usernames = [row[0] for row in user_sheet.get_all_values()[1:]]

#     return render_template("watchlist.html", movies=combined_records, usernames=usernames)

# @app.route('/add-movie', methods=['POST'])
# def add_movie():
#     url = request.form.get('url')
#     added_by = request.form.get('username')

#     if not url or not added_by:
#         return jsonify({"error": "Missing data"}), 400

#     full_url = expand_short_url(url)
#     match = re.search(r'/film/([^/]+)/', full_url)
#     if not match:
#         return jsonify({"error": "Invalid Letterboxd link"}), 400

#     slug = match.group(1)

#     try:
#         resp = requests.get(full_url)
#         soup = BeautifulSoup(resp.text, 'html.parser')

#         # Extract the data-tmdb-id attribute from the <body> tag
#         body_tag = soup.find('body')
#         tmdb_id = body_tag['data-tmdb-id'] if body_tag and 'data-tmdb-id' in body_tag.attrs else None
#         print(tmdb_id)
#         poster_url = get_poster(tmdb_id)

#         # Extract the movie title
#         title_tag = soup.find('meta', property='og:title')
#         title = title_tag['content'] if title_tag else slug.replace('-', ' ').title()

#         # Regular expression to match the year in parentheses
#         match = re.search(r'\((\d{4})\)', title)

#         # Extract the year if a match is found
#         year = match.group(1) if match else None

#         # Remove the year from the title
#         clean_title = re.sub(r'\s*\(\d{4}\)', '', title)

#         print(poster_url)

#     except Exception as e:
#         return jsonify({"error": f"Error fetching movie data: {e}"}), 500

#     date_added = datetime.now().strftime('%m/%d/%Y')

#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the watchlist sheet
#     sheet = get_watchlist_sheet()

#     # Add the movie to the watchlist sheet
#     sheet.append_row([
#         clean_title,
#         slug,
#         full_url,
#         added_by,
#         date_added,
#         poster_url,
#         "FALSE",  # IS_WATCHED
#         "FALSE"   # IS_NOMINATED
#     ])

#     # Step 1: Update the cache
#     watchlist_records = cache.get("watchlist_records")
#     if not watchlist_records:
#         print("♻️ Fetching Watchlist records and updating cache")
#         watchlist_records = sheet.get_all_records()
#     else:
#         # Add the new movie to the cached watchlist
#         watchlist_records.append({
#             "TITLE": clean_title,
#             "SLUG": slug,
#             "URL": full_url,
#             "ADDED_BY": added_by,
#             "DATE_ADDED": date_added,
#             "POSTER": poster_url,
#             "IS_WATCHED": "FALSE",
#             "IS_NOMINATED": "FALSE"
#         })

#     # Step 2: Save the updated cache
#     cache["watchlist_records"] = watchlist_records
#     save_cache(cache)

#     return redirect(url_for('watchlist'))

# @app.route('/delete_movie', methods=['POST'])
# def delete_movie():
#     movie_slug = request.form.get("slug")

#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the watchlist sheet
#     sheet = get_watchlist_sheet()

#     # Get all records from the watchlist
#     watchlist_records = cache.get("watchlist_records")
#     if not watchlist_records:
#         print("♻️ Fetching Watchlist records and updating cache")
#         watchlist_records = sheet.get_all_records()
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Find the movie row by its slug
#     movie_data = sheet.findall(movie_slug)

#     if movie_data:
#         # Assuming that the movie_slug uniquely identifies the movie, we delete it
#         row = movie_data[0].row
#         sheet.delete_rows(row)

#         # Step 1: Remove the movie from the cached watchlist_records
#         watchlist_records = [row for row in watchlist_records if row["SLUG"] != movie_slug]

#         # Step 2: Update the cache
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Redirect back to the watchlist page
#     return redirect(url_for('watchlist'))

# @app.route('/mark-watched/<movie_slug>', methods=['POST'])
# def mark_watched(movie_slug):
#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the Google Sheets
#     watchlist_sheet = get_watchlist_sheet()
#     nominated_sheet = get_nominations_sheet()
#     selected_sheet = get_selected_sheet()

#     # Get all records from the watchlist
#     watchlist_records = cache.get("watchlist_records")
#     if not watchlist_records:
#         print("♻️ Fetching Watchlist records and updating cache")
#         watchlist_records = watchlist_sheet.get_all_records()
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Get all records from the nominated and selected sheets
#     nominated_records = cache.get("nominated_records")
#     if not nominated_records:
#         print("♻️ Fetching Nominated records and updating cache")
#         nominated_records = nominated_sheet.get_all_records()
#         cache["nominated_records"] = nominated_records
#         save_cache(cache)

#     selected_records = cache.get("selected_records")
#     if not selected_records:
#         print("♻️ Fetching Selected records and updating cache")
#         selected_records = selected_sheet.get_all_records()
#         cache["selected_records"] = selected_records
#         save_cache(cache)

#     # Get the headers from the watchlist sheet
#     watchlist_headers = watchlist_sheet.row_values(1)

#     # Find the movie row by its slug
#     movie = next((row for row in watchlist_records if row["SLUG"] == movie_slug), None)

#     if not movie:
#         return jsonify({"error": "Movie not found in the watchlist"}), 404

#     row_index = watchlist_records.index(movie) + 2  # Account for the header row
#     print(request.form)
#     # Get the "Review of the Week" list from the form
#     review_of_week_users = request.form.getlist('review_of_week[]')
#     print("Review of the Week Users: ", review_of_week_users)
#     review_of_week_str = ", ".join(review_of_week_users)  # Convert the list to a comma-separated string
#     # return
#     # Check if the movie is selected
#     if str(movie.get("IS_SELECTED", "")).upper() == "TRUE":
#         # Step 1: Push all IS_NOMINATED movies to the Nominated table
#         for idx, nominated_movie in enumerate(watchlist_records):
#             if str(nominated_movie.get("IS_NOMINATED", "")).upper() == "TRUE":
#                 # Prepare the data for the nominated table
#                 nominated_data = [
#                     nominated_movie["TITLE"],
#                     nominated_movie["SLUG"],
#                     nominated_movie["URL"],
#                     nominated_movie["ADDED_BY"],
#                     nominated_movie["DATE_ADDED"],
#                     nominated_movie["POSTER"],
#                     nominated_movie.get("NOMINATED_BY", ""),
#                     nominated_movie.get("VOTED_BY", "")
#                 ]

#                 # Add the movie to the nominated table
#                 nominated_sheet.append_row(nominated_data)
#                 nominated_records.append({
#                     "TITLE": nominated_movie["TITLE"],
#                     "SLUG": nominated_movie["SLUG"],
#                     "URL": nominated_movie["URL"],
#                     "ADDED_BY": nominated_movie["ADDED_BY"],
#                     "DATE_ADDED": nominated_movie["DATE_ADDED"],
#                     "POSTER": nominated_movie["POSTER"],
#                     "NOMINATED_BY": nominated_movie.get("NOMINATED_BY", ""),
#                     "VOTED_BY": nominated_movie.get("VOTED_BY", "")
#                 })

#                 # Reset IS_NOMINATED and VOTED_BY in the watchlist table
#                 nominated_row_index = idx + 2  # Account for the header row
#                 watchlist_sheet.update_cell(nominated_row_index, watchlist_headers.index("IS_NOMINATED") + 1, "FALSE")
#                 watchlist_sheet.update_cell(nominated_row_index, watchlist_headers.index("VOTED_BY") + 1, "")
#                 watchlist_sheet.update_cell(nominated_row_index, watchlist_headers.index("IS_SELECTED") + 1, "")
#                 watchlist_sheet.update_cell(nominated_row_index, watchlist_headers.index("NOMINATED_BY") + 1, "")

#                 # Update the cache for the nominated movie
#                 nominated_movie["IS_NOMINATED"] = "FALSE"
#                 nominated_movie["VOTED_BY"] = ""
#                 nominated_movie["IS_SELECTED"] = ""
#                 nominated_movie["NOMINATED_BY"] = ""

#         print("ROTW: ", review_of_week_str)
#         # Step 2: Push the IS_SELECTED movie to the Selected table
#         selected_data = [
#             movie["TITLE"],
#             movie["SLUG"],
#             movie["URL"],
#             movie["ADDED_BY"],
#             movie["DATE_ADDED"],
#             movie["POSTER"],
#             movie.get("NOMINATED_BY", ""),
#             movie.get("VOTED_BY", ""),
#             datetime.now().strftime('%m/%d/%Y'),  # WATCHED_DATE
#             review_of_week_str  # Add the ROTW column with the list of names
#         ]

#         # Add the movie to the selected table
#         selected_sheet.append_row(selected_data)
#         selected_records.append({
#             "TITLE": movie["TITLE"],
#             "SLUG": movie["SLUG"],
#             "URL": movie["URL"],
#             "ADDED_BY": movie["ADDED_BY"],
#             "DATE_ADDED": movie["DATE_ADDED"],
#             "POSTER": movie["POSTER"],
#             "NOMINATED_BY": movie.get("NOMINATED_BY", ""),
#             "VOTED_BY": movie.get("VOTED_BY", ""),
#             "WATCHED_DATE": datetime.now().strftime('%m/%d/%Y'),
#             "ROTW": review_of_week_str  # Add the ROTW field to the cache
#         })

#         # Reset IS_SELECTED in the watchlist table
#         watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_SELECTED") + 1, "")
#         movie["IS_SELECTED"] = ""

#     # Step 3: Mark the movie as watched (IS_WATCHED = TRUE)
#     is_watched_col = watchlist_headers.index("IS_WATCHED") + 1  # Find the column for IS_WATCHED
#     watchlist_sheet.update_cell(row_index, is_watched_col, "TRUE")  # Update the cell to TRUE
#     movie["IS_WATCHED"] = "TRUE"

#     # Reset IS_SELECTED, IS_NOMINATED, NOMINATED_BY, and VOTED_BY in the watchlist table
#     watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_SELECTED") + 1, "")
#     watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_NOMINATED") + 1, "")
#     watchlist_sheet.update_cell(row_index, watchlist_headers.index("NOMINATED_BY") + 1, "")
#     watchlist_sheet.update_cell(row_index, watchlist_headers.index("VOTED_BY") + 1, "")
#     movie["IS_SELECTED"] = ""
#     movie["IS_NOMINATED"] = ""
#     movie["NOMINATED_BY"] = ""
#     movie["VOTED_BY"] = ""

#     # Step 4: Update the cache
#     cache["watchlist_records"] = watchlist_records
#     cache["nominated_records"] = nominated_records
#     cache["selected_records"] = selected_records
#     save_cache(cache)

#     return redirect(url_for('watchlist'))

# @app.route('/mark-unwatched/<movie_slug>', methods=['POST'])
# def mark_unwatched(movie_slug):
#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the watchlist sheet
#     sheet = get_watchlist_sheet()

#     # Get all records from the watchlist
#     watchlist_records = cache.get("watchlist_records")
#     if not watchlist_records:
#         print("♻️ Fetching Watchlist records and updating cache")
#         watchlist_records = sheet.get_all_records()
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Step 1: Find the movie in the watchlist by its slug
#     movie = next((row for row in watchlist_records if row["SLUG"] == movie_slug), None)

#     if movie:
#         # Step 2: Update the IS_WATCHED column in the sheet
#         row_index = watchlist_records.index(movie) + 2  # Account for the header row
#         is_watched_col = sheet.row_values(1).index("IS_WATCHED") + 1  # Find the column for IS_WATCHED
#         sheet.update_cell(row_index, is_watched_col, "FALSE")  # Update the cell to FALSE

#         # Step 3: Update the cache
#         movie["IS_WATCHED"] = "FALSE"
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Redirect back to the watchlist page
#     return redirect(url_for('watchlist'))

# @app.route('/nominate', methods=['POST'])
# def nominate_movie():
#     slug = request.form.get("slug")
#     username = request.form.get("username")

#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the watchlist sheet
#     sheet = get_watchlist_sheet()

#     # Get all records from the watchlist
#     watchlist_records = cache.get("watchlist_records")
#     if not watchlist_records:
#         print("♻️ Fetching Watchlist records and updating cache")
#         watchlist_records = sheet.get_all_records()
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Step 1: Find the movie in the watchlist by its slug
#     for idx, row in enumerate(watchlist_records):
#         if row["SLUG"] == slug:
#             row_index = idx + 2  # header is row 1

#             # Step 2: Update the IS_NOMINATED and NOMINATED_BY fields in the sheet
#             sheet.update_cell(row_index, sheet.row_values(1).index("IS_NOMINATED") + 1, "TRUE")
#             sheet.update_cell(row_index, sheet.row_values(1).index("NOMINATED_BY") + 1, username)

#             # Step 3: Update the cache
#             row["IS_NOMINATED"] = "TRUE"
#             row["NOMINATED_BY"] = username
#             cache["watchlist_records"] = watchlist_records
#             save_cache(cache)
#             break

#     return redirect(url_for("watchlist"))

# @app.route('/remove_nomination', methods=['POST'])
# def remove_nomination():
#     slug = request.form.get("slug")

#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the watchlist sheet
#     sheet = get_watchlist_sheet()

#     # Get all records from the watchlist
#     watchlist_records = cache.get("watchlist_records")
#     if not watchlist_records:
#         print("♻️ Fetching Watchlist records and updating cache")
#         watchlist_records = sheet.get_all_records()
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Step 1: Find the movie in the watchlist by its slug
#     for idx, row in enumerate(watchlist_records):
#         if row["SLUG"] == slug:
#             row_index = idx + 2  # Account for the header row

#             # Step 2: Update the IS_NOMINATED, NOMINATED_BY, and VOTED_BY fields in the sheet
#             sheet.update_cell(row_index, sheet.row_values(1).index("IS_NOMINATED") + 1, "FALSE")
#             sheet.update_cell(row_index, sheet.row_values(1).index("NOMINATED_BY") + 1, "")
#             sheet.update_cell(row_index, sheet.row_values(1).index("VOTED_BY") + 1, "")

#             # Step 3: Update the cache
#             row["IS_NOMINATED"] = "FALSE"
#             row["NOMINATED_BY"] = ""
#             row["VOTED_BY"] = ""
#             cache["watchlist_records"] = watchlist_records
#             save_cache(cache)
#             break

#     return redirect(url_for("watchlist"))

# @app.route('/vote_movie', methods=['POST'])
# def vote_movie():
#     slug = request.form.get("slug")
#     username = request.form.get("username")  # Get the username from the dropdown

#     if not username:
#         return redirect(url_for("watchlist"))  # Redirect if no username is provided

#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the watchlist sheet
#     sheet = get_watchlist_sheet()

#     # Get all records from the watchlist
#     watchlist_records = cache.get("watchlist_records")
#     if not watchlist_records:
#         print("♻️ Fetching Watchlist records and updating cache")
#         watchlist_records = sheet.get_all_records()
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Step 1: Find the movie in the watchlist by its slug
#     for idx, row in enumerate(watchlist_records):
#         if row["SLUG"] == slug:
#             row_index = idx + 2  # Row index in Google Sheets (1-based index)
#             voted_by = row.get("VOTED_BY", "")

#             # Split the current voted_by list into a list of users and strip whitespace
#             voted_by_list = [user.strip() for user in voted_by.split(",")] if voted_by else []

#             if username.strip() in voted_by_list:
#                 # If the user has already voted, remove their vote
#                 voted_by_list.remove(username.strip())
#             else:
#                 # If the user hasn't voted, add their vote
#                 voted_by_list.append(username.strip())

#             # Update the VOTED_BY field in the sheet
#             new_voted_by = ", ".join(voted_by_list)
#             sheet.update_cell(row_index, sheet.row_values(1).index("VOTED_BY") + 1, new_voted_by)

#             # Step 2: Update the cache
#             row["VOTED_BY"] = new_voted_by
#             cache["watchlist_records"] = watchlist_records
#             save_cache(cache)
#             break

#     return redirect(url_for("watchlist"))

# @app.route('/winning_movie', methods=['POST'])
# def winning_movie():
#     slug = request.form.get("slug")
    
#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the watchlist sheet
#     watchlist_sheet = get_watchlist_sheet()

#     # Get all records from the watchlist
#     watchlist_records = cache.get("watchlist_records")
#     if not watchlist_records:
#         print("♻️ Fetching Watchlist records and updating cache")
#         watchlist_records = watchlist_sheet.get_all_records()
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     # Step 1: Find the movie in the watchlist by its slug
#     movie = next((row for row in watchlist_records if row["SLUG"] == slug), None)

#     if not movie:
#         return jsonify({"error": "Movie not found in the watchlist"}), 404

#     # Step 2: Update the IS_NOMINATED flag to FALSE and IS_SELECTED flag to TRUE
#     try:
#         row_index = watchlist_records.index(movie) + 2  # Account for the header row
#         watchlist_headers = watchlist_sheet.row_values(1)

#         # Prepare the updated row data
#         movie["IS_NOMINATED"] = "FALSE"
#         movie["IS_SELECTED"] = "TRUE"

#         # Update the sheet
#         watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_NOMINATED") + 1, "FALSE")
#         watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_SELECTED") + 1, "TRUE")

#         # Update the cache
#         cache["watchlist_records"] = watchlist_records
#         save_cache(cache)

#     except Exception as e:
#         print(f"❌ Error updating movie: {e}")
#         return jsonify({"error": "An error occurred while updating the movie."}), 500

#     return redirect(url_for("watchlist"))

# @app.route('/clear-cache', methods=['GET'])
# def clear_cache():
#     """
#     Endpoint to clear the cache file.
#     """
#     try:
#         flush_cache() # Delete the cache file
#         return jsonify({"message": "Cache cleared successfully."}), 200
#     except Exception as e:
#         return jsonify({"error": f"An error occurred while clearing the cache: {e}"}), 500

# # @app.route('/generate-voters', methods=['GET'])
# # def generate_voters():
# #     """
# #     Endpoint to generate 3 random voters from the usernames table.
# #     Only considers users who have watched the latest movie.
# #     """
# #     # Load the cache if it exists
# #     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

# #     # Get the Selected records from the cache or fetch them
# #     selected_records = cache.get("selected_records")
# #     if not selected_records:
# #         print("♻️ Fetching Selected records and updating cache")
# #         selected_sheet = get_selected_sheet()
# #         selected_records = selected_sheet.get_all_records()
# #         cache["selected_records"] = selected_records
# #         save_cache(cache)

# #     if not selected_records:
# #         return jsonify({"error": "No movies found in the Selected table."}), 400

# #     # Get the latest movie (last entry in the Selected table)
# #     latest_movie = selected_records[-1]
# #     latest_movie_slug = latest_movie.get("SLUG")

# #     if not latest_movie_slug:
# #         return jsonify({"error": "Latest movie does not have a valid slug."}), 400

# #     # Load logs from the cache or fallback to checking each user individually
# #     logs_by_user = cache.get("logs")
# #     eligible_users = []

# #     if logs_by_user:
# #         print("✅ Using cached logs")
# #         # Filter users who have watched the latest movie using cached logs
# #         for username, logs in logs_by_user.items():
# #             if any(log.get("url").endswith(f"{latest_movie_slug}/") for log in logs):
# #                 eligible_users.append(username)
# #     else:
# #         print("♻️ Logs not found in cache. Checking each user individually.")
# #         user_sheet = get_users_sheet()
# #         usernames = [row[0] for row in user_sheet.get_all_values()[1:]]  # Skip the header row

# #         # Check each user individually using `did_user_watch_movie`
# #         for username in usernames:
# #             if did_user_watch_movie(username, latest_movie_slug):
# #                 eligible_users.append(username)

# #     # if len(eligible_users) < 3:
# #     #     return jsonify({"error": "Not enough eligible users to generate voters."}), 400

# #     # Select 3 random voters from the eligible users
# #     random_voters = random.sample(eligible_users, 3)
# #     return jsonify({"voters": random_voters}), 200

# @app.route('/generate-voters', methods=['GET'])
# def generate_voters():
#     """
#     Endpoint to generate 3 random voters from the usernames table.
#     Only considers users who have watched the latest movie (checked live via tag page).
#     """
#     print("🔄 Starting generate_voters endpoint")

#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}
#     print(f"📦 Cache loaded: {bool(cache)}")

#     # Get the Selected records from the cache or fetch them
#     selected_records = cache.get("selected_records")
#     if not selected_records:
#         print("♻️ Fetching Selected records and updating cache")
#         selected_sheet = get_selected_sheet()
#         selected_records = selected_sheet.get_all_records()
#         cache["selected_records"] = selected_records
#         save_cache(cache)
#     else:
#         print(f"✅ Using {len(selected_records)} selected records from cache")

#     if not selected_records:
#         print("❌ No movies found in the Selected table.")
#         return jsonify({"error": "No movies found in the Selected table."}), 400

#     # Get the latest movie (last entry in the Selected table)
#     latest_movie = selected_records[-1]
#     latest_movie_slug = latest_movie.get("SLUG")
#     print(f"🎬 Latest movie slug: {latest_movie_slug}")

#     if not latest_movie_slug:
#         print("❌ Latest movie does not have a valid slug.")
#         return jsonify({"error": "Latest movie does not have a valid slug."}), 400

#     # Get all usernames
#     user_sheet = get_users_sheet()
#     usernames = [row[0] for row in user_sheet.get_all_values()[1:]]
#     print(f"👥 Usernames loaded: {usernames}")

#     # Check each user using the new function
#     eligible_users = []
#     for username in usernames:
#         print(f"🔍 Checking if {username} watched {latest_movie_slug}...")
#         watched = user_watched_last_film(username, latest_movie_slug)
#         print(f"    {username} watched: {watched}")
#         if watched:
#             eligible_users.append(username)

#     print(f"✅ Eligible users: {eligible_users}")

#     sample_size = min(3, len(eligible_users))
#     # if len(eligible_users) < 3:
#     #     print("❌ Not enough eligible users to generate voters.")
#     #     return jsonify({"error": "Not enough eligible users to generate voters."}), 400

#     random_voters = random.sample(eligible_users, sample_size)
#     print(f"🎲 Selected voters: {random_voters}")
#     return jsonify({"voters": random_voters}), 200

# @app.route('/meetings')
# def meetings():
#     print("🔄 Loading meetings page")
#     meetings_records = get_meetings_records()
#     print(f"📅 Loaded {len(meetings_records)} meetings from sheet")
#     meetings_records.sort(key=lambda m: m.get("DATE", ""), reverse=False)
#     selected_movies = get_selected_records()
#     print(f"🎬 Loaded {len(selected_movies)} movies from Selected sheet")
#     user_sheet = get_users_sheet()
#     usernames = [row[0] for row in user_sheet.get_all_values()[1:]]
#     print(f"👥 Loaded {len(usernames)} usernames")
#     now = datetime.now()
#     print(f"🕒 Current datetime: {now}")

#     # Add duration to each meeting
#     for meeting in meetings_records:
#         start = parse_time(meeting.get("START_TIME", ""))
#         end = parse_time(meeting.get("END_TIME", ""))
#         if start and end:
#             duration = end - start
#             total_minutes = int(duration.total_seconds() // 60)
#             hours = total_minutes // 60
#             minutes = total_minutes % 60
#             if hours > 0:
#                 if minutes > 0:
#                     meeting["DURATION"] = f"{hours} hr {minutes} min"
#                 else:
#                     meeting["DURATION"] = f"{hours} hr"
#             else:
#                 meeting["DURATION"] = f"{minutes} min"
#         else:
#             meeting["DURATION"] = "—"

#     return render_template(
#         "meetings.html",
#         meetings=meetings_records,
#         selected_movies=selected_movies,
#         usernames=usernames,
#         now=now
#     )

# @app.route('/add_meeting', methods=['POST'])
# def add_meeting():
#     print("➕ Adding a new meeting")
#     meetings_sheet = get_meetings_sheet()
#     selected_sheet = get_selected_sheet()
#     selected_records = selected_sheet.get_all_records()
#     movie_slug = request.form.get('movie_slug')
#     print(f"  - Movie slug: {movie_slug}")
#     movie = next((m for m in selected_records if m['SLUG'] == movie_slug), None)
#     movie_name = movie['TITLE'] if movie else ''
#     # --- Date formatting ---
#     date = request.form.get('date')
#     if date:
#         date_obj = datetime.strptime(date, '%Y-%m-%d')
#         date_str = date_obj.strftime('%m/%d/%Y')
#     else:
#         date_str = ''
#     print(f"  - Date: {date_str}")
#     # --- Time formatting ---
#     start_time = request.form.get('start_time')  # '19:23'
#     end_time = request.form.get('end_time')
#     print(f"  - Start time: {start_time}")
#     print(f"  - End time: {end_time}")
#     participants = request.form.get('participants', '')
#     print(f"  - Participants: {participants}")

#     meetings_sheet.append_row([
#         date_str,
#         movie_name,
#         movie_slug,
#         start_time,
#         end_time,
#         participants
#     ])
#     print("✅ Meeting added to sheet")

#     # Update the cache
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}
#     meetings_records = cache.get("meetings_records") or []
#     meetings_records.append({
#         "DATE": date_str,
#         "MOVIE_NAME": movie_name,
#         "MOVIE_SLUG": movie_slug,
#         "START_TIME": start_time,
#         "END_TIME": end_time,
#         "PARTICIPANTS": participants
#     })
#     cache["meetings_records"] = meetings_records
#     save_cache(cache)

#     return redirect(url_for('meetings'))

# if __name__ == '__main__':
#     port = int(os.environ.get('PORT', 5000))
#     app.run(host='0.0.0.0', port=port)

from flask import Flask, render_template, redirect, url_for, request, jsonify
import requests
from bs4 import BeautifulSoup
import re
import os
import json
from datetime import datetime
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv
import time
import random
from collections import defaultdict
from cache import load_cache, save_cache, CACHE_FILE, flush_cache, load_all_stats_caches_in_memory
from scraper import user_watched_last_film
from letterboxd_rss import get_all_user_logs, user_watched_film as user_watched_last_film_optimized, refresh_film_for_all_users, load_film_logs_by_user
from scraper_optimized import get_user_number_of_movies_watched
from utils import expand_short_url
from utils_optimized import get_rotw_counts, build_stats, movies_after_date
from db import get_watchlist_sheet, get_users_sheet, get_nominations_sheet, get_selected_sheet, get_meetings_sheet, get_selected_records, get_meetings_records

app = Flask(__name__)

def _one_decimal(value):
    from decimal import Decimal, ROUND_HALF_UP
    return Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

app.jinja_env.filters["one"] = _one_decimal

load_dotenv()

# from playwright.sync_api import sync_playwright

# def get_tmdb_id(slug):
#     with sync_playwright() as p:
#         browser = p.chromium.launch(
#         headless=True,
#         args=[
#             "--no-sandbox",
#             "--disable-setuid-sandbox",
#             "--disable-dev-shm-usage",
#             "--disable-blink-features=AutomationControlled"
#         ]
#     )

#         context = browser.new_context(
#             user_agent=(
#                 "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
#                 "AppleWebKit/537.36 (KHTML, like Gecko) "
#                 "Chrome/120.0.0.0 Safari/537.36"
#             )
#         )

#         context.add_init_script("""
#         Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
#         """)

#         page = context.new_page()
#         page.goto(f"https://letterboxd.com/film/{slug}/", wait_until="domcontentloaded")

#         tmdb_id = page.evaluate(
#             "document.body.getAttribute('data-tmdb-id')"
#         )

#         browser.close()
#         return tmdb_id

def parse_time(t):
    try:
        return datetime.strptime(t, "%H:%M")
    except Exception:
        return None

def meeting_sort_date(meeting):
    """DATE is stored as MM/DD/YYYY. Sorting that string groups meetings by month."""
    raw = str(meeting.get("DATE") or "").strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return datetime.min

def get_poster(movie_title, release_year):
    # Your TMDb API key
    #API_KEY = os.getenv('API_KEY')
    API_KEY = os.environ.get('API_KEY', os.getenv('API_KEY'))

    # Movie title and release year
    #movie_title = 'The Count of Monte Cristo'
    #release_year = 2024
    print(movie_title, release_year)
    # Search for the movie on TMDb
    search_url = f'https://api.themoviedb.org/3/search/movie?api_key={API_KEY}&query={movie_title}&year={release_year}'
    search_response = requests.get(search_url).json()

    # Check if the movie was found
    if search_response['results']:
        # Assuming the first result is the correct one
        movie = search_response['results'][0]
        print(search_response)
        movie_id = movie['id']
        movie_title = movie['title']
        movie_release_date = movie['release_date']
        
        # Get movie details using the movie ID
        details_url = f'https://api.themoviedb.org/3/movie/{movie_id}?api_key={API_KEY}'
        details_response = requests.get(details_url).json()
        
        # Construct the full poster URL
        poster_path = details_response['poster_path']
        poster_url = f'https://image.tmdb.org/t/p/w500{poster_path}'
        
        print(f"Movie: {movie_title} ({movie_release_date})")
        print(f"Poster URL: {poster_url}")
    else:
        print("Movie not found.")
    return poster_url

def get_poster(movie_id):
    # Your TMDb API key
    #API_KEY = os.getenv('API_KEY')
    API_KEY = os.environ.get('API_KEY', os.getenv('API_KEY'))
        
    # Get movie details using the movie ID
    details_url = f'https://api.themoviedb.org/3/movie/{movie_id}?api_key={API_KEY}'
    details_response = requests.get(details_url).json()
    
    # Construct the full poster URL
    poster_path = details_response['poster_path']
    poster_url = f'https://image.tmdb.org/t/p/w500{poster_path}'
    
    if poster_url:
        print(f"Poster URL: {poster_url}")
    else:
        print("Movie not found.")
    return poster_url

# -------------- Routes ------------------
@app.route('/')
def index():
    start_time = time.time()  # Start timer for the entire function

    logs_by_user = {}
    rotw_counts = {}
    
    # Load cache (per-user stats/films from disk)
    cache = load_all_stats_caches_in_memory() or {}

    user_sheet = get_users_sheet()
    usernames = [row[0] for row in user_sheet.get_all_values()[1:]]
    users_joins = [row[1] for row in user_sheet.get_all_values()[1:]]
    print(f"User joins: {users_joins}")
    selected_sheet = get_selected_sheet()
    selected_records = selected_sheet.get_all_records()
    selected_slugs = [row["SLUG"] for row in selected_records if "SLUG" in row]
    selected_dates = [row["WATCHED_DATE"] for row in selected_records if "WATCHED_DATE" in row]
    print(f"Selected slugs: {selected_slugs}")
    print(f"Selected dates: {selected_dates}")
    movies_after_date_object = movies_after_date(dict(zip(usernames, users_joins)), dict(zip(selected_slugs, selected_dates)))
    rotw_counts = get_rotw_counts(selected_records)

    # Stats page uses only db (FilmLog, Selected, Users) + cache — no live RSS/Letterboxd requests.
    film_logs_by_user = load_film_logs_by_user()  # keys are lowercase for case-insensitive match
    for username in usernames:
        base = dict(film_logs_by_user.get(username.lower(), {}))
        base.update((cache.get(username) or {}).get('films') or {})
        logs_by_user[username] = base

    end_time = time.time()
    print(f"✅ Total index() execution time: {end_time - start_time:.2f} seconds")

    return render_template('index.html', **build_stats(logs_by_user, selected_records, rotw_counts, movies_after_date_object))

@app.route('/refresh/<username>', methods=['POST'])
def refresh_user(username):
    """
    Refresh the logs for a specific user and update the cache.
    """
    # Fetch the list of SLUGs from the Selected sheet
    selected_sheet = get_selected_sheet()
    selected_records = selected_sheet.get_all_records()
    selected_slugs = [row["SLUG"] for row in selected_records if "SLUG" in row]

    get_all_user_logs(username, selected_slugs)

    # Fetch logs for the user for all selected movies
    # logs = []
    # for movie_slug in selected_slugs:
    #     user_logs = get_all_user_logs(username, movie_slug)
    #     logs.extend(user_logs)  # Combine logs for all movies

    # # Load the cache if it exists
    # cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # # Update the logs for the user in the cache
    # if "logs" not in cache:
    #     cache["logs"] = {}
    # cache["logs"][username] = logs

    # # Save the updated cache
    # save_cache(cache)

    return redirect(url_for('index'))

@app.route('/parse-movie', methods=['POST'])
def parse_movie():
    link = request.form.get('url')
    if not link:
        return jsonify({"error": "Missing URL"}), 400

    full_url = expand_short_url(link)
    match = re.search(r'/film/([^/]+)/', full_url)
    if not match:
        return jsonify({"error": "Invalid Letterboxd link"}), 400

    slug = match.group(1)
    resp = requests.get(full_url)
    soup = BeautifulSoup(resp.text, 'html.parser')
    title_tag = soup.find('meta', property='og:title')
    title = title_tag['content'] if title_tag else slug.replace('-', ' ').title()

    return jsonify({"title": title, "slug": slug, "url": full_url})

@app.route('/watchlist')
def watchlist():
    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Check if the Watchlist and Selected records are already cached
    cached_watchlist_records = cache.get("watchlist_records")
    cached_selected_records = cache.get("selected_records")

    if cached_watchlist_records and cached_selected_records:
        print("✅ Using cached data for Watchlist and Selected records")
        watchlist_records = cached_watchlist_records
        selected_records = cached_selected_records
    else:
        print("♻️ Fetching data and updating cache for Watchlist and Selected records")
        # Fetch data from the sheets
        watchlist_sheet = get_watchlist_sheet()
        selected_sheet = get_selected_sheet()

        watchlist_records = watchlist_sheet.get_all_records()
        selected_records = selected_sheet.get_all_records()

        # Update the cache
        cache["watchlist_records"] = watchlist_records
        cache["selected_records"] = selected_records
        save_cache(cache)

    # Normalize boolean fields in the Watchlist
    for row in watchlist_records:
        row["IS_WATCHED"] = str(row.get("IS_WATCHED", "")).upper() == "TRUE"
        row["IS_NOMINATED"] = str(row.get("IS_NOMINATED", "")).upper() == "TRUE"
        row["IS_SELECTED"] = str(row.get("IS_SELECTED", "")).upper() == "TRUE"
        row["VOTED_BY"] = row.get("VOTED_BY", "").split(",") if row.get("VOTED_BY") else []

    # Normalize fields in the Selected sheet
    for row in selected_records:
        row["IS_WATCHED"] = True  # All movies in the Selected tab are considered watched
        row["WATCH_DATE"] = datetime.strptime(row.get("WATCHED_DATE", ""), '%m/%d/%Y') if row.get("WATCHED_DATE") else None

    # Find the movie in the Watchlist where IS_SELECTED = TRUE
    selected_movie = next((row for row in watchlist_records if row["IS_SELECTED"]), None)

    # Remove duplicates: Exclude movies from Watchlist that are already in Selected
    selected_slugs = {row["SLUG"] for row in selected_records}
    filtered_watchlist_records = [row for row in watchlist_records if row["SLUG"] not in selected_slugs]

    # Sort the Nominated records from the Watchlist
    sorted_nominated_records = sorted(
        [row for row in filtered_watchlist_records if row["IS_NOMINATED"]],
        key=lambda x: x["DATE_ADDED"]  # Sort by date added (optional)
    )

    # Sort the remaining records (not nominated and not watched)
    sorted_remaining_records = sorted(
        [row for row in filtered_watchlist_records if not row["IS_NOMINATED"] and not row["IS_WATCHED"] and not row["IS_SELECTED"]],
        key=lambda x: x["DATE_ADDED"]  # Sort by date added (optional)
    )

    # Sort the Watched records from the Selected table (oldest to most recent)
    sorted_watched_records = sorted(
        [row for row in selected_records if row["WATCH_DATE"]],
        key=lambda x: x["WATCH_DATE"]  # Sort by ascending order
    )

    # Combine all sorted records
    combined_records = []
    if selected_movie:
        combined_records.append(selected_movie)  # Add the selected movie first
    combined_records += sorted_nominated_records + sorted_remaining_records + sorted_watched_records

    # Load logs for ratings (from cache if available)
    logs_by_user = {}
    cache_logs = cache.get("logs")
    if cache_logs:
        logs_by_user = cache_logs

    # Build a mapping from SLUG to selected record for quick lookup
    selected_by_slug = {row["SLUG"]: row for row in selected_records}

    # Build a mapping from SLUG to all ratings from logs
    ratings_by_slug = defaultdict(list)
    for user_logs in logs_by_user.values():
        for log in user_logs:
            slug = log.get("url", "").rstrip("/").split("/")[-1]
            if log.get("rating") is not None:
                ratings_by_slug[slug].append(log["rating"])

    # Annotate each movie with WATCHED_DATE and AVG_RATING if watched
    for row in combined_records:
        slug = row.get("SLUG")
        selected_row = selected_by_slug.get(slug)
        if selected_row and selected_row.get("WATCHED_DATE"):
            row["WATCHED_DATE"] = selected_row["WATCHED_DATE"]
            ratings = ratings_by_slug.get(slug, [])
            row["AVG_RATING"] = round(sum(ratings) / len(ratings), 2) if ratings else None
        else:
            row["WATCHED_DATE"] = None
            row["AVG_RATING"] = None

    # Load usernames from the Users sheet
    user_sheet = get_users_sheet()
    usernames = [row[0] for row in user_sheet.get_all_values()[1:]]

    return render_template("watchlist.html", movies=combined_records, usernames=usernames)

@app.route('/add-movie', methods=['POST'])
def add_movie():
    print("Adding movie")
    url = request.form.get('url')
    added_by = request.form.get('username')

    if not url or not added_by:
        return jsonify({"error": "Missing data"}), 400

    full_url = expand_short_url(url)
    match = re.search(r'/film/([^/]+)/', full_url)
    if not match:
        return jsonify({"error": "Invalid Letterboxd link"}), 400

    slug = match.group(1)

    try:
        print(f"Making request to {full_url}")
        resp = requests.get(full_url)
        soup = BeautifulSoup(resp.text, 'html.parser')

        # Extract the data-tmdb-id attribute from the <body> tag
        body_tag = soup.find('body')
        print(soup.select('body.film'))
        tmdb_id = body_tag['data-tmdb-id'] if body_tag and 'data-tmdb-id' in body_tag.attrs else None
        # tmdb_id = get_tmdb_id(slug)
        print(f"TMDB ID: {tmdb_id}")
        poster_url = get_poster(tmdb_id) if tmdb_id else None

        # Extract the movie title
        title_tag = soup.find('meta', property='og:title')
        title = title_tag['content'] if title_tag else slug.replace('-', ' ').title()

        # Regular expression to match the year in parentheses
        match = re.search(r'\((\d{4})\)', title)

        # Extract the year if a match is found
        year = match.group(1) if match else None

        # Remove the year from the title
        clean_title = re.sub(r'\s*\(\d{4}\)', '', title)

        print(poster_url)

    except Exception as e:
        return jsonify({"error": f"Error fetching movie data: {e}"}), 500

    date_added = datetime.now().strftime('%m/%d/%Y')

    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Get the watchlist sheet
    sheet = get_watchlist_sheet()

    # Add the movie to the watchlist sheet
    sheet.append_row([
        clean_title,
        slug,
        full_url,
        added_by,
        date_added,
        poster_url,
        "FALSE",  # IS_WATCHED
        "FALSE"   # IS_NOMINATED
    ])

    # Step 1: Update the cache
    watchlist_records = cache.get("watchlist_records")
    if not watchlist_records:
        print("♻️ Fetching Watchlist records and updating cache")
        watchlist_records = sheet.get_all_records()
    else:
        # Add the new movie to the cached watchlist
        watchlist_records.append({
            "TITLE": clean_title,
            "SLUG": slug,
            "URL": full_url,
            "ADDED_BY": added_by,
            "DATE_ADDED": date_added,
            "POSTER": poster_url,
            "IS_WATCHED": "FALSE",
            "IS_NOMINATED": "FALSE"
        })

    # Step 2: Save the updated cache
    cache["watchlist_records"] = watchlist_records
    save_cache(cache)

    return redirect(url_for('watchlist'))

@app.route('/delete_movie', methods=['POST'])
def delete_movie():
    movie_slug = request.form.get("slug")

    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Get the watchlist sheet
    sheet = get_watchlist_sheet()

    # Get all records from the watchlist
    watchlist_records = cache.get("watchlist_records")
    if not watchlist_records:
        print("♻️ Fetching Watchlist records and updating cache")
        watchlist_records = sheet.get_all_records()
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Find the movie row by its slug
    movie_data = sheet.findall(movie_slug)

    if movie_data:
        # Assuming that the movie_slug uniquely identifies the movie, we delete it
        row = movie_data[0].row
        sheet.delete_rows(row)

        # Step 1: Remove the movie from the cached watchlist_records
        watchlist_records = [row for row in watchlist_records if row["SLUG"] != movie_slug]

        # Step 2: Update the cache
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Redirect back to the watchlist page
    return redirect(url_for('watchlist'))

@app.route('/mark-watched/<movie_slug>', methods=['POST'])
def mark_watched(movie_slug):
    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Get the Google Sheets
    watchlist_sheet = get_watchlist_sheet()
    nominated_sheet = get_nominations_sheet()
    selected_sheet = get_selected_sheet()

    # Get all records from the watchlist
    watchlist_records = cache.get("watchlist_records")
    if not watchlist_records:
        print("♻️ Fetching Watchlist records and updating cache")
        watchlist_records = watchlist_sheet.get_all_records()
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Get all records from the nominated and selected sheets
    nominated_records = cache.get("nominated_records")
    if not nominated_records:
        print("♻️ Fetching Nominated records and updating cache")
        nominated_records = nominated_sheet.get_all_records()
        cache["nominated_records"] = nominated_records
        save_cache(cache)

    selected_records = cache.get("selected_records")
    if not selected_records:
        print("♻️ Fetching Selected records and updating cache")
        selected_records = selected_sheet.get_all_records()
        cache["selected_records"] = selected_records
        save_cache(cache)

    # Get the headers from the watchlist sheet
    watchlist_headers = watchlist_sheet.row_values(1)

    # Find the movie row by its slug
    movie = next((row for row in watchlist_records if row["SLUG"] == movie_slug), None)

    if not movie:
        return jsonify({"error": "Movie not found in the watchlist"}), 404

    row_index = watchlist_records.index(movie) + 2  # Account for the header row
    print(request.form)
    # Get the "Review of the Week" list from the form
    review_of_week_users = request.form.getlist('review_of_week[]')
    print("Review of the Week Users: ", review_of_week_users)
    review_of_week_str = ", ".join(review_of_week_users)  # Convert the list to a comma-separated string
    # return
    # Check if the movie is selected
    if str(movie.get("IS_SELECTED", "")).upper() == "TRUE":
        # Step 1: Push all IS_NOMINATED movies to the Nominated table
        for idx, nominated_movie in enumerate(watchlist_records):
            if str(nominated_movie.get("IS_NOMINATED", "")).upper() == "TRUE":
                # Prepare the data for the nominated table
                nominated_data = [
                    nominated_movie["TITLE"],
                    nominated_movie["SLUG"],
                    nominated_movie["URL"],
                    nominated_movie["ADDED_BY"],
                    nominated_movie["DATE_ADDED"],
                    nominated_movie["POSTER"],
                    nominated_movie.get("NOMINATED_BY", ""),
                    nominated_movie.get("VOTED_BY", "")
                ]

                # Add the movie to the nominated table
                nominated_sheet.append_row(nominated_data)
                nominated_records.append({
                    "TITLE": nominated_movie["TITLE"],
                    "SLUG": nominated_movie["SLUG"],
                    "URL": nominated_movie["URL"],
                    "ADDED_BY": nominated_movie["ADDED_BY"],
                    "DATE_ADDED": nominated_movie["DATE_ADDED"],
                    "POSTER": nominated_movie["POSTER"],
                    "NOMINATED_BY": nominated_movie.get("NOMINATED_BY", ""),
                    "VOTED_BY": nominated_movie.get("VOTED_BY", "")
                })

                # Reset IS_NOMINATED and VOTED_BY in the watchlist table
                nominated_row_index = idx + 2  # Account for the header row
                watchlist_sheet.update_cell(nominated_row_index, watchlist_headers.index("IS_NOMINATED") + 1, "FALSE")
                watchlist_sheet.update_cell(nominated_row_index, watchlist_headers.index("VOTED_BY") + 1, "")
                watchlist_sheet.update_cell(nominated_row_index, watchlist_headers.index("IS_SELECTED") + 1, "")
                watchlist_sheet.update_cell(nominated_row_index, watchlist_headers.index("NOMINATED_BY") + 1, "")

                # Update the cache for the nominated movie
                nominated_movie["IS_NOMINATED"] = "FALSE"
                nominated_movie["VOTED_BY"] = ""
                nominated_movie["IS_SELECTED"] = ""
                nominated_movie["NOMINATED_BY"] = ""

        print("ROTW: ", review_of_week_str)
        # Step 2: Push the IS_SELECTED movie to the Selected table
        selected_data = [
            movie["TITLE"],
            movie["SLUG"],
            movie["URL"],
            movie["ADDED_BY"],
            movie["DATE_ADDED"],
            movie["POSTER"],
            movie.get("NOMINATED_BY", ""),
            movie.get("VOTED_BY", ""),
            datetime.now().strftime('%m/%d/%Y'),  # WATCHED_DATE
            review_of_week_str  # Add the ROTW column with the list of names
        ]

        # Add the movie to the selected table
        selected_sheet.append_row(selected_data)
        selected_records.append({
            "TITLE": movie["TITLE"],
            "SLUG": movie["SLUG"],
            "URL": movie["URL"],
            "ADDED_BY": movie["ADDED_BY"],
            "DATE_ADDED": movie["DATE_ADDED"],
            "POSTER": movie["POSTER"],
            "NOMINATED_BY": movie.get("NOMINATED_BY", ""),
            "VOTED_BY": movie.get("VOTED_BY", ""),
            "WATCHED_DATE": datetime.now().strftime('%m/%d/%Y'),
            "ROTW": review_of_week_str  # Add the ROTW field to the cache
        })

        # Reset IS_SELECTED in the watchlist table
        watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_SELECTED") + 1, "")
        movie["IS_SELECTED"] = ""

    # Step 3: Mark the movie as watched (IS_WATCHED = TRUE)
    is_watched_col = watchlist_headers.index("IS_WATCHED") + 1  # Find the column for IS_WATCHED
    watchlist_sheet.update_cell(row_index, is_watched_col, "TRUE")  # Update the cell to TRUE
    movie["IS_WATCHED"] = "TRUE"

    # Reset IS_SELECTED, IS_NOMINATED, NOMINATED_BY, and VOTED_BY in the watchlist table
    watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_SELECTED") + 1, "")
    watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_NOMINATED") + 1, "")
    watchlist_sheet.update_cell(row_index, watchlist_headers.index("NOMINATED_BY") + 1, "")
    watchlist_sheet.update_cell(row_index, watchlist_headers.index("VOTED_BY") + 1, "")
    movie["IS_SELECTED"] = ""
    movie["IS_NOMINATED"] = ""
    movie["NOMINATED_BY"] = ""
    movie["VOTED_BY"] = ""

    # Step 4: Update the cache
    cache["watchlist_records"] = watchlist_records
    cache["nominated_records"] = nominated_records
    cache["selected_records"] = selected_records
    save_cache(cache)

    # Step 5: For this completed film, fetch each user's RSS and persist to cache + FilmLog (no Letterboxd scraping)
    user_sheet = get_users_sheet()
    usernames = [row[0] for row in user_sheet.get_all_values()[1:] if row]
    refresh_film_for_all_users(movie_slug, usernames)

    return redirect(url_for('watchlist'))

@app.route('/mark-unwatched/<movie_slug>', methods=['POST'])
def mark_unwatched(movie_slug):
    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Get the watchlist sheet
    sheet = get_watchlist_sheet()

    # Get all records from the watchlist
    watchlist_records = cache.get("watchlist_records")
    if not watchlist_records:
        print("♻️ Fetching Watchlist records and updating cache")
        watchlist_records = sheet.get_all_records()
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Step 1: Find the movie in the watchlist by its slug
    movie = next((row for row in watchlist_records if row["SLUG"] == movie_slug), None)

    if movie:
        # Step 2: Update the IS_WATCHED column in the sheet
        row_index = watchlist_records.index(movie) + 2  # Account for the header row
        is_watched_col = sheet.row_values(1).index("IS_WATCHED") + 1  # Find the column for IS_WATCHED
        sheet.update_cell(row_index, is_watched_col, "FALSE")  # Update the cell to FALSE

        # Step 3: Update the cache
        movie["IS_WATCHED"] = "FALSE"
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Redirect back to the watchlist page
    return redirect(url_for('watchlist'))

@app.route('/nominate', methods=['POST'])
def nominate_movie():
    slug = request.form.get("slug")
    username = request.form.get("username")

    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Get the watchlist sheet
    sheet = get_watchlist_sheet()

    # Get all records from the watchlist
    watchlist_records = cache.get("watchlist_records")
    if not watchlist_records:
        print("♻️ Fetching Watchlist records and updating cache")
        watchlist_records = sheet.get_all_records()
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Step 1: Find the movie in the watchlist by its slug
    for idx, row in enumerate(watchlist_records):
        if row["SLUG"] == slug:
            row_index = idx + 2  # header is row 1

            # Step 2: Update the IS_NOMINATED and NOMINATED_BY fields in the sheet
            sheet.update_cell(row_index, sheet.row_values(1).index("IS_NOMINATED") + 1, "TRUE")
            sheet.update_cell(row_index, sheet.row_values(1).index("NOMINATED_BY") + 1, username)

            # Step 3: Update the cache
            row["IS_NOMINATED"] = "TRUE"
            row["NOMINATED_BY"] = username
            cache["watchlist_records"] = watchlist_records
            save_cache(cache)
            break

    return redirect(url_for("watchlist"))

@app.route('/remove_nomination', methods=['POST'])
def remove_nomination():
    slug = request.form.get("slug")

    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Get the watchlist sheet
    sheet = get_watchlist_sheet()

    # Get all records from the watchlist
    watchlist_records = cache.get("watchlist_records")
    if not watchlist_records:
        print("♻️ Fetching Watchlist records and updating cache")
        watchlist_records = sheet.get_all_records()
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Step 1: Find the movie in the watchlist by its slug
    for idx, row in enumerate(watchlist_records):
        if row["SLUG"] == slug:
            row_index = idx + 2  # Account for the header row

            # Step 2: Update the IS_NOMINATED, NOMINATED_BY, and VOTED_BY fields in the sheet
            sheet.update_cell(row_index, sheet.row_values(1).index("IS_NOMINATED") + 1, "FALSE")
            sheet.update_cell(row_index, sheet.row_values(1).index("NOMINATED_BY") + 1, "")
            sheet.update_cell(row_index, sheet.row_values(1).index("VOTED_BY") + 1, "")

            # Step 3: Update the cache
            row["IS_NOMINATED"] = "FALSE"
            row["NOMINATED_BY"] = ""
            row["VOTED_BY"] = ""
            cache["watchlist_records"] = watchlist_records
            save_cache(cache)
            break

    return redirect(url_for("watchlist"))

@app.route('/vote_movie', methods=['POST'])
def vote_movie():
    slug = request.form.get("slug")
    username = request.form.get("username")  # Get the username from the dropdown

    if not username:
        return redirect(url_for("watchlist"))  # Redirect if no username is provided

    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Get the watchlist sheet
    sheet = get_watchlist_sheet()

    # Get all records from the watchlist
    watchlist_records = cache.get("watchlist_records")
    if not watchlist_records:
        print("♻️ Fetching Watchlist records and updating cache")
        watchlist_records = sheet.get_all_records()
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Step 1: Find the movie in the watchlist by its slug
    for idx, row in enumerate(watchlist_records):
        if row["SLUG"] == slug:
            row_index = idx + 2  # Row index in Google Sheets (1-based index)
            voted_by = row.get("VOTED_BY", "")

            # Split the current voted_by list into a list of users and strip whitespace
            voted_by_list = [user.strip() for user in voted_by.split(",")] if voted_by else []

            if username.strip() in voted_by_list:
                # If the user has already voted, remove their vote
                voted_by_list.remove(username.strip())
            else:
                # If the user hasn't voted, add their vote
                voted_by_list.append(username.strip())

            # Update the VOTED_BY field in the sheet
            new_voted_by = ", ".join(voted_by_list)
            sheet.update_cell(row_index, sheet.row_values(1).index("VOTED_BY") + 1, new_voted_by)

            # Step 2: Update the cache
            row["VOTED_BY"] = new_voted_by
            cache["watchlist_records"] = watchlist_records
            save_cache(cache)
            break

    return redirect(url_for("watchlist"))

@app.route('/winning_movie', methods=['POST'])
def winning_movie():
    slug = request.form.get("slug")
    
    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}

    # Get the watchlist sheet
    watchlist_sheet = get_watchlist_sheet()

    # Get all records from the watchlist
    watchlist_records = cache.get("watchlist_records")
    if not watchlist_records:
        print("♻️ Fetching Watchlist records and updating cache")
        watchlist_records = watchlist_sheet.get_all_records()
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    # Step 1: Find the movie in the watchlist by its slug
    movie = next((row for row in watchlist_records if row["SLUG"] == slug), None)

    if not movie:
        return jsonify({"error": "Movie not found in the watchlist"}), 404

    # Step 2: Update the IS_NOMINATED flag to FALSE and IS_SELECTED flag to TRUE
    try:
        row_index = watchlist_records.index(movie) + 2  # Account for the header row
        watchlist_headers = watchlist_sheet.row_values(1)

        # Prepare the updated row data
        movie["IS_NOMINATED"] = "FALSE"
        movie["IS_SELECTED"] = "TRUE"

        # Update the sheet
        watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_NOMINATED") + 1, "FALSE")
        watchlist_sheet.update_cell(row_index, watchlist_headers.index("IS_SELECTED") + 1, "TRUE")

        # Update the cache
        cache["watchlist_records"] = watchlist_records
        save_cache(cache)

    except Exception as e:
        print(f"❌ Error updating movie: {e}")
        return jsonify({"error": "An error occurred while updating the movie."}), 500

    return redirect(url_for("watchlist"))

@app.route('/clear-cache', methods=['GET'])
def clear_cache():
    """
    Endpoint to clear the cache file.
    """
    try:
        flush_cache() # Delete the cache file
        return jsonify({"message": "Cache cleared successfully."}), 200
    except Exception as e:
        return jsonify({"error": f"An error occurred while clearing the cache: {e}"}), 500

# @app.route('/generate-voters', methods=['GET'])
# def generate_voters():
#     """
#     Endpoint to generate 3 random voters from the usernames table.
#     Only considers users who have watched the latest movie.
#     """
#     # Load the cache if it exists
#     cache = load_cache() if os.path.exists(CACHE_FILE) else {}

#     # Get the Selected records from the cache or fetch them
#     selected_records = cache.get("selected_records")
#     if not selected_records:
#         print("♻️ Fetching Selected records and updating cache")
#         selected_sheet = get_selected_sheet()
#         selected_records = selected_sheet.get_all_records()
#         cache["selected_records"] = selected_records
#         save_cache(cache)

#     if not selected_records:
#         return jsonify({"error": "No movies found in the Selected table."}), 400

#     # Get the latest movie (last entry in the Selected table)
#     latest_movie = selected_records[-1]
#     latest_movie_slug = latest_movie.get("SLUG")

#     if not latest_movie_slug:
#         return jsonify({"error": "Latest movie does not have a valid slug."}), 400

#     # Load logs from the cache or fallback to checking each user individually
#     logs_by_user = cache.get("logs")
#     eligible_users = []

#     if logs_by_user:
#         print("✅ Using cached logs")
#         # Filter users who have watched the latest movie using cached logs
#         for username, logs in logs_by_user.items():
#             if any(log.get("url").endswith(f"{latest_movie_slug}/") for log in logs):
#                 eligible_users.append(username)
#     else:
#         print("♻️ Logs not found in cache. Checking each user individually.")
#         user_sheet = get_users_sheet()
#         usernames = [row[0] for row in user_sheet.get_all_values()[1:]]  # Skip the header row

#         # Check each user individually using `did_user_watch_movie`
#         for username in usernames:
#             if did_user_watch_movie(username, latest_movie_slug):
#                 eligible_users.append(username)

#     # if len(eligible_users) < 3:
#     #     return jsonify({"error": "Not enough eligible users to generate voters."}), 400

#     # Select 3 random voters from the eligible users
#     random_voters = random.sample(eligible_users, 3)
#     return jsonify({"voters": random_voters}), 200

@app.route('/generate-voters', methods=['GET'])
def generate_voters():
    """
    Endpoint to generate 3 random voters from the usernames table.
    Only considers users who have watched the latest movie (checked live via tag page).
    """
    print("🔄 Starting generate_voters endpoint")

    # Load the cache if it exists
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}
    print(f"📦 Cache loaded: {bool(cache)}")

    # Get the Selected records from the cache or fetch them
    selected_records = cache.get("selected_records")
    if not selected_records:
        print("♻️ Fetching Selected records and updating cache")
        selected_sheet = get_selected_sheet()
        selected_records = selected_sheet.get_all_records()
        cache["selected_records"] = selected_records
        save_cache(cache)
    else:
        print(f"✅ Using {len(selected_records)} selected records from cache")

    if not selected_records:
        print("❌ No movies found in the Selected table.")
        return jsonify({"error": "No movies found in the Selected table."}), 400

    # Get the latest movie (last entry in the Selected table)
    latest_movie = selected_records[-1]
    latest_movie_slug = latest_movie.get("SLUG")
    print(f"🎬 Latest movie slug: {latest_movie_slug}")

    if not latest_movie_slug:
        print("❌ Latest movie does not have a valid slug.")
        return jsonify({"error": "Latest movie does not have a valid slug."}), 400

    # Get all usernames
    user_sheet = get_users_sheet()
    usernames = [row[0] for row in user_sheet.get_all_values()[1:]]
    print(f"👥 Usernames loaded: {usernames}")

    # Check each user using the new function
    eligible_users = []
    for username in usernames:
        print(f"🔍 Checking if {username} watched {latest_movie_slug}...")
        watched = user_watched_last_film_optimized(username, latest_movie_slug)
        print(f"    {username} watched: {watched}")
        if watched:
            eligible_users.append(username)

    print(f"✅ Eligible users: {eligible_users}")

    sample_size = min(3, len(eligible_users))
    # if len(eligible_users) < 3:
    #     print("❌ Not enough eligible users to generate voters.")
    #     return jsonify({"error": "Not enough eligible users to generate voters."}), 400

    random_voters = random.sample(eligible_users, sample_size)
    print(f"🎲 Selected voters: {random_voters}")
    return jsonify({"voters": random_voters}), 200

@app.route('/meetings')
def meetings():
    print("🔄 Loading meetings page")
    meetings_records = get_meetings_records()
    print(f"📅 Loaded {len(meetings_records)} meetings from sheet")
    meetings_records.sort(key=meeting_sort_date, reverse=True)
    selected_movies = get_selected_records()
    print(f"🎬 Loaded {len(selected_movies)} movies from Selected sheet")
    user_sheet = get_users_sheet()
    usernames = [row[0] for row in user_sheet.get_all_values()[1:]]
    print(f"👥 Loaded {len(usernames)} usernames")
    now = datetime.now()
    print(f"🕒 Current datetime: {now}")

    # Add duration to each meeting
    for meeting in meetings_records:
        start = parse_time(meeting.get("START_TIME", ""))
        end = parse_time(meeting.get("END_TIME", ""))
        if start and end:
            duration = end - start
            total_minutes = int(duration.total_seconds() // 60)
            hours = total_minutes // 60
            minutes = total_minutes % 60
            if hours > 0:
                if minutes > 0:
                    meeting["DURATION"] = f"{hours} hr {minutes} min"
                else:
                    meeting["DURATION"] = f"{hours} hr"
            else:
                meeting["DURATION"] = f"{minutes} min"
        else:
            meeting["DURATION"] = "—"

    return render_template(
        "meetings.html",
        meetings=meetings_records,
        selected_movies=selected_movies,
        usernames=usernames,
        now=now
    )

@app.route('/add_meeting', methods=['POST'])
def add_meeting():
    print("➕ Adding a new meeting")
    meetings_sheet = get_meetings_sheet()
    selected_sheet = get_selected_sheet()
    selected_records = selected_sheet.get_all_records()
    movie_slug = request.form.get('movie_slug')
    print(f"  - Movie slug: {movie_slug}")
    movie = next((m for m in selected_records if m['SLUG'] == movie_slug), None)
    movie_name = movie['TITLE'] if movie else ''
    # --- Date formatting ---
    date = request.form.get('date')
    if date:
        date_obj = datetime.strptime(date, '%Y-%m-%d')
        date_str = date_obj.strftime('%m/%d/%Y')
    else:
        date_str = ''
    print(f"  - Date: {date_str}")
    # --- Time formatting ---
    start_time = request.form.get('start_time')  # '19:23'
    end_time = request.form.get('end_time')
    print(f"  - Start time: {start_time}")
    print(f"  - End time: {end_time}")
    participants = request.form.get('participants', '')
    print(f"  - Participants: {participants}")

    meetings_sheet.append_row([
        date_str,
        movie_name,
        movie_slug,
        start_time,
        end_time,
        participants
    ])
    print("✅ Meeting added to sheet")

    # Update the cache
    cache = load_cache() if os.path.exists(CACHE_FILE) else {}
    meetings_records = cache.get("meetings_records") or []
    meetings_records.append({
        "DATE": date_str,
        "MOVIE_NAME": movie_name,
        "MOVIE_SLUG": movie_slug,
        "START_TIME": start_time,
        "END_TIME": end_time,
        "PARTICIPANTS": participants
    })
    cache["meetings_records"] = meetings_records
    save_cache(cache)

    return redirect(url_for('meetings'))

@app.route('/wrapped')
def wrapped():
    """Temporary 2026 club recap. Numbers are a snapshot, not a live sheet read."""
    path = os.path.join(os.path.dirname(__file__), "wrapped_2026.json")
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    minutes = data["talk_minutes"]
    data["talk_hours"] = minutes // 60
    data["talk_remain"] = minutes % 60
    return render_template("wrapped.html", **data)


@app.route('/leaderboard')
def leaderboard():
    print("🔄 Loading leaderboard")
    user_sheet = get_users_sheet()
    usernames = [row[0] for row in user_sheet.get_all_values()[1:]]
    leaderboard_data = {}
    for username in usernames:
        num_movies_watched = get_user_number_of_movies_watched(username)
        leaderboard_data[username] = num_movies_watched
    # sort leaderboard_data by highest value (most movies watched first)
    leaderboard_data = dict(sorted(leaderboard_data.items(), key=lambda item: item[1], reverse=True))
    return render_template("leaderboard.html", leaderboard=leaderboard_data)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)