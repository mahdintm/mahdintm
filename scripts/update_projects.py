#!/usr/bin/env python3
"""Refresh featured projects using stable public repository IDs."""
import argparse
import html
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

OWNER = 'mahdintm'
FEATURED = {
    872501416: 'Country IP ranges for IPv4/IPv6, firewalls and automation.',
    1311742389: 'IP list automation with RouterOS exports and tests.',
    580225937: 'JavaScript WebRTC project.',
}
START = '<!-- PROJECTS:START -->'
END = '<!-- PROJECTS:END -->'


def fetch_public_repos():
    result = []
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'mahdintm-profile-sync'}
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = 'Bearer ' + token
    for page in range(1, 101):
        url = f'https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&page={page}'
        with urlopen(Request(url, headers=headers), timeout=30) as resp:
            items = json.load(resp)
        if not isinstance(items, list):
            raise ValueError('Unexpected GitHub response')
        result.extend(items)
        if len(items) < 100:
            return result
    raise ValueError('Pagination limit exceeded')


def selected(repos):
    by_id = {r['id']: r for r in repos if not r.get('private') and r.get('owner', {}).get('login', '').lower() == OWNER}
    if not FEATURED.keys() <= by_id.keys():
        raise ValueError('A featured repository is missing; preserving previous output')
    return [by_id[i] for i in FEATURED]


def label(value):
    return html.escape(' '.join(str(value).split())).replace('|', '&#124;').replace('[', '&#91;').replace(']', '&#93;').replace('*', '&#42;').replace('_', '&#95;')


def render_section(repos):
    lines = ['<img src="./assets/project-highlights.svg" alt="Featured public repositories, updated automatically from GitHub." width="100%" />',
             '', '| Repository | Focus | Stars |', '| :--- | :--- | ---: |']
    for r in repos:
        desc = r.get('description') or FEATURED[r['id']]
        lines.append(f"| [**{label(r['name'])}**]({r['html_url']}) | {label(desc)} | {r['stargazers_count']} |")
    netatlas = repos[0]
    lines += ['', f"[**NetAtlas download portal**](https://{OWNER}.github.io/{netatlas['name']}/) · [**Official NetAtlas**](https://netatlas.negincloud.com/downloads)",
              '', '[Explore all public repositories →](https://github.com/mahdintm?tab=repositories)', '',
              '<sub>Featured repository names, descriptions and stars are refreshed automatically from GitHub.</sub>']
    return '\n'.join(lines)


def render_svg(repos):
    components = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="218" viewBox="0 0 960 218" role="img" aria-labelledby="title desc">',
        '<title id="title">Featured public repositories</title>',
        '<desc id="desc">' + html.escape(', '.join(r['name'] for r in repos)) + '</desc>',
        '<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#08111F"/><stop offset="1" stop-color="#10263A"/></linearGradient></defs>',
        '<rect x="1" y="1" width="958" height="216" rx="22" fill="url(#bg)" stroke="#29455B"/>',
        '<text x="30" y="40" fill="#F3F8FF" font-family="Arial,sans-serif" font-weight="700" font-size="25">Featured public repositories</text>',
    ]
    for i, r in enumerate(repos):
        x = 28 + i * 305
        color = ['#42D7E6', '#88A8FF', '#70E6A7'][i]
        name = r['name']
        if len(name) > 31:
            name = name[:28] + '…'
        font = 15 if len(name) > 20 else 19
        language = r.get('language') or 'Repository'
        components += [
            f'<rect x="{x}" y="62" width="294" height="129" rx="13" fill="#0B1728" stroke="#2B455E"/>',
            f'<rect x="{x+16}" y="82" width="5" height="26" rx="2" fill="{color}"/>',
            f'<text x="{x+30}" y="102" fill="#EBF4FC" font-family="Arial,sans-serif" font-weight="700" font-size="{font}">{html.escape(name)}</text>',
            f'<text x="{x+16}" y="135" fill="#A8BBCD" font-family="Arial,sans-serif" font-size="14">{html.escape(language)}</text>',
            f'<text x="{x+16}" y="166" fill="{color}" font-family="Arial,sans-serif" font-weight="600" font-size="14">★ {r["stargazers_count"]} stars · {r["forks_count"]} forks</text>',
        ]
    return '\n'.join(components + ['</svg>']) + '\n'


def update(root, repos):
    featured = selected(repos)
    rd = root / 'README.md'
    original = rd.read_text()
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError('Expected exactly one featured project section')
    pattern = re.escape(START) + r'.*?' + re.escape(END)
    updated = re.sub(pattern, lambda _: START + '\n\n' + render_section(featured) + '\n\n' + END, original, flags=re.S)
    image = render_svg(featured)
    if updated != original:
        rd.write_text(updated)
    svg = root / 'assets/project-highlights.svg'
    if not svg.exists() or svg.read_text() != image:
        svg.write_text(image)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture', type=Path, help='Use a local repository JSON fixture')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    update(args.root, json.loads(args.fixture.read_text()) if args.fixture else fetch_public_repos())
