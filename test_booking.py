import threading
import pytest
from booking import Bus, BookingError


@pytest.fixture
def bus():
    return Bus(seats=["A1", "A2", "B1"], boarding_points=["Majestic", "Silk Board"], fare=1000)


# ---------- Functional: seat selection & boarding point ----------
def test_book_available_seat(bus):
    bid = bus.book("A1", "Prerit", "Majestic")
    assert bus.seats["A1"] == bid
    assert bus.bookings[bid]["status"] == "CONFIRMED"

def test_book_already_booked_seat_fails(bus):
    bus.book("A1", "X", "Majestic")
    with pytest.raises(BookingError, match="already booked"):
        bus.book("A1", "Y", "Majestic")

def test_invalid_seat(bus):
    with pytest.raises(BookingError, match="Invalid seat"):
        bus.book("Z9", "X", "Majestic")

def test_invalid_boarding_point(bus):
    with pytest.raises(BookingError, match="boarding"):
        bus.book("A1", "X", "Nowhere")

def test_empty_passenger_name(bus):
    with pytest.raises(BookingError):
        bus.book("A1", "", "Majestic")

def test_boarding_point_is_stored(bus):
    bid = bus.book("A2", "X", "Silk Board")
    assert bus.bookings[bid]["boarding"] == "Silk Board"

def test_cancelled_seat_can_be_rebooked(bus):
    bid = bus.book("A1", "X", "Majestic")
    bus.cancel(bid, 30)
    assert bus.book("A1", "Y", "Majestic")


# ---------- Concurrency: simultaneous booking of the same seat ----------
def test_same_seat_simultaneous_booking_only_one_wins(bus):
    results, barrier = [], threading.Barrier(50)

    def worker(i):
        barrier.wait()                      # all threads fire together
        try:
            bus.book("A1", f"user{i}", "Majestic")
            results.append("ok")
        except BookingError:
            results.append("fail")

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(50)]
    [t.start() for t in threads]; [t.join() for t in threads]
    assert results.count("ok") == 1
    assert results.count("fail") == 49
    assert len(bus.bookings) == 1

def test_different_seats_simultaneously_all_succeed(bus):
    errors = []
    def w(seat):
        try: bus.book(seat, "u", "Majestic")
        except BookingError as e: errors.append(e)
    ts = [threading.Thread(target=w, args=(s,)) for s in ["A1", "A2", "B1"]]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errors and len(bus.bookings) == 3


# ---------- Decision table: cancellation charges & refund ----------
# Rule | Hours before departure | Refund %
@pytest.mark.parametrize("hours,pct", [
    (72, 90), (48, 90),      # R1  >= 48h   (boundary 48)
    (47.9, 75), (24, 75),    # R2  24-48h   (boundary 24)
    (23.9, 50), (12, 50),    # R3  12-24h   (boundary 12)
    (11.9, 25), (2, 25),     # R4  2-12h    (boundary 2)
    (1.9, 0), (0, 0),        # R5  < 2h
])
def test_refund_decision_table(bus, hours, pct):
    bid = bus.book("A1", "X", "Majestic")
    r = bus.cancel(bid, hours)
    assert r["refund"] == 1000 * pct / 100
    assert r["refund"] + r["charge"] == 1000

def test_cancel_after_departure_rejected(bus):
    bid = bus.book("A1", "X", "Majestic")
    with pytest.raises(BookingError, match="departed"):
        bus.cancel(bid, -1)

def test_double_cancel_rejected(bus):
    bid = bus.book("A1", "X", "Majestic")
    bus.cancel(bid, 30)
    with pytest.raises(BookingError, match="Already"):
        bus.cancel(bid, 30)

def test_cancel_unknown_booking(bus):
    with pytest.raises(BookingError, match="not found"):
        bus.cancel("nope", 30)
