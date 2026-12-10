# //// Neoffice — added file (no upstream equivalent)
"""A number with business hours is routed: the hours are read as the database gives them.

A Time field comes back from the database as a timedelta (and as "08:00:00" once serialised), and
is_within_business_hours parsed it with strptime(…, "%H:%M"), which raised TypeError on both: the routing of any
number that used business hours failed, and its calls fell to the operator. Run without a site.
"""

import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace

from telephony.ftelephony.doctype.tp_phone_number_config.tp_phone_number_config import TPPhoneNumberConfig

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def row(day, start, end):
	return SimpleNamespace(day_of_week=day, start_time=start, end_time=end)


def within(rows):
	config = SimpleNamespace(use_business_hours=1, business_hours=rows)
	return TPPhoneNumberConfig.is_within_business_hours(config)


class TestBusinessHoursReadAsStored(unittest.TestCase):
	today = datetime.now().strftime("%A")
	other_day = DAYS[(DAYS.index(today) + 3) % 7]

	def test_hours_as_the_database_gives_them_cover_the_whole_day(self):
		whole = row(self.today, timedelta(0), timedelta(hours=23, minutes=59, seconds=59))
		self.assertTrue(within([whole]))

	def test_hours_as_text_cover_the_whole_day(self):
		for start, end in (("00:00:00", "23:59:59"), ("00:00", "23:59")):
			with self.subTest(start=start, end=end):
				self.assertTrue(within([row(self.today, start, end)]))

	def test_the_hours_of_another_day_do_not_cover_today(self):
		self.assertFalse(within([row(self.other_day, timedelta(0), timedelta(hours=23, minutes=59))]))

	def test_without_business_hours_the_number_is_always_open(self):
		config = SimpleNamespace(use_business_hours=0, business_hours=[])
		self.assertTrue(TPPhoneNumberConfig.is_within_business_hours(config))
