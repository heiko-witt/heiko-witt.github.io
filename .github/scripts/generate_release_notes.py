#!/usr/bin/env python3
"""
Fetch merged pull requests and generate release notes markdown.
"""

import os
import requests
from datetime import datetime
from collections import defaultdict

GITHUB_USERNAME = os.environ.get('GITHUB_USERNAME', 'heiko-witt')
GITHUB_REPO = os.environ.get('GITHUB_REPO', 'heiko.witt.github.io')
GITHUB_TOKEN = os.environ.get('GITHUB_TOKEN')
OUTPUT_FILE = 'docs/about/release-notes.md'

def fetch_merged_prs(username, repo, token):
    """Fetch all merged pull requests for a repository."""
    headers = {'Accept': 'application/vnd.github.v3+json'}
    if token:
        headers['Authorization'] = f'token {token}'

    prs = []
    page = 1
    per_page = 100

    while True:
        url = f'https://api.github.com/repos/{username}/{repo}/pulls'
        params = {
            'page': page,
            'per_page': per_page,
            'state': 'closed',
            'sort': 'updated',
            'direction': 'desc'
        }

        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()

        page_prs = response.json()
        if not page_prs:
            break

        # Filter for merged PRs only
        merged_prs = [pr for pr in page_prs if pr.get('merged_at')]
        prs.extend(merged_prs)

        page += 1
        if len(page_prs) < per_page:
            break

    return prs

def format_pr(pr):
    """Format a single PR as markdown."""
    number = pr['number']
    title = pr['title']
    url = pr['html_url']
    merged_at = pr['merged_at'][:10]  # Just the date part
    author = pr['user']['login']
    labels = [label['name'] for label in pr.get('labels', [])]

    label_str = ''
    if labels:
        label_str = ' ' + ' '.join(f'[{label}]' for label in labels)

    return f"- **#{number}**: [{title}]({url}){label_str} — *{author}, {merged_at}*"

def group_prs_by_month(prs):
    """Group PRs by year-month."""
    grouped = defaultdict(list)
    for pr in prs:
        merged_at = pr['merged_at'][:7]  # YYYY-MM
        grouped[merged_at].append(pr)
    return grouped

def generate_markdown(prs):
    """Generate the full markdown content."""
    now = datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')
    total = len(prs)

    content = f"""# Release Notes

> Automatically generated from merged pull requests on {now} | Total merged PRs: {total}

"""

    # Group by month
    grouped = group_prs_by_month(prs)

    # Sort months descending (newest first)
    for month in sorted(grouped.keys(), reverse=True):
        month_prs = grouped[month]
        # Format month nicely
        try:
            month_date = datetime.strptime(month, '%Y-%m')
            month_str = month_date.strftime('%B %Y')
        except ValueError:
            month_str = month

        content += f"\n## {month_str} ({len(month_prs)} PRs)\n\n"
        for pr in month_prs:
            content += format_pr(pr) + "\n"

    content += f"\n---\n\n*Generated from [merged pull requests](https://github.com/{GITHUB_USERNAME}/{GITHUB_REPO}/pulls?q=is%3Apr+is%3Amerged).*"

    return content

def main():
    print(f"Fetching merged PRs for {GITHUB_USERNAME}/{GITHUB_REPO}...")
    prs = fetch_merged_prs(GITHUB_USERNAME, GITHUB_REPO, GITHUB_TOKEN)
    print(f"Found {len(prs)} merged pull requests")

    markdown = generate_markdown(prs)

    with open(OUTPUT_FILE, 'w') as f:
        f.write(markdown)

    print(f"Generated {OUTPUT_FILE}")

if __name__ == '__main__':
    main()