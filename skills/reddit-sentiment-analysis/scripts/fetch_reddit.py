#!/usr/bin/env python3
"""Find Reddit threads in the Arctic Shift archive and save them as the skill's raw JSON.

Usage:
  python3 -I fetch_reddit.py search <search.json> --subreddits SUB ... --keywords "KEYWORD" ...
  python3 -I fetch_reddit.py fetch <search.json> <raw.json> --threads ID ...

Progress is saved in <search.json> after every request, so running the same command
again continues where it stopped. `fetch` writes exactly the threads it is given, so
pass the full list each time.

Exit codes: 0 = enough evidence, 1 = server problem, 3 = topic too small.
"""
import argparse
import collections
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = 'https://arctic-shift.photon-reddit.com/api/'

# Pace
GAP = 10                  # seconds between requests
RETRY_WAIT = 20           # seconds to wait after a failed request
MAX_SECONDS = 3600        # time limit per topic, shared by search and fetch

# Thread limits
MAX_AGE_DAYS = 5 * 365
MIN_THREAD_COMMENTS = 5

# Minimum evidence
MIN_SHARE = 0.8
MIN_THREADS = 4
MIN_COMMENTS = 100

BOT_RE = re.compile(r'^AutoModerator$|[-_]bot$|[a-z]Bot$')
USER_RE = re.compile(r'\bu/[\w-]+')
REMOVED = ('[deleted]', '[removed]')


class Retry(Exception):
    """A request that may work later. `wait` is how long to pause first."""

    def __init__(self, reason, wait=RETRY_WAIT):
        super().__init__(reason)
        self.wait = wait


def request(path, **params):
    url = f'{API}{path}?{urllib.parse.urlencode(params)}'
    req = urllib.request.Request(url, headers={'User-Agent': 'reddit-fetch/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)['data']
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise Retry('429 rate limit', int(e.headers.get('X-RateLimit-Reset') or RETRY_WAIT) + 1)
        if e.code == 422 or e.code >= 500:
            raise Retry(f'{e.code} server busy')
        sys.exit(f'Request refused ({e.code}): {e.read().decode(errors="replace")[:300]}\n{url}')
    except (OSError, ValueError) as e:  # network failure, timeout, or a broken reply
        raise Retry(f'{type(e).__name__}: {e}')


def load(path):
    if not os.path.exists(path):
        return {'seconds_used': 0, 'searches': {}, 'fetched': {}}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(path, doc):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
    os.replace(path + '.tmp', path)  # a stopped run never leaves half a file


def run(jobs, done, call, enough, state, path):
    """Try every job once, then retry the failed ones until `enough()` or the time limit.

    Returns the jobs that never worked, and whether the time limit was reached.
    """
    queue = collections.deque(j for j in jobs if j not in done)
    untried = set(queue)
    while queue and (untried or not enough()):
        if state['seconds_used'] >= MAX_SECONDS:
            state['seconds_used'] = 0  # the next run gets a fresh time limit
            save(path, state)
            return list(queue), True
        job = queue.popleft()
        untried.discard(job)
        start = time.monotonic()
        wait = GAP
        try:
            done[job] = call(job)
            print(f'ok      {job}', flush=True)
        except Retry as e:
            queue.append(job)
            wait = e.wait
            print(f'failed  {job} - {e}. Waiting {wait}s', flush=True)
        if queue and (untried or not enough()):
            time.sleep(wait)
        state['seconds_used'] += time.monotonic() - start
        save(path, state)
    return list(queue), False


def day(utc):
    return datetime.datetime.fromtimestamp(int(utc), datetime.timezone.utc).strftime('%Y-%m-%d')


def clean(text):
    return USER_RE.sub('u/[user]', text or '').strip()


def search(args):
    state = load(args.search)
    jobs = [f'{s} | {k}' for s in args.subreddits for k in args.keywords]
    main = [f'{s} | {args.keywords[0]}' for s in args.subreddits]  # the first keyword is the main one
    done = state['searches']
    oldest = int(time.time()) - MAX_AGE_DAYS * 86400

    def call(job):
        sub, keyword = job.split(' | ', 1)
        posts = request('posts/search', subreddit=sub, title=keyword, after=oldest, sort='desc',
                        limit=100, fields='id,title,subreddit,selftext,score,num_comments,created_utc')
        return [{'id': p['id'], 'title': ' '.join(clean(p['title']).split()), 'subreddit': p['subreddit'],
                 'date': day(p['created_utc']), 'score': p['score'],
                 'num_comments': p['num_comments'], 'body': clean(p.get('selftext'))} for p in posts]

    def enough():
        return all(j in done for j in main) and sum(j in done for j in jobs) >= MIN_SHARE * len(jobs)

    failed, timed_out = run(jobs, done, call, enough, state, args.search)

    threads = {t['id']: t for j in jobs for t in done.get(j, [])
               if t['num_comments'] >= MIN_THREAD_COMMENTS}
    print(f'\nSearches: {len(jobs) - len(failed)} of {len(jobs)} worked. Threads: {len(threads)}')
    for t in sorted(threads.values(), key=lambda t: t['date'], reverse=True):
        print(f"{t['id']} | {t['date']} | {t['num_comments']} comments | {t['score']} votes | "
              f"r/{t['subreddit']} | {t['title']}")
    for j in failed:
        print(f'never worked: {j}')
    if timed_out:
        print('STOPPED: server problem. Run the same command again to continue.')
        return 1
    return 0


def flatten(nodes, parent, out):
    """List a comment tree in reading order. Bot comments are skipped, but their replies are kept."""
    for node in nodes:
        if node['kind'] != 't1':
            continue
        c = node['data']
        me = parent
        if not BOT_RE.search(c['author']):
            deleted = c['body'].strip() in REMOVED
            me = len(out)
            out.append({'is_op': bool(c.get('is_submitter')), 'deleted': deleted,
                        'date': day(c['created_utc']), 'score': c['score'],
                        'body': '' if deleted else clean(c['body']), 'parent': parent})
        replies = c.get('replies')
        if replies:
            flatten(replies['data']['children'], me, out)
    return out


def count(comments):
    return sum(not c['deleted'] for c in comments)


def fetch(args):
    state = load(args.search)
    posts = {t['id']: t for found in state['searches'].values() for t in found}
    ids = list(dict.fromkeys(args.threads))
    unknown = [i for i in ids if i not in posts]
    if unknown:
        sys.exit(f'Not in {args.search}: {", ".join(unknown)}')
    done = state['fetched']

    def call(i):
        return flatten(request('comments/tree', link_id=i, limit=25000), None, [])

    def totals():
        got = [i for i in ids if i in done]
        return len(got), sum(count(done[i]) for i in got)

    def enough():
        threads, comments = totals()
        return threads >= MIN_SHARE * len(ids) and threads >= MIN_THREADS and comments >= MIN_COMMENTS

    # Retry every thread until it works. The evidence rules decide only once the time is up.
    failed, timed_out = run(ids, done, call, lambda: False, state, args.search)

    threads, comments = totals()
    doc = {
        'schema_version': '2',
        'source': 'Arctic Shift',
        'extracted_at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
        'totals': {'threads': threads, 'comments': comments},
    }
    for n, i in enumerate((i for i in ids if i in done), 1):
        p = posts[i]
        slug = re.sub(r'[^a-z0-9]+', '-', p['title'].lower()).strip('-')[:60] or 'untitled'
        key = f't{n:02d}_{slug}'

        def cid(k):
            return None if k is None else f'{key}-c{k + 1:03d}'
        doc[key] = {
            'title': p['title'], 'subreddit': p['subreddit'],
            'post': {'date': p['date'], 'score': p['score'], 'body': p['body']},
            'comments': [{'id': cid(k), 'is_op': c['is_op'], 'deleted': c['deleted'], 'date': c['date'],
                          'score': c['score'], 'body': c['body'], 'parent_id': cid(c['parent'])}
                         for k, c in enumerate(done[i])],
        }
        print(f'{i} | {count(done[i])} comments | {p["title"]}')
    save(args.raw, doc)

    print(f'\nThreads: {threads} of {len(ids)} fetched. Comments: {comments}')
    for i in failed:
        print(f'never worked: {i}')
    if timed_out and not enough():
        print('STOPPED: server problem. Run the same command again to continue.')
        return 1
    if not enough():
        print(f'STOPPED: topic too small. It needs {MIN_THREADS} threads and {MIN_COMMENTS} comments.')
        return 3
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='command', required=True)
    s = sp.add_parser('search')
    s.add_argument('search')
    s.add_argument('--subreddits', nargs='+', required=True)
    s.add_argument('--keywords', nargs='+', required=True, help='main keyword first')
    f = sp.add_parser('fetch')
    f.add_argument('search')
    f.add_argument('raw')
    f.add_argument('--threads', nargs='+', required=True)
    args = ap.parse_args()
    return search(args) if args.command == 'search' else fetch(args)


if __name__ == '__main__':
    sys.exit(main())
