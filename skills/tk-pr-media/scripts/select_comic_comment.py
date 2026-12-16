import argparse
import json
import re
import sys
from urllib.parse import urlsplit


MARKER = '<!-- tigerkit:pr-comic -->'
ISSUE_PATH = re.compile(r'(?:/[^?#]+)?/repos/([^/]+/[^/]+)/issues/([1-9][0-9]*)')
PR_PATH = re.compile(r'/([^/]+/[^/]+)/pull/([1-9][0-9]*)')
COMMENT_PATH = re.compile(r'/([^/]+/[^/]+)/(?:pull|issues)/([1-9][0-9]*)')


def positive_id(value):
    return type(value) is int and value > 0


def url_target(value, path_pattern, fragment=''):
    if not isinstance(value, str) or any(char.isspace() for char in value):
        return None
    try:
        url = urlsplit(value)
        matched = path_pattern.fullmatch(url.path)
        if (url.scheme != 'https' or not url.hostname or url.username is not None
                or url.query or url.fragment != fragment or matched is None):
            return None
        return url.netloc.lower(), matched[1].lower(), matched[2]
    except ValueError:
        return None


def select_comment(pages, issue_url, pr_url, author_id):
    issue = url_target(issue_url, ISSUE_PATH)
    pr = url_target(pr_url, PR_PATH)
    if issue is None or pr is None or issue[1:] != pr[1:] or not positive_id(author_id):
        raise ValueError('invalid-target')
    if not isinstance(pages, list) or not pages or not all(isinstance(page, list) for page in pages):
        raise ValueError('invalid-comment-pages')

    matches = []
    seen_ids = set()
    for page in pages:
        for comment in page:
            if not isinstance(comment, dict) or not positive_id(comment.get('id')):
                raise ValueError('invalid-comment')
            comment_id = comment['id']
            if comment_id in seen_ids:
                raise ValueError('duplicate-comment-id')
            seen_ids.add(comment_id)
            if url_target(comment.get('issue_url'), ISSUE_PATH) != issue:
                raise ValueError('comment-on-different-target')
            body = comment.get('body')
            if not isinstance(body, str):
                raise ValueError('invalid-comment-body')
            count = body.count(MARKER)
            if count == 0:
                continue
            if count != 1 or body.splitlines()[0] != MARKER:
                raise ValueError('ambiguous-marker')
            matches.append(comment)

    if not matches:
        return {'action': 'create'}
    if len(matches) != 1:
        raise ValueError('multiple-marked-comments')

    comment = matches[0]
    author = comment.get('user')
    if not isinstance(author, dict) or not positive_id(author.get('id')) or author['id'] != author_id:
        raise ValueError('comment-author-mismatch')
    comment_id = comment['id']
    comment_url = comment.get('html_url')
    if url_target(comment_url, COMMENT_PATH, f'issuecomment-{comment_id}') != pr:
        raise ValueError('invalid-comment-url')
    return {'action': 'update', 'comment_id': comment_id, 'comment_url': comment_url}


def main():
    parser = argparse.ArgumentParser(description='Select a PR comic comment from GitHub issue comment pages.')
    parser.add_argument('--issue-url', required=True)
    parser.add_argument('--pr-url', required=True)
    parser.add_argument('--author-id', required=True, type=int)
    args = parser.parse_args()
    try:
        result = select_comment(json.load(sys.stdin), args.issue_url, args.pr_url, args.author_id)
    except (json.JSONDecodeError, UnicodeDecodeError):
        print(json.dumps({'action': 'blocked', 'reason': 'invalid-json'}))
        return 1
    except ValueError as error:
        print(json.dumps({'action': 'blocked', 'reason': str(error)}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    sys.exit(main())
