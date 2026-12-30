import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from demo_app import make_server
pytestmark = pytest.mark.api


def request(demo_url, path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = Request(demo_url + path, data=body, headers={'Content-Type': 'application/json'})
    try:
        response = urlopen(req, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


def booking(**overrides):
    return {'name': 'Alex', 'slot': '09:00', 'service': 'consultation', **overrides}


def test_services_have_expected_price(demo_url):
    status, services = request(demo_url, '/api/services')
    assert status == 200
    assert services[0]['price'] == 100


def test_create_booking(demo_url):
    status, result = request(demo_url, '/api/bookings', booking(name=' Alex '))
    assert status == 201
    assert result['name'] == 'Alex'
    assert result['price'] == 100
    assert request(demo_url, '/api/bookings')[1] == [result]


@pytest.mark.parametrize('changes', [
    {'name': ''}, {'name': '   '}, {'name': 'x' * 81}, {'name': None},
    {'slot': '12:00'}, {'service': 'unknown'},
])
def test_invalid_booking_rejected(demo_url, changes):
    status, _ = request(demo_url, '/api/bookings', booking(**changes))
    assert status == 400
    assert request(demo_url, '/api/bookings')[1] == []


def test_duplicate_slot_rejected(demo_url):
    assert request(demo_url, '/api/bookings', booking())[0] == 201
    status, result = request(demo_url, '/api/bookings', booking(name='Sam'))
    assert status == 409
    assert result['error'] == 'Slot already booked'
    assert len(request(demo_url, '/api/bookings')[1]) == 1


def test_unknown_endpoint(demo_url):
    assert request(demo_url, '/missing')[0] == 404


@pytest.mark.parametrize('body', [b'', b'{', b'[]', b'null', b'\xff', b'x' * 4097])
def test_invalid_json_body_leaves_bookings_empty(demo_url, body):
    req = Request(
        demo_url + '/api/bookings', data=body, headers={'Content-Type': 'application/json'}
    )
    with pytest.raises(HTTPError) as rejected:
        urlopen(req, timeout=5)
    with rejected.value as response:
        assert response.code == 400
        assert json.load(response) == {'error': 'Invalid JSON'}
    assert request(demo_url, '/api/bookings') == (200, [])


def test_availability_exposes_only_slot_status(demo_url):
    assert request(demo_url, '/api/bookings', booking(name='Alex'))[0] == 201
    assert request(demo_url, '/api/availability') == (200, [
        {'time': '09:00', 'available': False},
        {'time': '10:00', 'available': True},
        {'time': '11:00', 'available': True},
    ])


def test_server_instances_have_independent_bookings(demo_url):
    assert request(demo_url, '/api/bookings', booking())[0] == 201
    with make_server() as second_server:
        worker = Thread(target=second_server.serve_forever)
        worker.start()
        try:
            second_url = f'http://127.0.0.1:{second_server.server_port}'
            assert request(second_url, '/api/bookings') == (200, [])
        finally:
            second_server.shutdown()
            worker.join()


@pytest.mark.stress
def test_many_clients_compete_for_one_slot(demo_url):
    def submit(index):
        return request(demo_url, '/api/bookings', booking(name=f'Visitor {index}'))

    start = perf_counter()
    with ThreadPoolExecutor(max_workers=8) as clients:
        results = list(clients.map(submit, range(64)))

    assert Counter(status for status, _ in results) == {201: 1, 409: 63}
    winners = [payload for status, payload in results if status == 201]
    assert request(demo_url, '/api/bookings') == (200, winners)
    print(f'64 booking attempts, 8 workers: {perf_counter() - start:.2f}s')


@pytest.mark.stress
def test_mixed_availability_reads_and_bookings(demo_url):
    times = ('09:00', '10:00', '11:00')

    def visit(index):
        if index % 2:
            return request(demo_url, '/api/availability')
        return request(
            demo_url, '/api/bookings', booking(name=f'Visitor {index}', slot=times[index % 3])
        )

    start = perf_counter()
    with ThreadPoolExecutor(max_workers=8) as clients:
        results = list(clients.map(visit, range(480)))

    assert Counter(status for status, _ in results) == {200: 240, 201: 3, 409: 237}
    for status, payload in results:
        if status == 200:
            assert [slot['time'] for slot in payload] == list(times)
    status, saved = request(demo_url, '/api/bookings')
    assert status == 200
    assert sorted(booking['slot'] for booking in saved) == list(times)
    assert request(demo_url, '/api/availability')[1] == [
        {'time': time, 'available': False} for time in times
    ]
    print(f'480 mixed requests, 8 workers: {perf_counter() - start:.2f}s')
