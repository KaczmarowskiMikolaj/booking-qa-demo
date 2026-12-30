from threading import Thread

import pytest

import demo_app


@pytest.fixture
def demo_url():
    server = demo_app.make_server()
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
