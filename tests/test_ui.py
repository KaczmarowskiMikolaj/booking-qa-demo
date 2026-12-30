import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


def test_booking_confirmation(page, demo_url):
    page.goto(demo_url)
    page.get_by_label('Your name').fill('Alex')
    page.get_by_label('Time').select_option('10:00')
    page.get_by_role('button', name='Book').click()
    expect(page.get_by_role('status')).to_have_text('Booking confirmed')


def test_stale_tab_shows_conflict_and_can_book_another_time(page, context, demo_url):
    slot = '10:00'
    second_tab = context.new_page()
    second_tab.goto(demo_url)
    second_tab.get_by_label('Your name').fill('Sam')
    second_tab.get_by_label('Time').select_option(slot)

    page.goto(demo_url)
    page.get_by_label('Your name').fill('Alex')
    page.get_by_label('Time').select_option(slot)
    page.get_by_role('button', name='Book').click()
    expect(page.get_by_role('status')).to_have_text('Booking confirmed')

    second_tab.get_by_role('button', name='Book').click()
    expect(second_tab.get_by_role('status')).to_have_text(
        'This time was just booked. Please choose another time.'
    )
    expect(second_tab.get_by_role('option', name='10:00 (booked)')).to_be_disabled()
    expect(second_tab.get_by_label('Time')).to_have_value('')
    expect(second_tab.get_by_label('Your name')).to_have_value('Sam')

    response = page.request.get(f'{demo_url}/api/bookings')
    assert response.status == 200
    bookings = response.json()
    assert [(booking['name'], booking['slot']) for booking in bookings] == [('Alex', slot)]

    second_tab.get_by_label('Time').select_option('11:00')
    second_tab.get_by_role('button', name='Book').click()
    expect(second_tab.get_by_role('status')).to_have_text('Booking confirmed')


def test_booked_time_is_disabled_on_open(page, demo_url):
    response = page.request.post(
        f'{demo_url}/api/bookings',
        data={'name': 'Alex', 'slot': '09:00', 'service': 'consultation'},
    )
    assert response.status == 201
    page.goto(demo_url)
    expect(page.get_by_role('option', name='09:00 (booked)')).to_be_disabled()
    expect(page.get_by_label('Time')).to_have_value('10:00')
    expect(page.get_by_role('button', name='Book')).to_be_enabled()


def test_no_free_slots_disables_booking(page, demo_url):
    for slot in ('09:00', '10:00', '11:00'):
        response = page.request.post(
            f'{demo_url}/api/bookings',
            data={'name': 'Alex', 'slot': slot, 'service': 'consultation'},
        )
        assert response.status == 201
    page.goto(demo_url)
    expect(page.get_by_text('No times available.')).to_be_visible()
    expect(page.get_by_label('Time')).to_be_disabled()
    expect(page.get_by_role('button', name='Book')).to_be_disabled()


def test_availability_failure_keeps_booking_disabled(page, demo_url):
    page.route('**/api/availability', lambda route: route.fulfill(status=503))
    page.goto(demo_url)
    expect(page.get_by_text('Could not load available times.', exact=False)).to_be_visible()
    expect(page.get_by_role('button', name='Book')).to_be_disabled()


def test_required_name_blocks_submission(page, demo_url):
    page.goto(demo_url)
    page.get_by_role('button', name='Book').click()
    assert page.get_by_label('Your name').evaluate('(element) => element.validity.valueMissing')
    expect(page.get_by_role('status')).to_be_empty()


def test_booking_request_failure_allows_retry(page, demo_url):
    page.goto(demo_url)
    page.get_by_label('Your name').fill('Alex')
    page.get_by_label('Time').select_option('10:00')
    failed_request = '**/api/bookings'
    page.route(failed_request, lambda route: route.abort(), times=1)
    page.get_by_role('button', name='Book').click()
    expect(page.get_by_role('status')).to_have_text('Connection error. Please try again.')
    expect(page.get_by_label('Your name')).to_have_value('Alex')
    expect(page.get_by_label('Time')).to_have_value('10:00')
    assert page.request.get(f'{demo_url}/api/bookings').json() == []
    page.get_by_role('button', name='Book').click()
    expect(page.get_by_role('status')).to_have_text('Booking confirmed')


def test_booking_with_keyboard_on_narrow_screen(page, demo_url):
    page.set_viewport_size({'width': 320, 'height': 568})
    page.goto(demo_url)
    expect(page.get_by_role('button', name='Book')).to_be_enabled()
    page.keyboard.press('Tab')
    expect(page.get_by_label('Your name')).to_be_focused()
    page.keyboard.type('Alex')
    page.keyboard.press('Tab')
    expect(page.get_by_label('Time')).to_be_focused()
    page.keyboard.press('Tab')
    expect(page.get_by_role('button', name='Book')).to_be_focused()
    page.keyboard.press('Enter')
    expect(page.get_by_role('status')).to_have_text('Booking confirmed')


def test_booking_success_refreshes_other_stale_slots(page, demo_url):
    page.goto(demo_url)
    page.get_by_label('Your name').fill('Alex')
    page.get_by_label('Time').select_option('10:00')
    for slot in ('09:00', '11:00'):
        response = page.request.post(
            f'{demo_url}/api/bookings',
            data={'name': 'Sam', 'slot': slot, 'service': 'consultation'},
        )
        assert response.status == 201

    page.get_by_role('button', name='Book').click()
    expect(page.get_by_role('status')).to_have_text('Booking confirmed')
    expect(page.get_by_text('No times available.')).to_be_visible()
    expect(page.get_by_role('option', name='09:00 (booked)')).to_be_disabled()
    expect(page.get_by_role('option', name='11:00 (booked)')).to_be_disabled()
    expect(page.get_by_role('button', name='Book')).to_be_disabled()
