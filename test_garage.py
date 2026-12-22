from datetime import date, timedelta
import unittest
from garage import Garage, forecast, plus_months, speed


class Tests(unittest.TestCase):
    def setUp(self):
        self.today = date.today()
        self.g = Garage()
        self.addCleanup(self.g.db.close)
        self.g.log(self.today-timedelta(days=10), 100, ("Huile", 1000, 12, 8000))
        self.g.log(self.today, 200)

    def test_slope(self):
        self.assertEqual(speed(self.g.readings()), 10)
        self.assertIsNone(speed([]))

    def test_trip(self):
        trip = self.today+timedelta(days=7)
        alert = self.g.alerts(trip, 850)[0]
        self.assertEqual(alert.baseline, self.today+timedelta(days=90))
        self.assertEqual(alert.projected, trip)
        self.assertEqual(self.g.alerts(trip, 200)[0].projected, self.today+timedelta(days=70))

    def test_late_trip(self):
        trip = self.today+timedelta(days=120)
        self.assertEqual(self.g.alerts(trip, 1000), self.g.alerts(trip, 0))

    def test_renew(self):
        self.g.log(self.today, 200, ("huile", 3000, 6, 10500))
        self.assertEqual(len(self.g.history()), 2)
        self.assertEqual(self.g.alerts(self.today, 0)[0].limit, 3200)

    def test_integrity(self):
        with self.assertRaises(ValueError):
            self.g.log(self.today-timedelta(days=3), 250)
        with self.assertRaises(ValueError):
            self.g.log(self.today-timedelta(days=3), 150, ("", 1, 1, 0))
        self.assertEqual(len(self.g.readings()), 2)

    def test_february(self):
        self.assertEqual(plus_months(date(2028, 1, 31), 1), date(2028, 2, 29))

    def test_no_history(self):
        result = forecast(("Révision", self.today, 100, 1000, 12, 0),
                          (self.today, 100), None, self.today, 1200, self.today)
        self.assertEqual(result.projected, self.today)
