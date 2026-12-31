"""Authenticated GitHub requests for the private J-Box release repository.

Only the GitHub API / github.com download endpoints receive the token.  GitHub
redirects release assets to a signed objects.githubusercontent.com URL; that
cross-origin redirect must not carry the Authorization header.
"""
import os
import urllib.parse
import urllib.request


TOKEN_ENV_NAMES = ('MY_GITHUB_TOKEN', 'GH_TOKEN', 'GITHUB_TOKEN')


def github_token():
    for name in TOKEN_ENV_NAMES:
        value = os.environ.get(name, '').strip()
        if value:
            return value
    return ''


def github_headers(accept='application/vnd.github+json'):
    headers = {
        'User-Agent': 'aoxi-openwrt-J-Box',
        'Accept': accept,
        'X-GitHub-Api-Version': '2022-11-28',
    }
    token = github_token()
    if token:
        headers['Authorization'] = f'Bearer {token}'
    return headers


class NoCrossOriginAuthorizationRedirect(urllib.request.HTTPRedirectHandler):
    """urllib keeps Authorization on redirects by default; don't leak it to the asset CDN."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new_request = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_request is None:
            return None
        old = urllib.parse.urlsplit(req.full_url)
        new = urllib.parse.urlsplit(new_request.full_url)
        if (old.scheme, old.hostname, old.port) != (new.scheme, new.hostname, new.port):
            new_request.remove_header('Authorization')
        return new_request


_OPENER = urllib.request.build_opener(NoCrossOriginAuthorizationRedirect)


def open_url(url, *, accept='application/vnd.github+json', timeout=60):
    return _OPENER.open(urllib.request.Request(url, headers=github_headers(accept)), timeout=timeout)
