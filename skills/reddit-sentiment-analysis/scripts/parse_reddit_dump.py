#!/usr/bin/env python3
"""Parse a pasted Reddit thread dump (current UI layout) into the skill's raw JSON.

Usage: python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/reddit-sentiment-analysis/scripts/parse_reddit_dump.py <raw.md> <out.json> [--start LINE ...]

  --start LINE  1-based line where an untitled post begins, for a post whose
                separator is not followed by a post-level 'Go to comments' block.
                Repeat for each one.

Gate: every non-blank line must land in exactly one bucket. Leftovers are printed
and the script exits 1 without a complete ledger being trusted.
"""
import argparse
import datetime
import io
import json
import os
import re
import sys

AGE_RE = re.compile(
    r'^(OP\s+|MOD\s+)?(?:!\[[^\]]*\]\([^)]*\)\s*)?•\s*\[(\d+(?:y|mo|w|d|h|m)s? ago)\]'
    r'\(https://www\.reddit\.com/r/([^/)]+)/[^)]*\)\s*(.*)$')
AUTHOR_RE = re.compile(r'^\[([^\]!][^\]]*)\]\(https://www\.reddit\.com/user/[^/)]+/?\)$')
AVATAR_RE = re.compile(r'^\[(?:!\[[^\]]*\]\([^)]*\))?\]\(https://www\.reddit\.com/user/[^/)]+/?\)$')
DELETED_RE = re.compile(r'^\[deleted\]$')
VOTE_RE = re.compile(r'^Upvote (\d+)\s+Downvote\s*(\d+)?')
POST_VOTE_RE = re.compile(r'^(Upvote \d+.*|\d+\s+)?Go to comments')
CS_RE = re.compile(r'^#\s*Comments Section\s*$')
META_SUB_RE = re.compile(r'^\[r/([^\]]+)\]\(https://www\.reddit\.com/r/[^)]*\)\s*•\s*(\S+ ago)$')
META_AUTH_RE = re.compile(r'^\[u/([^\]]+)\]\(https://www\.reddit\.com/user/[^)]*\)$')
EMBED_RE = re.compile(r'^!\[\[.*\]\]$')
CHROME = [re.compile(p) for p in [
    r'^Back\[$',
    r'^!\[\]\(https://styles\.redditmedia\.com',
    r'^Go to \S[^\]]*\]\(https://www\.reddit\.com/r/',
    r'^\[(?:!\[[^\]]*\]\([^)]*\))?\]\(https://www\.reddit\.com/r/[^)]*\)$',
    r'^Archived post\.',
    r'^Sort by:',
    r'^Search Comments',
    r'^#\s*Comments Section\s*$',
    r'^-{3,}$',
    r'^(Repost|Share|Award|Reply)$',
    r'^(\d+\s+)?Go to comments(\s+Repost)?$',
    r'Profile Badge for the Achievement',
]]


def is_chrome(s):
    return any(p.search(s) for p in CHROME)


def find_starts(S, extra):
    """Line indexes (0-based) where a new thread chunk begins."""
    N = len(S)
    starts = {0}
    for i, s in enumerate(S):
        if s == 'Back[':
            starts.add(i)
        elif s.startswith('# ') and not CS_RE.match(s):
            j = i - 1
            while j >= 0 and not S[j]:
                j -= 1
            if j >= 0 and S[j] == '---':
                starts.add(j)
        elif s == '---':
            # A separator followed by a post-level 'Go to comments' block opens a post
            # whose title and body were lost in the paste.
            nxt = next((S[j] for j in range(i + 1, min(i + 4, N)) if S[j]), '')
            if POST_VOTE_RE.match(nxt):
                starts.add(i)
    starts.update(extra)
    return sorted(starts)


def parse(S, used, a, b):
    """Parse one chunk S[a:b]. Marks every consumed line index in `used`."""
    title_i = None
    for i in range(a, b):
        s = S[i]
        if s.startswith('# ') and not CS_RE.match(s):
            title_i = i
            break
        if AGE_RE.match(s) or VOTE_RE.match(s):
            break

    sub = age_post = None
    if title_i is not None:
        used.add(title_i)
        for i in range(a, title_i):
            s = S[i]
            if not s:
                continue
            m = META_SUB_RE.match(s)
            if m:
                sub, age_post = m.group(1), m.group(2)
                used.add(i)
                continue
            if META_AUTH_RE.match(s):  # the post author line is consumed, never stored
                used.add(i)
                continue
            if is_chrome(s):
                used.add(i)  # unknown pre-title text stays unused, so the gate reports it
    title = S[title_i][2:].strip() if title_i is not None else None

    first_age = next((i for i in range(a, b) if AGE_RE.match(S[i])), b)
    go_before_age = any(POST_VOTE_RE.match(S[i]) for i in range(a, first_age))
    state = 'post' if (title_i is not None or go_before_age) else 'comments'
    start_i = title_i + 1 if title_i is not None else a

    post_lines, comments, buf = [], [], []
    post_score = post_declared = None
    post_vote_seen = False
    cur = None
    pending_deleted = False
    sub_from_comments = None
    flair_open = False

    def close_open(score):
        nonlocal cur, buf
        cur['score'] = score
        cur['body'] = '\n'.join(buf)
        comments.append(cur)
        cur, buf = None, []

    def close_headerless(score):
        nonlocal buf
        comments.append({'is_op': False, 'deleted': False, 'age_raw': None,
                         'score': score, 'body': '\n'.join(buf)})
        buf = []

    for i in range(start_i, b):
        s = S[i]
        if not s:
            continue
        if state == 'post' and s == '[' and not flair_open:
            flair_open = True
            used.add(i)
            continue
        if flair_open:  # flair block ends at its '](...flair...)' line
            used.add(i)
            if s.startswith(']('):
                flair_open = False
            continue

        m_vote = VOTE_RE.match(s)
        if m_vote and 'Go to comments' in s:
            used.add(i)
            if not post_vote_seen:
                post_vote_seen = True
                post_score = int(m_vote.group(1))
                post_declared = int(m_vote.group(2)) if m_vote.group(2) else None
            state = 'comments'
            continue

        if m_vote:  # a comment's vote line closes that comment
            used.add(i)
            if state == 'post':
                state = 'comments'
            if cur is not None:
                cur['score'] = int(m_vote.group(1))
                cur['body'] = '\n'.join(buf)
                comments.append(cur)
                cur = None
            else:
                comments.append({'is_op': False,
                                 'deleted': pending_deleted, 'age_raw': None,
                                 'score': int(m_vote.group(1)), 'body': '\n'.join(buf)})
            buf, pending_deleted = [], False
            continue

        m_age = AGE_RE.match(s)
        if m_age:
            used.add(i)
            if state == 'post':
                state = 'comments'
            if cur is not None:
                close_open(None)
            elif buf:
                close_headerless(None)
            cur = {'is_op': (m_age.group(1) or '').strip() == 'OP',
                   'deleted': pending_deleted, 'age_raw': m_age.group(2), 'score': None, 'body': ''}
            if sub_from_comments is None:
                sub_from_comments = m_age.group(3)
            pending_deleted = False
            continue

        if DELETED_RE.match(s) or AUTHOR_RE.match(s) or AVATAR_RE.match(s):
            used.add(i)
            if state == 'post':
                state = 'comments'
            if cur is not None:
                close_open(None)
            elif buf:
                close_headerless(None)
            if DELETED_RE.match(s):
                pending_deleted = True
            continue

        if is_chrome(s):
            used.add(i)
            continue

        used.add(i)
        if state == 'post':
            post_lines.append(s)
        else:
            buf.append(s)

    if cur is not None:
        close_open(None)
    elif buf:
        close_headerless(None)

    return {
        'title': title,
        'subreddit': sub or sub_from_comments,
        'post': {'age_raw': age_post, 'score': post_score,
                 'body': '\n'.join(post_lines)},
        'comments': comments,
        'declared_comment_count': post_declared,
        'chunk': [a + 1, b],
    }


def build(threads, src):
    seen = {}
    body_threads = {}
    n_comments = n_votes = 0
    for idx, th in enumerate(threads, 1):
        slug = re.sub(r'[^a-z0-9]+', '-', (th['title'] or '').lower()).strip('-')[:60] or 'untitled'
        key = f't{idx:02d}_{slug}'
        if key in seen:
            seen[key] += 1
            key = f'{key}-{seen[key]}'
        else:
            seen[key] = 1
        comments = []
        for n, c in enumerate(th['comments'], 1):
            comments.append({'id': f'{key}-c{n:03d}', 'is_op': c['is_op'],
                             'deleted': c['deleted'], 'age_raw': c['age_raw'], 'score': c['score'],
                             'body': c['body'], 'parent_id': None})
            n_comments += 1
            if c['score'] is not None:
                n_votes += 1
        body_threads[key] = {'title': th['title'], 'subreddit': th['subreddit'],
                             'post': th['post'], 'comments': comments}
    doc = {
        'schema_version': '1',
        'source_file': os.path.basename(src),
        'extracted_at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
        'totals': {'threads': len(threads), 'comments': n_comments, 'comments_with_votes': n_votes},
    }
    doc.update(body_threads)
    return doc, body_threads


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('raw')
    ap.add_argument('out')
    ap.add_argument('--start', type=int, action='append', default=[], metavar='LINE')
    args = ap.parse_args()

    L = io.open(args.raw, encoding='utf-8').read().split('\n')
    S = [l.strip() for l in L]
    N = len(S)
    starts = find_starts(S, [n - 1 for n in args.start])
    bounds = list(zip(starts, starts[1:] + [N]))

    used = set()
    threads = [parse(S, used, a, b) for a, b in bounds]
    doc, body_threads = build(threads, args.raw)

    # Keep image transcriptions ('attachments') already in the output file, keyed by
    # thread and comment id, so a re-parse does not drop them.
    if os.path.exists(args.out):
        old = json.load(io.open(args.out, encoding='utf-8'))
        for key, th in old.items():
            if key not in body_threads or not isinstance(th, dict):
                continue
            if th.get('post', {}).get('attachments'):
                body_threads[key]['post']['attachments'] = th['post']['attachments']
            old_comments = {c['id']: c for c in th.get('comments', [])}
            for c in body_threads[key]['comments']:
                if old_comments.get(c['id'], {}).get('attachments'):
                    c['attachments'] = old_comments[c['id']]['attachments']
    io.open(args.out, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')

    print(f"threads={len(threads)} comments={doc['totals']['comments']} "
          f"with_votes={doc['totals']['comments_with_votes']}")
    for k, th in zip(body_threads, threads):
        print(f"  {k}: title={th['title']!r} sub={th['subreddit']} post_score={th['post']['score']} "
              f"comments={len(th['comments'])} declared={th['declared_comment_count']} chunk={th['chunk']}")
    unassigned = [(i + 1, L[i]) for i in range(N) if S[i] and i not in used]
    print(f'GATE unassigned non-blank lines: {len(unassigned)}')
    for ln, txt in unassigned[:60]:
        print(f'  L{ln}: {txt[:120]}')
    return 1 if unassigned else 0


if __name__ == '__main__':
    sys.exit(main())
