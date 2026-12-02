"""Read-only public release checks; no downloading or replacing executables."""

import json
import re
import tomllib
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

RELEASES_URL = 'https://github.com/ddd22mm/mapago/releases'
LATEST_API = 'https://api.github.com/repos/ddd22mm/mapago/releases/latest'


def current_version():
    manifest = Path(__file__).resolve().parent.parent / 'pyproject.toml'
    with manifest.open('rb') as stream:
        version = tomllib.load(stream)['project']['version']
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('앱 버전은 X.Y.Z 형식이어야 합니다.')
    return version


def release_status(current, payload):
    unknown = {'status': 'unknown', 'latest': None, 'url': RELEASES_URL,
               'message': '최신 버전을 확인하지 못했습니다.'}
    if not isinstance(payload, dict):
        return unknown
    tag = payload.get('tag_name')
    if (not isinstance(tag, str) or not re.fullmatch(r'v?[0-9]+\.[0-9]+\.[0-9]+', tag)
            or payload.get('draft') or payload.get('prerelease')):
        return unknown
    latest = tag.removeprefix('v')
    installed = tuple(map(int, current.split('.')))
    released = tuple(map(int, latest.split('.')))
    status = 'update' if installed < released else 'ahead' if installed > released else 'current'
    return {'status': status, 'latest': latest, 'url': RELEASES_URL + '/tag/' + tag,
            'message': {'update': '업데이트 필요', 'current': '최신 버전입니다.',
                        'ahead': '최신 배포보다 앞선 개발 버전입니다.'}[status]}


def check_latest(current):
    request = Request(LATEST_API, headers={'User-Agent': 'Mapago/' + current,
                                         'Accept': 'application/vnd.github+json'})
    try:
        with urlopen(request, timeout=5) as response:
            body = response.read(512 * 1024 + 1)
            if len(body) > 512 * 1024:
                raise ValueError('Release response too large')
            return release_status(current, json.loads(body))
    except HTTPError as exc:
        if exc.code == 404:
            return {'status': 'unpublished', 'latest': None, 'url': RELEASES_URL,
                    'message': '공개된 최신 배포를 찾지 못했습니다.'}
    except (OSError, URLError, ValueError, HTTPException):
        pass
    return {'status': 'unknown', 'latest': None, 'url': RELEASES_URL,
            'message': '버전 확인 실패 · 인터넷 연결 후 다시 확인하세요.'}
