# Fuzzing

`fuzz_next_page.py` (atheris) feeds arbitrary strings to the post-login `next`
handling and checks that

* every string `kiosk.redirects.is_local_path` accepts resolves to this site, and
* `kiosk.routes.next_page_url` only ever returns one of the app's own pages.

Run it locally from `software/server`:

```sh
python3 -m pip install --require-hashes -r requirements.txt -r fuzz/requirements.txt
mkdir -p fuzz/work/next_page
PYTHONPATH=. python3 fuzz/fuzz_next_page.py fuzz/work/next_page fuzz/corpus/next_page -max_total_time=60
```

CI (`.github/workflows/fuzz.yml`) runs it for 60 s on every pull request and
push to master, and for 10 minutes daily, keeping the corpus in the Actions cache.
