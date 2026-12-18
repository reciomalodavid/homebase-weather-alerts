from datetime import datetime, timezone
import unittest
from forecast import parse_forecast

NOW = datetime(2026, 12, 18, 17, tzinfo=timezone.utc).timestamp()
def fixture(minimum='9', maximum='18'):
    days = ''.join(f'<dia fecha="2026-12-{day}"><temperatura><minima>{minimum}</minima><maxima>{maximum}</maxima></temperatura><prob_precipitacion periodo="00-24">80</prob_precipitacion><estado_cielo periodo="00-24" descripcion="Intervalos nubosos"/></dia>' for day in range(18,25))
    return f'<root id="07011"><elaborado>2026-12-18T15:43:09</elaborado><prediccion>{days}</prediccion></root>'

class ForecastTests(unittest.TestCase):
    def test_preserves_official_ranges_and_municipality(self):
        value = parse_forecast(fixture(), NOW)
        self.assertEqual(value['days'][0]['min'], 9)
        self.assertEqual(value['days'][0]['max'], 18)
        self.assertEqual(value['municipalityId'], '07011')
        self.assertEqual(len(value['days']), 7)
    def test_rejects_error_html_wrong_town_invalid_ranges_and_old_data(self):
        for raw in ['<html>Denied</html>', fixture().replace('07011', '07040'), fixture('20','10'), fixture().replace('2026-12-18T15:43:09', '2026-12-10T15:43:09')]:
            with self.assertRaises((ValueError, TypeError)):
                parse_forecast(raw, NOW)

if __name__ == '__main__': unittest.main()
