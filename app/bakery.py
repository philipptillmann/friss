"""Moss catalogue and reviewed nutrition imports; no remote calls while disabled."""
import copy
import html
import json
import math
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlsplit

import httpx
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field

HOST = 'baeckerei-moss.de'
BASE = 'https://' + HOST
NAME = 'Bäckerei Moss'
MAX_BYTES = 4 * 1024 * 1024
STORE = BASE + '/wp-json/wc/store/v1/products'
cache = None


def source_url(value):
    """Display-only source links for manually maintained other bakeries."""
    try:
        url = urlsplit(value.strip())
        if url.scheme != 'https' or not url.hostname or url.username or url.password or url.port not in (None, 443):
            raise ValueError()
        if any(ord(character) < 33 for character in value.strip()):
            raise ValueError()
    except ValueError:
        raise HTTPException(422, 'Use an HTTPS bakery source link without credentials')
    return url.geturl()


def canonical_url(value):
    try:
        url = urlsplit(value.strip())
        if url.scheme != 'https' or url.hostname != HOST or url.username or url.password or url.port not in (None, 443):
            raise ValueError()
        if not re.fullmatch(r'/produkt/[a-z0-9-]{1,200}/?', url.path):
            raise ValueError()
    except ValueError:
        raise HTTPException(422, 'Use a Moss product link: https://baeckerei-moss.de/produkt/…/')
    return BASE + url.path.rstrip('/') + '/'


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.parts = {key: [] for key in ('h1', 'naehrwerte-container', 'inhaltsstoffe', 'allergene')}

    def handle_starttag(self, tag, attrs):
        if tag in ('br', 'img', 'input', 'meta', 'link', 'hr', 'source', 'wbr'):
            return
        attributes = dict(attrs)
        self.stack.append((tag, 'summary' if 'entry-summary' in attributes.get('class', '').split() else attributes.get('id')))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, text):
        if any(tag in ('script', 'style') for tag, _ in self.stack):
            return
        keys = {key for tag, key in self.stack}
        if any(tag == 'h1' for tag, _ in self.stack) or 'summary' in keys and any(tag == 'h2' for tag, _ in self.stack):
            keys.add('h1')
        for key in keys & self.parts.keys():
            self.parts[key].append(text)

    def text(self, key):
        return ' '.join(' '.join(self.parts[key]).split())


def numeric(value):
    # German decimal comma and dot thousands; no unknown/bounded values guessed.
    if not re.fullmatch(r'(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?', value):
        raise ValueError()
    return float(value.replace('.', '').replace(',', '.'))


def draft(name, text, url, ingredients='', allergens=''):
    if not name or len(name) > 200 or not re.search(r'\bpro\s*100\s*g\b', text, re.I):
        raise HTTPException(422, 'No clearly labelled per-100-g Moss nutrition found')
    nutrients = {}
    original = []
    patterns = [
        ('Fett', r'\bfett', 'FatTotal', 'g'),
        ('Gesättigte Fettsäuren', r'gesättigte\s+fettsäuren', 'FatSaturated', 'g'),
        ('Kohlenhydrate', r'\bkohlenhydrate', 'Carbohydrates', 'g'),
        ('Zucker', r'\bzucker', 'Sugar', 'g'),
        ('Ballaststoffe', r'(?<!lösliche )(?<!unlösliche )\bballaststoffe', 'Fiber', 'g'),
        ('Eiweiß', r'\b(?:eiweiß|eiweiss|protein)', 'Protein', 'g'),
        ('Salz', r'\bsalz', 'Sodium', 'g'),
        ('Energie', r'', 'EnergyConsumed', 'kcal'),
    ]
    for label, pattern, key, unit in patterns:
        matches = [match[1] for match in re.finditer(pattern + r'\s*:?\s*(?<![\d.,])(\d[\d.,]*)\s*' + unit + r'\b', text, re.I)
                   if not text[:match.start(1)].rstrip().endswith(('<', '>', '≤', '≥'))]
        try:
            values = [numeric(value) for value in matches]
        except ValueError:
            continue
        if not values:
            continue
        if len(set(values)) != 1:
            raise HTTPException(422, 'Conflicting Moss nutrition: ' + label)
        value = values[0]
        if not math.isfinite(value) or unit == 'g' and value > 100:
            raise HTTPException(422, 'Implausible Moss nutrient value: ' + label)
        original.append({'name': label, 'value': value, 'unit': unit})
        if key == 'Sodium':
            value *= 400
            unit = 'mg'
        nutrients['dietary' + key] = {'value': value, 'unit': unit}
    if not nutrients:
        raise HTTPException(422, 'No supported Moss nutrition values found')
    warnings = ['Review the published per-100-g values before saving. Missing nutrients remain unknown.',
                'Salt is converted to sodium: salt in g × 400 = sodium in mg. Carbohydrates already follow European labelling.']
    return {'name_de': name, 'name_en': name, 'basis_unit': 'g', 'nutrients': nutrients,
            'ethanol_g_per100': None, 'warnings': warnings,
            'notes': '\n'.join(filter(None, [NAME, url, text, 'Zutaten: ' + ingredients if ingredients else '',
                                           'Allergene: ' + allergens if allergens else '']))[:10000],
            'source': {'provider': 'Bakery', 'bakery_name': NAME, 'url': canonical_url(url),
                       'imported_at': datetime.now(timezone.utc).isoformat(), 'basis_g': 100,
                       'basis_ml': None, 'values': original}}


def parse(content, url):
    page = Page()
    page.feed(content)
    return draft(page.text('h1'), page.text('naehrwerte-container'), canonical_url(url),
                 page.text('inhaltsstoffe'), page.text('allergene'))


async def fetch(url, params=None, product=False):
    if product:
        url = canonical_url(url)
    elif url != STORE:
        raise HTTPException(422, 'Unsupported bakery catalogue')
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=False,
                                     headers={'User-Agent': 'Friss/1.49 (self-hosted bakery nutrition importer)'}) as client:
            for _ in range(3):
                async with client.stream('GET', url, params=params) as response:
                    if product and response.status_code in (301, 302, 303, 307, 308):
                        from urllib.parse import urljoin
                        url = canonical_url(urljoin(url, response.headers.get('location', '')))
                        continue
                    if response.status_code == 404:
                        raise HTTPException(404, 'Moss product not found')
                    if response.status_code != 200:
                        raise HTTPException(502, 'Moss is unavailable or has limited requests; try again later')
                    expected = 'text/html' if product else 'application/json'
                    if expected not in response.headers.get('content-type', '').lower():
                        raise HTTPException(502, 'Unexpected Moss response format')
                    data = bytearray()
                    async for chunk in response.aiter_bytes():
                        data.extend(chunk)
                        if len(data) > MAX_BYTES:
                            raise HTTPException(502, 'Moss response exceeds size limit')
                    return bytes(data).decode(response.encoding or 'utf-8', errors='replace')
        raise HTTPException(502, 'Too many Moss redirects')
    except httpx.HTTPError:
        raise HTTPException(502, 'Moss could not be reached; saved bakery foods remain available offline')


async def catalogue():
    global cache
    if cache and cache[0] > time.monotonic():
        return copy.deepcopy(cache[1])
    found = {}
    warnings = []
    for category, label in ((134, 'Brot'), (131, 'Brötchen')):
        for page in range(1, 4):
            try:
                products = json.loads(await fetch(STORE, {'category': category, 'per_page': 100, 'page': page}))
                if not isinstance(products, list):
                    raise ValueError()
            except (ValueError, HTTPException) as error:
                warnings.append(label + ': ' + str(getattr(error, 'detail', 'Invalid catalogue response')))
                break
            for product in products:
                try:
                    url = canonical_url(product['permalink'])
                    name = html.unescape(product['name']).strip()
                    if not name or len(name) > 200:
                        continue
                    # Catalogue attributes mirror the Moss product template, whose
                    # fixed nutrition heading is “Nährwerte (pro 100g)”. Saving a
                    # product always fetches and verifies its actual HTML heading.
                    attributes = {a['name']: ', '.join(t['name'] for t in a.get('terms', []))
                                  for a in product.get('attributes', [])}
                    text = 'pro 100g ' + attributes.get('Nährwerte', '')
                    if attributes.get('Brennwert kcal'):
                        text += ' ' + attributes['Brennwert kcal'] + ' kcal'
                    try:
                        values = draft(name, text, url)['nutrients']
                    except HTTPException:
                        values = {}
                    found[url] = {'name': name, 'url': url, 'category': label,
                                  'bakery_name': NAME, 'nutrients': values}
                except (KeyError, TypeError, HTTPException):
                    continue
            if len(products) < 100:
                break
            if page == 3:
                warnings.append(label + ': catalogue limited to 300 products; individual product links remain supported')
    if not found:
        raise HTTPException(502, 'Moss catalogue unavailable; use a product link or your saved bakery foods')
    result = {'products': sorted(found.values(), key=lambda item: item['name'].casefold()),
              'warnings': warnings, 'fetched_at': datetime.now(timezone.utc).isoformat()}
    cache = (time.monotonic() + 300, result)
    return copy.deepcopy(result)


class Import(BaseModel):
    url: str = Field(min_length=1, max_length=2000)


def install(app, db, auth):
    def enabled():
        with db() as connection:
            row = connection.execute('SELECT payload FROM preferences WHERE id=1').fetchone()
        if not row or not json.loads(row['payload']).get('bakery_enabled', False):
            raise HTTPException(409, 'Enable the bakery page in Settings first')

    @app.get('/bakeries/moss/catalogue', dependencies=[Depends(auth)])
    async def products():
        enabled()
        return await catalogue()

    @app.post('/bakeries/import', dependencies=[Depends(auth)])
    async def preview(body: Import):
        enabled()
        url = canonical_url(body.url)
        return parse(await fetch(url, product=True), url)
