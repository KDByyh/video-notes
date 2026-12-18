"""Share public video identifiers across the CLI and the stdlib-only hook."""
import re
from urllib.parse import parse_qs, urlencode, urlsplit


def public_url(url):
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ('http', 'https') or not parsed.hostname:
            raise ValueError
        host = parsed.hostname
        authority = f'[{host}]' if ':' in host else host
        if parsed.port:
            authority += f':{parsed.port}'
        query = parse_qs(parsed.query, keep_blank_values=True)
        fields = {}
        if 'p' in query:
            if len(query['p']) != 1 or not re.fullmatch('[1-9][0-9]*', query['p'][0]):
                raise ValueError
            fields['p'] = query['p'][0]
        if host in ('youtube.com','www.youtube.com','m.youtube.com','music.youtube.com') and 'v' in query:
            if not re.fullmatch('[A-Za-z0-9_-]{11}',query['v'][0]):
                raise ValueError
            fields['v'] = query['v'][0]
        return parsed._replace(netloc=authority,query=urlencode(fields),fragment='').geturl()
    except ValueError:
        raise ValueError('请提供有效的公开链接和分集编号') from None


def queue_source(value):
    if re.fullmatch(r'[A-Za-z0-9_-]+',value):
        return value
    return public_url(value)


def public_title(value):
    if re.search(r'https?://|(?:cookie|authorization|token)\s*[:=]',value,re.I):
        return ''
    return value.strip()[:200]
