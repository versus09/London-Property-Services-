import unittest
from app import FieldValue, parse_fields, build_deal_properties, to_hubspot_date

class MappingTests(unittest.TestCase):
    def test_v4_names_are_normalised(self):
        values = parse_fields([
            FieldValue(name="0-1/email", value="test@example.com"),
            FieldValue(name="0-1/firstname", value="Test"),
            FieldValue(name="0-1/message", value="Clean two-bedroom flat"),
        ])
        self.assertEqual(values["email"], "test@example.com")
        self.assertEqual(values["firstname"], "Test")
        self.assertEqual(values["message"], "Clean two-bedroom flat")

    def test_service_and_frequency_mapping(self):
        props = build_deal_properties({
            "service_required": "End of tenancy cleaning",
            "service_frequency": "One-off",
            "preferred_date": "2027-01-15",
            "job_description": "Full flat clean",
        }, "conversion-123456")
        self.assertEqual(props["tipologia_di_intervento"], "pulizia")
        self.assertEqual(props["frequenza_del_servizio"], "una_tantum")
        self.assertEqual(props["dealstage"], "appointmentscheduled")
        self.assertIn("conversion-123456", props["dealname"])
        self.assertIn("Full flat clean", props["description"])
        self.assertEqual(props["data_prevista_di_avvio_del_servizio"], to_hubspot_date("2027-01-15"))

    def test_empty_optional_values_are_not_sent(self):
        props = build_deal_properties({"service_required": "Gardening"}, "conversion-abcdefgh")
        self.assertEqual(props["tipologia_di_intervento"], "gestione_del_verde")
        self.assertNotIn("frequenza_del_servizio", props)
        self.assertNotIn("data_prevista_di_avvio_del_servizio", props)

if __name__ == "__main__":
    unittest.main()
