"""Compress bulk read responses, avoiding photos and already compressed ZIPs."""
from starlette.middleware.gzip import GZipMiddleware

READS = {'/entries', '/recipes', '/home-summary', '/recent-ingredients', '/manual-ingredients',
         '/favorites', '/search', '/search/bls', '/journal/entries', '/alcohol-summary', '/statistics', '/statistics/day'}


class ReadCompression:
    def __init__(self, app):
        self.app = app
        self.compressed = GZipMiddleware(self.chunks, minimum_size=1024, compresslevel=3)

    async def chunks(self, scope, receive, send):
        async def bounded(message):
            body = message.get('body', b'')
            if message['type'] == 'http.response.body' and len(body) > 65536:
                # Bound each compression operation and let ASGI apply streaming
                # backpressure instead of offloading one entire large response.
                for start in range(0, len(body), 65536):
                    await send({**message, 'body': body[start:start+65536],
                                'more_body': start+65536 < len(body) or message.get('more_body', False)})
            else:
                await send(message)
        await self.app(scope, receive, bounded)

    async def __call__(self, scope, receive, send):
        path = scope.get('path', '')
        use = scope['type'] == 'http' and scope.get('method') == 'GET' and (
            path in READS or path.startswith('/recipes/'))
        await (self.compressed if use else self.app)(scope, receive, send)
